"""Convert the first four Chisel stone families into static block models."""
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_buildcraft_pack import read_json
from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_chisel"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-chisel-1.2.6.zip"
# Registration order in Chisel Features$6, $47 and $48. Empty slots
# must be preserved because the builder splits the array in groups of 16.
STONE = (
    "cracked", "bricks-soft", "bricks-cracked", "bricks-triple", "bricks-encased",
    "braid", "array", "tiles-large", "tiles-small", "chaotic-medium", "chaotic-small",
    "dent", "french-1", "french-2", "jellybean", "layers",
    "mosaic", "ornate", "panel", "road", "slanted", "zag", "circularct", "weaver",
    "bricks-chaotic", "cuts", "", "", "", "", "", "",
    "bricks-solid", "bricks-small", "circular", "tiles-medium", "pillar", "twisted", "prism", "raw",
)
PILLARS = (
    "pillar", "default", "simple", "convex", "rough", "greekdecor", "greekgreek",
    "greekplain", "plaindecor", "plaingreek", "plainplain", "widedecor", "widegreek",
    "wideplain", "carved", "ornamental",
)


def main():
    mappings = {}
    with ZipFile(MODS / "Chisel-MC1.12.2-1.0.2.45.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static Chisel stone variants"},
        })
        for family, order in (("marble", STONE), ("limestone", STONE), ("basalt", STONE), ("marblepillar", PILLARS)):
            data = read_json(jar, f"chisel:{family}", "blockstates")
            for index, pattern in enumerate(order):
                if not pattern:
                    continue
                group, meta = divmod(index, 16)
                block = family + (str(group) if group else "")
                variant, = data["variants"][pattern]
                shape = variant.get("model", data["defaults"]["model"])
                textures = dict(variant["textures"])
                if shape == "chisel:cube_ctm":
                    shape = "cube_all"
                    textures = {"all": textures["all"]}
                if family == "marblepillar" and shape == "cube_all":
                    shape = "cube_column"
                    sheet = f"assets/chisel/textures/blocks/{family}/{pattern}-ctmv.png"
                    path = f"blocks/{family}/{pattern}_static_side"
                    with Image.open(BytesIO(jar.read(sheet))) as image:
                        sprite = BytesIO()
                        image.crop((0, 0, 16, 16)).save(sprite, "PNG")
                    pack.writestr(f"{BASE}/textures/{path}.png", sprite.getvalue())
                    textures = {"end": textures["all"], "side": f"{NS}:{path}"}
                for texture in sorted(set(textures.values())):
                    namespace, name = texture.split(":", 1)
                    if namespace != "chisel":
                        continue
                    asset = f"assets/{namespace}/textures/{name}.png"
                    if asset not in pack.NameToInfo:
                        pack.writestr(asset, jar.read(asset))
                name = f"{family}_{pattern}"
                resource = f"{NS}:{name}"
                write_json(pack, f"{BASE}/models/block/{name}.json", {
                    "parent": f"minecraft:block/{shape}", "textures": textures,
                })
                write_json(pack, f"{BASE}/blockstates/{name}.json", {
                    "variants": {"render=static": {"model": resource}},
                })
                mappings[f"chisel:{block}:{meta}"] = resource + "[render=static]"
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} Chisel states")


if __name__ == "__main__":
    main()
