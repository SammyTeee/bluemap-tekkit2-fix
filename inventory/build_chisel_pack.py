"""Convert Chisel building blocks into static block models."""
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


# Features$18, $22 and $31 register these in a different order.
COBBLESTONE = STONE[:-1] + ("emboss", "indent", "marker")
CONCRETE = STONE[:24] + STONE[32:-1] + ("bricks-chaotic", "cuts")
FACTORY = (
    "dots", "rust2", "rust", "platex", "wireframewhite", "wireframe",
    "hazard", "hazardorange", "circuit", "metalbox", "goldplate", "goldplating",
    "grinder", "plating", "rustplates", "column", "frameblue", "iceiceice",
    "tilemosaic", "vent", "wireframeblue",
)
COLORS = (
    "black", "blue", "brown", "cyan", "gray", "green", "lightblue", "lightgray",
    "lime", "magenta", "orange", "pink", "purple", "red", "white", "yellow",
)
QUARTZ = CONCRETE[:29] + CONCRETE[30:]
SANDSTONE = STONE[:-1] + ("seamless",)
STONEBRICK = STONE[:32] + (
    "bricks-small", "tiles-medium", "pillar", "twisted", "prism", "largeornate",
    "poison", "sunken", "doubleslab", "doubleslab-seamless",
)
NETHERBRICK = tuple("a1-netherbrick-" + name for name in (
    "brinstar", "classicspatter", "guts", "gutsdark", "gutssmall",
    "lavabrinstar", "lavabrown", "lavaobsidian", "lavastonedark", "meat",
    "meatred", "meatredsmall", "meatsmall", "red", "redsmall",
)) + ("netherfancybricks",)
NETHERRACK = tuple("a1-netherrack-" + name for name in (
    "bloodgravel", "bloodrock", "bloodrockgrey", "brinstar", "brinstarshale",
    "classic", "classicspatter", "guts", "gutsdark", "meat", "meatred",
    "meatrock", "red", "wells",
))
FAMILIES = (
    ("marble", STONE), ("limestone", STONE), ("basalt", STONE), ("marblepillar", PILLARS),
    ("cobblestone", COBBLESTONE), ("factory", FACTORY),
    ("cobblestonemossy", CONCRETE), ("andesite", CONCRETE), ("diorite", CONCRETE),
    ("granite", CONCRETE), ("endstone", STONE[:-1]), ("quartz", QUARTZ),
    *((f"concrete_{color}", CONCRETE) for color in COLORS),
    ("sandstoneyellow", SANDSTONE), ("sandstonered", SANDSTONE), ("stonebrick", STONEBRICK),
    ("netherbrick", NETHERBRICK), ("netherrack", NETHERRACK),
)


def mossy_model(jar, pack, pattern, textures):
    """Bake one original CTM moss tile into each face's original base art."""
    overlay_path = "assets/chisel/textures/blocks/cobblestonemossy/mossy.png"
    with Image.open(BytesIO(jar.read(overlay_path))) as sheet:
        overlay = sheet.crop((0, 0, 16, 16)).convert("RGBA")
    sources = {"all": textures["bot"]} if "bot" in textures else textures
    baked = {}
    for face, resource in sources.items():
        namespace, asset = resource.split(":", 1)
        with Image.open(BytesIO(jar.read(f"assets/{namespace}/textures/{asset}.png"))) as image:
            base = image.convert("RGBA")
        top = overlay.resize(base.size, Image.Resampling.NEAREST)
        sprite = BytesIO()
        Image.alpha_composite(base, top).save(sprite, "PNG")
        path = f"blocks/cobblestonemossy/{pattern}_{face}"
        pack.writestr(f"{BASE}/textures/{path}.png", sprite.getvalue())
        baked[face] = f"{NS}:{path}"
    return ("cube_all" if "all" in baked else "cube_column"), baked


def main():
    mappings = {}
    with ZipFile(MODS / "Chisel-MC1.12.2-1.0.2.45.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static Chisel stone variants"},
        })
        assets = {name.lower(): name for name in jar.namelist()}
        for family, order in FAMILIES:
            model_family = "stone" if family == "stonebrick" else family
            data = read_json(jar, f"chisel:{model_family}", "blockstates")
            for index, pattern in enumerate(order):
                if not pattern:
                    continue
                group, meta = divmod(index, 16)
                block = family + (str(group) if group else "")
                variant, = data["variants"][pattern]
                shape = variant.get("model", data["defaults"]["model"])
                textures = {face: value.lower() if ":" in value else f"minecraft:{value.lower()}"
                            for face, value in variant["textures"].items()}
                if family == "cobblestonemossy":
                    shape, textures = mossy_model(jar, pack, pattern, textures)
                if shape == "chisel:cube_ctm":
                    shape = "cube_all"
                    textures = {"all": textures["all"]}
                if shape == "cube_all" and (family == "marblepillar" or (family, pattern) == ("factory", "column")):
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
                        pack.writestr(asset, jar.read(assets[asset]))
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
