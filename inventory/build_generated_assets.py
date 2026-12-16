"""Bake the generated Debark and fluid sprites into static BlueMap models."""
import csv
from collections import defaultdict
from contextlib import ExitStack
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops, ImageOps, ImageStat

from build_ore_pack import MODS, ROOT, write_json
from build_registry_pack import resource
from registry_wood import log_textures

OUT = ROOT / "inventory"
EXPORT = ROOT / "registry-scan"
PACK = OUT / "tekkit2-generated-assets-1.2.6.zip"
NS = "tekkit2_generated"
BASE = f"assets/{NS}"
FACES = ("down", "up", "north", "south", "west", "east")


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


def main():
    with (OUT / "processed-mappings.csv").open(encoding="utf-8", newline="") as handle:
        covered = {row["mapping_key"] for row in csv.DictReader(handle) if row["pack"] != PACK.name}
    rows = {(row["block"], row["metadata"]): row for row in table("blockstates.tsv")
            if row["metadata"] == row["roundtrip"]}
    mappings, properties = {}, {}
    with ExitStack() as stack:
        assets = {}
        paths = [ROOT / "map/data/minecraft-client-1.12.0.jar", *sorted(MODS.rglob("*.jar"))]
        for path in paths:
            archive = stack.enter_context(ZipFile(path))
            assets.update((path, archive) for path in archive.namelist() if path.endswith(".png"))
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
            state = dict(pair.split("=", 1) for pair in source["state"][1:-1].split(", "))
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
            try:
                still = texture_image(assets, fluid["still"])
            except KeyError:
                continue
            color = int(fluid["argb"], 16)
            tint = Image.new("RGB", still.size, ((color >> 16) & 255, (color >> 8) & 255, color & 255))
            sprite = ImageChops.multiply(still.convert("RGB"), tint)
            texture = save_texture(pack, block_name(block), sprite)
            quanta = max(levels[block]) + 1
            for metadata in levels[block]:
                key = f"{block}:{metadata}"
                if key in covered:
                    continue
                height = round(16 * (quanta - metadata) / (quanta + 1), 4)
                model = {"textures": {"still": texture}, "elements": [{
                    "from": [0, 0, 0], "to": [16, height, 16],
                    "faces": {face: {"texture": "#still"} for face in FACES},
                }]}
                target = write_state(key, block_name(key), model)
                properties[target] = {"culling": False, "occluding": False, "flammable": False}
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)
    print(f"{len(mappings)} states across {len({key.rsplit(':', 1)[0] for key in mappings})} blocks")


if __name__ == "__main__":
    main()
