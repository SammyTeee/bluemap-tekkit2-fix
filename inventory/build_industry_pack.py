"""Flatten static Railcraft and Industrial Foregoing machine models."""
from io import BytesIO
from PIL import Image
from zipfile import ZIP_DEFLATED, ZipFile

from build_buildcraft_pack import read_json
from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_industry"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-industry-1.2.6.zip"

INDUSTRIAL = (
    "black_hole_unit", "black_hole_tank", "black_hole_controller_reworked",
    "laser_drill", "laser_base", "fluid_pump", "resourceful_furnace",
    "sludge_refiner", "crop_sower", "crop_recolector", "plant_interactor",
    "tree_fluid_extractor", "latex_processing_unit", "material_stonework_factory",
    "block_placer", "block_destroyer", "mob_duplicator", "mob_slaughter_factory",
    "ore_processor", "ore_washer",
    "ore_sieve", "ore_fermenter",
)
RAILCRAFT = (
    "blast_furnace", "coke_oven", "coke_oven_red", "rock_crusher",
    "steam_oven", "coke_block", "tank_water", "tank_iron_wall", "tank_steel_wall",
    "tank_iron_valve", "tank_steel_valve", "tank_iron_gauge", "tank_steel_gauge",
)


def main():
    mappings = {}
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static industrial machines for BlueMap"},
        })

        def add(jar, block, source, overrides, states):
            namespace, path = source.split(":", 1)
            model = ({"parent": f"minecraft:block/{path}"} if namespace == "minecraft"
                     else read_json(jar, source, "models/block"))
            parent = model.get("parent")
            if parent == "industrialforegoing:block/base_block":
                base = read_json(jar, "industrialforegoing:base_block", "models/block")
                model["parent"] = base["parent"]
                model["textures"] = {**base["textures"], **model.get("textures", {})}
            model.setdefault("textures", {}).update(overrides)
            for texture in sorted(set(model["textures"].values())):
                if texture.startswith(("#", "minecraft:")):
                    continue
                ns, asset = texture.split(":", 1)
                filename = f"assets/{ns}/textures/{asset}.png"
                if filename not in pack.NameToInfo:
                    if filename in jar.NameToInfo:
                        pack.writestr(filename, jar.read(filename))
                    elif ns == "railcraft":
                        sheet, tile = filename.removesuffix(".png").rsplit("_", 1)
                        with Image.open(BytesIO(jar.read(sheet + ".png"))) as image:
                            index = int(tile)
                            columns = image.width // 16
                            x, y = index % columns * 16, index // columns * 16
                            if x + 16 > image.width or y + 16 > image.height:
                                raise ValueError(f"Railcraft sprite outside sheet: {filename}")
                            sprite = BytesIO()
                            image.crop((x, y, x + 16, y + 16)).save(sprite, "PNG")
                            pack.writestr(filename, sprite.getvalue())
                    else:
                        raise ValueError(f"Missing texture: {filename}")
            name = block.replace(":", "_")
            write_json(pack, f"{BASE}/models/block/{name}.json", model)
            for meta, rotation in states:
                state = f"{name}_{meta}"
                mappings[f"{block}:{meta}"] = f"{NS}:{state}[render=static]"
                write_json(pack, f"{BASE}/blockstates/{state}.json", {
                    "variants": {"render=static": {"model": f"{NS}:{name}", **rotation}},
                })

        with ZipFile(MODS / "industrialforegoing-1.12.2-1.12.13-237.jar") as jar:
            for name in INDUSTRIAL:
                block = f"industrialforegoing:{name}"
                state = read_json(jar, block, "blockstates")
                facing = state["variants"]["facing"]
                states = [(meta, facing[direction]) for meta, direction in
                          enumerate(("north", "north", "north", "south", "west", "east"))]
                add(jar, block, state["defaults"]["model"], {}, states)

        with ZipFile(MODS / "railcraft-12.1.0-beta-8.2.1-technic.jar") as jar:
            for name in RAILCRAFT:
                block = f"railcraft:{name}"
                state = read_json(jar, block, "blockstates")
                default = state["defaults"]
                variant = state["variants"]
                inventory = variant["inventory"][0]
                source = inventory.get("model", default["model"])
                textures = {**default.get("textures", {}), **inventory.get("textures", {})}
                if name.endswith("_wall"):
                    source = "cube_column"
                if name.endswith("_valve"):
                    source = "cube"
                    textures.update(variant["axis"]["none"]["textures"])
                if name.endswith("_gauge"):
                    textures.update(variant["position"]["single"]["textures"])
                if ":" not in source:
                    source = f"minecraft:{source}"
                add(jar, block, source, textures, [(0, {})])
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} new static industrial states")


if __name__ == "__main__":
    main()
