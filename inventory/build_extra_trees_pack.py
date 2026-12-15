"""Render ordinary Extra Trees leaves for the groups found around spawn."""
from zipfile import ZIP_DEFLATED, ZipFile

from build_ore_pack import ROOT, write_json
from build_terrain_pack import FORESTRY, MODS

NS = "tekkit2_extra_trees"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-extra-trees-1.2.6.zip"

# ETTreeDefinition ordinal, species, sprite family, normal leaf color.
SPECIES = (
    (8, "apricot", "deciduous", 7180062),
    (9, "almond", "deciduous", 7180062),
    (10, "wild_cherry", "deciduous", 7180062),
    (11, "sour_cherry", "deciduous", 7180062),
    (76, "blackcurrant", "deciduous", 10934876),
    (77, "redcurrant", "deciduous", 7646208),
    (78, "blackberry", "deciduous", 9617755),
    (79, "raspberry", "deciduous", 8632686),
    (80, "blueberry", "deciduous", 7522128),
    (81, "cranberry", "deciduous", 9884025),
    (82, "juniper", "conifers", 9482569),
    (83, "gooseberry", "deciduous", 7977728),
    (84, "golden_raspberry", "deciduous", 8632686),
    (85, "cinnamon", "jungle", 7573003),
    (86, "coconut", "palm", 6592803),
    (87, "cashew", "jungle", 11254114),
    (88, "avocado", "jungle", 9872245),
    (89, "nutmeg", "jungle", 4754764),
)


# Fruit-leaf ordinals are assigned after filtering for hasFruitLeaves().
FRUIT_GROUPS = {
    2: (8, 9, 10, 11),
    10: (76, 77, 78, 79),
    11: (80, 81, 82, 83),
    12: (84, 87, 88, 89),
}


def main():
    mappings, tints, properties = {}, {}, {}
    with ZipFile(MODS / FORESTRY) as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static Extra Trees leaves for BlueMap"}
        })
        for family in sorted({row[2] for row in SPECIES}):
            name = f"leaves/{family}.fancy.png"
            pack.writestr(f"{BASE}/textures/blocks/{name}",
                          jar.read(f"assets/forestry/textures/blocks/{name}"))
        for ordinal, name, family, color in SPECIES:
            state = f"{NS}:{name}_leaves"
            for flags in (0, 4, 8, 12):
                key = f"extratrees:leaves.default.{ordinal // 4}:{ordinal % 4 + flags}"
                if ordinal < 88:
                    mappings[key] = state + "[render=static]"
                for group, members in FRUIT_GROUPS.items():
                    if ordinal in members:
                        fruit = f"extratrees:leaves.default.fruit.{group}:{members.index(ordinal) + flags}"
                        mappings[fruit] = state + "[render=static]"
            write_json(pack, f"{BASE}/models/block/{name}_leaves.json", {
                "parent": "minecraft:block/leaves",
                "textures": {"all": f"{NS}:blocks/leaves/{family}.fancy"},
            })
            write_json(pack, f"{BASE}/blockstates/{name}_leaves.json", {
                "variants": {"render=static": {"model": state}},
            })
            tints[state] = f"#{color:06x}"
            properties[state] = {"culling": False, "occluding": False, "flammable": True}
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockColors.json", tints)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)


if __name__ == "__main__":
    main()
