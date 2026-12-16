"""Bake the generated Debark and fluid sprites into static BlueMap models."""
import csv
import json
from collections import defaultdict
from contextlib import ExitStack
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops, ImageOps, ImageStat

from build_ore_pack import MODS, ROOT, write_json
from build_registry_pack import flatten_model, resource, select_variant
from registry_wood import log_textures

OUT = ROOT / "inventory"
EXPORT = ROOT / "registry-scan"
PACK = OUT / "tekkit2-generated-assets-1.2.6.zip"
NS = "tekkit2_generated"
BASE = f"assets/{NS}"
FACES = ("down", "up", "north", "south", "west", "east")
# Light and dark colors passed to BCFluid.setColour by BCEnergyFluids.
BUILDCRAFT_COLORS = {
    "oil": (5263440, 328965),
    "oil_residue": (1052432, 4329538),
    "oil_heavy": (10522399, 4338976),
    "oil_dense": (8875639, 4334628),
    "oil_distilled": (14987128, 11828992),
    "fuel_dense": (16756543, 14712576),
    "fuel_mixed_heavy": (15902464, 12879616),
    "fuel_light": (16777008, 14995200),
    "fuel_mixed_light": (16176896, 12891904),
    "fuel_gaseous": (16447024, 14735616),
}


