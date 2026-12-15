"""Static tree, hive and root models for remaining visible Tekkit spawn blocks."""
import json
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_ore_pack import MODS, ROOT, write_json
from build_terrain_pack import FORESTRY, QUARK

NS = "tekkit2_wood"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-wood-1.2.6.zip"
EXTRA_TREES = "binnie-mods-1.12.2-2.5.1.212.jar"
IC2 = "IC2Classic-1.12.2-1.5.11.jar"
SIDES = ("north", "east", "south", "west")


def main():
    mappings = {}
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Tekkit 2 spawn wood, hives and roots"}
        })

        def model(name, data):
            write_json(pack, f"{BASE}/models/block/{name}.json", data)

        def state(key, name, model_name=None, **rotation):
            resource = f"{NS}:{name}"
            mappings[key] = resource + "[render=static]"
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": f"{NS}:{model_name or name}", **rotation}}
            })

        def copy_texture(jar, texture):
            namespace, path = texture.split(":")
            filename = f"assets/{namespace}/textures/{path}.png"
            if filename not in pack.NameToInfo:
                pack.writestr(filename, jar.read(filename))

        def add_log(jar, block, meta, name, bark, heart):
            for texture in (bark, heart):
                copy_texture(jar, texture)
            model(name, {"parent": "minecraft:block/cube_column",
                         "textures": {"side": bark, "end": heart}})
            for bit, angle in ((0, {}), (4, {"x": 90, "y": 90}), (8, {"x": 90})):
                state(f"{block}:{meta + bit}", f"{name}_{bit}", name, **angle)
            model(name + "_bark", {"parent": "minecraft:block/cube_all", "textures": {"all": bark}})
            state(f"{block}:{meta + 12}", name + "_bark")

        with ZipFile(MODS / EXTRA_TREES) as jar:
            add_log(jar, "extratrees:logs.9", 2, "cherry_log",
                    "extratrees:blocks/logs/cherry_bark", "extratrees:blocks/logs/cherry_trunk")
            shrub = json.loads(jar.read("assets/extratrees/models/block/shrub_trunk.json"))
            model("shrub_trunk", shrub)
            state("extratrees:shrub_log:0", "shrub_trunk")

        with ZipFile(MODS / FORESTRY) as jar:
            for number, species in ((0, "larch"), (5, "pine")):
                add_log(jar, f"forestry:logs.{number}", 0, species + "_log",
                        f"forestry:blocks/wood/bark.{species}", f"forestry:blocks/wood/heart.{species}")
            for meta, hive in enumerate(("forest", "meadows", "desert", "jungle",
                                         "end", "snow", "swamp", "swarm")):
                hive_model = json.loads(jar.read(f"assets/forestry/models/block/beehives/{hive}.json"))
                for texture in set(hive_model["textures"].values()):
                    if texture.startswith("forestry:"):
                        copy_texture(jar, texture)
                model(f"hive_{hive}", hive_model)
                state(f"forestry:beehives:{meta}", f"hive_{hive}")

        with ZipFile(MODS / IC2) as jar:
            with Image.open(BytesIO(jar.read("assets/ic2/textures/sprites/block_0.png"))) as sheet:
                for index, name in enumerate(("bark", "resin", "dry_resin", "heart"), 44):
                    x, y = index % 16 * 16, index // 16 * 16
                    sprite = BytesIO()
                    sheet.crop((x, y, x + 16, y + 16)).save(sprite, "PNG")
                    pack.writestr(f"{BASE}/textures/blocks/rubber_{name}.png", sprite.getvalue())
            for meta in range(11):
                name = f"rubber_log_{meta}"
                axis = {9: ("east", "west"), 10: ("north", "south")}.get(meta, ("up", "down"))
                textures = {face: f"{NS}:blocks/rubber_bark" for face in (*SIDES, "up", "down")}
                for face in axis:
                    textures[face] = f"{NS}:blocks/rubber_heart"
                if 1 <= meta <= 8:
                    face = ("south", "west", "north", "east")[(meta - 1) // 2]
                    resin = "resin" if meta % 2 == 0 else "dry_resin"
                    textures[face] = f"{NS}:blocks/rubber_{resin}"
                textures["particle"] = f"{NS}:blocks/rubber_bark"
                model(name, {"parent": "minecraft:block/cube", "textures": textures})
                state(f"ic2:blockrubwood:{meta}", name)

        with ZipFile(MODS / QUARK) as jar:
            copy_texture(jar, "quark:blocks/root")
            source = json.loads(jar.read("assets/quark/blockstates/roots.json"))["variants"]
            for meta in range(16):
                flags = {direction: bool(meta & (1 << bit))
                         for bit, direction in enumerate(("south", "west", "north", "east"))}
                flags["up"] = False
                selection = ",".join(f"{direction}={str(value).lower()}"
                                     for direction, value in sorted(flags.items()))
                variant = source[selection]
                original = variant["model"].split(":")[1]
                root_model = json.loads(jar.read(f"assets/quark/models/block/{original}.json"))
                root_model.setdefault("textures", {})["all"] = "quark:blocks/root"
                name = f"quark_root_{meta}"
                model(name, root_model)
                state(f"quark:roots:{meta}", name,
                      **{axis: variant[axis] for axis in ("x", "y") if axis in variant})

        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)


if __name__ == "__main__":
    main()
