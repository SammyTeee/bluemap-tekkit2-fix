"""Build verified spawn-biome models using assets from the installed modpack."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_terrain"
BASE = f"assets/{NS}"
FORESTRY = "forestry_1.12.2-5.8.2.425.jar"
GALACTICRAFT = "Galacticraft-1.12.2-4.0.7-technic-ic2c.jar"
QUARK = "Quark-r1.6-185-technic.jar"
PROJECTRED = "ProjectRed-1.12.2-4.9.4.120-world.jar"
PACK = ROOT / "inventory/tekkit2-terrain-1.2.6.zip"


def main():
    mappings, colors, properties = {}, {}, {}
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Tekkit 2 1.2.6 terrain models for BlueMap"}
        })

        def add(block, metas, name, jar_path, texture, tint=None):
            state = f"{NS}:{name}"
            for meta in metas:
                mappings[f"{block}:{meta}"] = state + "[render=static]"
            model = {"parent": "minecraft:block/cube_all",
                     "textures": {"all": f"{NS}:blocks/{name}"}}
            if tint:
                model["parent"] = "minecraft:block/leaves"
                colors[state] = tint
                properties[state] = {"culling": False, "occluding": False, "flammable": True}
            with ZipFile(jar_path) as jar:
                pack.writestr(f"{BASE}/textures/blocks/{name}.png", jar.read(texture))
            write_json(pack, f"{BASE}/models/block/{name}.json", model)
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": state}}
            })

        for group, metas, name, tint in (
            (2, (3, 7, 11, 15), "larch_leaves", "#698f90"),
            (3, (0, 4, 8, 12), "pine_leaves", "#feff8f"),
        ):
            add(f"forestry:leaves.default.{group}", metas, name, MODS / FORESTRY,
                "assets/forestry/textures/blocks/leaves/conifers.fancy.png", tint)
        add("ic2:leaves", (0, 1, 2, 3, 7, 11, 15), "rubber_leaves",
            ROOT / "map/data/minecraft-client-1.12.0.jar",
            "assets/minecraft/textures/blocks/leaves_birch.png", "@foliage")
        # Genetic Forestry leaves carry their actual species in a tile entity.
        add("forestry:leaves", (0, 4, 8, 12), "genetic_leaves",
            MODS / FORESTRY, "assets/forestry/textures/blocks/leaves/deciduous.fancy.png", "@foliage")

        for meta, name in enumerate((
            "marble", "marble_brick", "basalt_cobble", "basalt", "basalt_brick",
            "ruby_block", "sapphire_block", "peridot_block", "copper_block",
            "tin_block", "silver_block", "electrotine_block",
        )):
            add("projectred-exploration:stone", (meta,), "projectred_" + name,
                MODS / PROJECTRED, f"assets/projectred/textures/blocks/world/{name}.png")
            # Wall connections are computed from neighbors in Minecraft.
            # Render the post and reuse the matching stone artwork.
            state = f"{NS}:projectred_wall_{name}"
            mappings[f"projectred-exploration:stone_wall:{meta}"] = state + "[render=static]"
            write_json(pack, f"{BASE}/blockstates/projectred_wall_{name}.json", {
                "variants": {"render=static": {"model": state}},
            })
            write_json(pack, f"{BASE}/models/block/projectred_wall_{name}.json", {
                "textures": {"wall": f"{NS}:blocks/projectred_{name}"},
                "elements": [{
                    "from": [4, 0, 4], "to": [12, 16, 12],
                    "faces": {side: {"texture": "#wall"} for side in
                              ("down", "up", "north", "south", "west", "east")},
                }],
            })
            properties[state] = {"culling": False, "occluding": False}

        for meta, name in enumerate(("fire_stone", "icy_stone", "cobbed_stone")):
            add("quark:biome_cobblestone", (meta,), "quark_" + name,
                MODS / QUARK, f"assets/quark/textures/blocks/{name}.png")

        for meta, name in enumerate((
            "deco_block", "ore_copper", "ore_tin", "ore_aluminum", "ore_silicon",
            "block_copper", "block_tin", "block_aluminum", "block_meteoric_iron", "block_silicon",
        ), start=4):
            add("galacticraftcore:basic_block_core", (meta,), "galacticraft_" + name,
                MODS / GALACTICRAFT, f"assets/galacticraftcore/textures/blocks/{name}.png")

        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockColors.json", colors)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)
    print(f"{PACK.name}: {len(mappings)} mappings")


if __name__ == "__main__":
    main()