def table(name):
    with (EXPORT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def texture_image(assets, value):
    path = resource(value, "textures", "png")
    with Image.open(BytesIO(assets[path].read(path))) as image:
        return image.crop((0, 0, image.width, min(image.width, image.height))).convert("RGBA")


def save_texture(pack, name, image, namespace=NS):
    path = f"assets/{namespace}/textures/blocks/{name}.png"
    if path not in pack.NameToInfo:
        data = BytesIO()
        image.save(data, "PNG")
        pack.writestr(path, data.getvalue())
    return f"{namespace}:blocks/{name}"


def block_name(key):
    return key.replace(":", "_").replace(".", "_").replace("/", "_")


def state_properties(row):
    return dict(pair.split("=", 1) for pair in row["state"][1:-1].split(", "))


def tinted_sprite(image, color):
    color = int(color, 16)
    tint = Image.new("RGB", image.size, ((color >> 16) & 255, (color >> 8) & 255, color & 255))
    result = ImageChops.multiply(image.convert("RGB"), tint)
    result.putalpha(image.getchannel("A"))
    return result


def buildcraft_fluid(assets, block, face):
    fluid, _, heat = block.split("fluid_block_", 1)[1].rpartition("_heat_")
    light, dark = BUILDCRAFT_COLORS[fluid]
    layer = texture_image(assets, f"buildcraftenergy:blocks/fluids/heat_{heat}_{face}")
    channels = []
    for source, shift in zip(layer.convert("RGB").split(), (16, 8, 0)):
        low, high = (dark >> shift) & 255, (light >> shift) & 255
        channels.append(source.point([(low * (256 - value) + high * value) // 256 for value in range(256)]))
    return Image.merge("RGB", channels)


def main():
    with (OUT / "processed-mappings.csv").open(encoding="utf-8", newline="") as handle:
        other_states = {row["mapping_key"]: row["render_state"] for row in csv.DictReader(handle)
                        if row["pack"] != PACK.name}
        covered = set(other_states)
    rows = {(row["block"], row["metadata"]): row for row in table("blockstates.tsv")
            if row["metadata"] == row["roundtrip"]}
    mappings, properties = {}, {}
    with ExitStack() as stack:
        assets = {}
        paths = [ROOT / "map/data/minecraft-client-1.12.0.jar", *sorted(MODS.rglob("*.jar"))]
        for path in paths:
            archive = stack.enter_context(ZipFile(path))
            assets.update((path, archive) for path in archive.namelist() if path.endswith((".png", ".json")))
        pack = stack.enter_context(ZipFile(PACK, "w", ZIP_DEFLATED))
        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Generated logs and liquids"}})

        def write_state(key, name, model, **rotation):
            target = f"{NS}:{name}"
            mappings[key] = target + "[render=static]"
            write_json(pack, f"{BASE}/models/block/{name}.json", model)
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": target, **rotation}},
            })
            return target

        stripped = {}
        for link in table("debarked-logs.tsv"):
            source = rows[link["source"], link["metadata"]]
            state = state_properties(source)
            namespace = source["block"].split(":", 1)[0]
            if ".vanilla." in source["block"]:
                namespace = "minecraft"
            species, axis = state["variant"], state["axis"]
            bark, heart = log_textures(namespace, species)
            if (namespace, species) not in stripped:
                try:
                    bark_image, end_image = texture_image(assets, bark), texture_image(assets, heart)
                except KeyError:
                    continue
                lightness = ImageOps.grayscale(bark_image)
                average = ImageStat.Stat(lightness).mean[0]
                bands = [lightness.point([max(0, min(255, round(channel + (level - average) * 0.6)))
                                          for level in range(256)])
                         for channel in ImageStat.Stat(end_image).mean[:3]]
                side_image = Image.merge("RGBA", (*bands, bark_image.getchannel("A")))
                name = f"stripped_{namespace}_{species}"
                stripped[namespace, species] = (save_texture(pack, f"{name}_side", side_image),
                                                save_texture(pack, f"{name}_end", end_image))
            side, end = stripped[namespace, species]
            key = f"{link['debarked']}:{link['debarked_metadata']}"
            name = block_name(key)
            rotation = {"x": {"x": 90, "y": 90}, "z": {"x": 90}}.get(axis, {})
            if axis == "none":
                model = {"parent": "minecraft:block/cube_all", "textures": {"all": side}}
            else:
                model = {"parent": "minecraft:block/cube_column", "textures": {"side": side, "end": end}}
            if key not in mappings and key not in covered:
                write_state(key, name, model, **rotation)

        door_path = resource("forestry:arboriculture/door", "blockstates")
        door_variants = json.loads(assets[door_path].read(door_path))
        door_textures = {half: f"extratrees:blocks/door.standard.{half}" for half in ("lower", "upper")}
        leaf_sprites = {}
        door_sprites = {}
        for row in table("tree-decorations.tsv"):
            block, metadata, kind = row["block"], row["metadata"], row["kind"]
            key = f"{block}:{metadata}"
            if key in covered or (block, metadata) not in rows:
                continue
            if kind == "leaf":
                signature = (row["sprite"], row["color"], row["overlay"], row["overlay_color"])
                if signature not in leaf_sprites:
                    try:
                        base = tinted_sprite(texture_image(assets, row["sprite"]), row["color"])
                        if row["overlay"]:
                            overlay = tinted_sprite(texture_image(assets, row["overlay"]), row["overlay_color"])
                            base = Image.alpha_composite(base, overlay.resize(base.size, Image.Resampling.NEAREST))
                    except KeyError:
                        continue
                    leaf_sprites[signature] = save_texture(pack, f"leaf_{len(leaf_sprites)}", base)
                geometry = {"parent": "minecraft:block/cube_all", "textures": {"all": leaf_sprites[signature]}}
                target = write_state(key, block_name(key), geometry)
                properties[target] = {"culling": False, "occluding": False, "flammable": True}
            else:
                species = row["species"]
                if species not in door_sprites:
                    door_sprites[species] = {
                        original: save_texture(pack, f"door_{species}_{half}",
                                               tinted_sprite(texture_image(assets, original), row["color"]))
                        for half, original in door_textures.items()
                    }
                state = state_properties(rows[block, metadata])
                state.pop("powered", None)
                if state["half"] == "upper":
                    state.update(facing="east", open="false")
                variant = select_variant(door_variants, state)
                geometry, _ = flatten_model(variant["model"], {
                    "bottom": door_textures["lower"], "top": door_textures["upper"],
                }, assets)
                geometry["textures"] = {name: door_sprites[species][source]
                                        for name, source in geometry["textures"].items()}
                for element in geometry["elements"]:
                    for face in element["faces"].values():
                        face.pop("tintindex", None)
                rotation = {key: variant[key] for key in ("x", "y", "uvlock") if key in variant}
                write_state(key, block_name(key), geometry, **rotation)

        # Fruit-leaf registries use a different species grouping.
        # Reuse the exported normal foliage for the same species; fruit
        # overlays depend on tile data and are intentionally omitted.
        species_states = {}
        for row in table("tree-decorations.tsv"):
            namespace, block_name_part = row["block"].split(":", 1)
            if row["kind"] != "leaf" or not block_name_part.startswith("leaves.default."):
                continue
            key = f"{row['block']}:{row['metadata']}"
            target = mappings.get(key) or other_states.get(key)
            if target:
                species_states.setdefault((namespace, row["species"]), target)
        for (block, metadata), row in rows.items():
            namespace, block_name_part = block.split(":", 1)
            if not block_name_part.startswith("leaves.default.fruit."):
                continue
            key = f"{block}:{metadata}"
            species = (namespace, state_properties(row).get("variant"))
            if key not in covered and species in species_states:
                mappings[key] = species_states[species]

        levels = defaultdict(list)
        for (block, metadata), row in rows.items():
            if row["state"].startswith("{level="):
                levels[block].append(int(metadata))
        for fluid in table("fluids.tsv"):
            block = fluid["block"]
            if block.startswith("minecraft:") or not levels[block]:
                continue
            if all(f"{block}:{meta}" in covered for meta in levels[block]):
                continue
            buildcraft = block.startswith("buildcraftenergy:fluid_block_")
            name = block_name(block)
            try:
                if buildcraft:
                    still = buildcraft_fluid(assets, block, "still")
                    flow = buildcraft_fluid(assets, block, "flow")
                else:
                    still = texture_image(assets, fluid["still"])
                    still = tinted_sprite(still, fluid["argb"]).convert("RGB")
                    flow = None
            except KeyError:
                continue
            texture = save_texture(pack, name, still)
            side = save_texture(pack, name + "_flow", flow) if flow is not None else texture
            quanta = 8 if buildcraft else max(levels[block]) + 1
            for metadata in levels[block]:
                key = f"{block}:{metadata}"
                if key in covered or metadata >= quanta:
                    continue
                height = round(16 * (quanta - metadata) / (quanta + 1), 4)
                model = {"textures": {"still": texture, "flow": side}, "elements": [{
                    "from": [0, 0, 0], "to": [16, height, 16],
                    "faces": {face: {"texture": "#still" if face == "up" else "#flow"} for face in FACES},
                }]}
                target = write_state(key, block_name(key), model)
                properties[target] = {"culling": False, "occluding": False, "flammable": False}
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)
    print(f"{len(mappings)} states across {len({key.rsplit(':', 1)[0] for key in mappings})} blocks")


if __name__ == "__main__":
    main()
