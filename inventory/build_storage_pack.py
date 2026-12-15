"""Build static BlueMap models for ProjectE and Iron Chests."""
import json
from zipfile import ZIP_DEFLATED, ZipFile

from build_buildcraft_pack import HORIZONTAL, read_json
from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_storage"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-storage-1.2.6.zip"


def main():
    mappings = {}
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Static ProjectE and Iron Chests models"}})

        def add(jar, block, metas, source, overrides):
            name = block.replace(":", "_") + "_" + str(metas[0][0])
            namespace, model = source.split(":", 1)
            data = ({"parent": f"minecraft:block/{model}"} if namespace == "minecraft"
                    else read_json(jar, source, "models/block"))
            data.setdefault("textures", {}).update(overrides)
            for texture in sorted(set(data["textures"].values())):
                if texture.startswith(("#", "minecraft:")):
                    continue
                namespace, path = texture.split(":", 1)
                filename = f"assets/{namespace}/textures/{path}.png"
                if filename not in pack.NameToInfo:
                    pack.writestr(filename, jar.read(filename))
            write_json(pack, f"{BASE}/models/block/{name}.json", data)
            for meta, rotation in metas:
                state = f"{name}_{meta}"
                mappings[f"{block}:{meta}"] = f"{NS}:{state}[render=static]"
                write_json(pack, f"{BASE}/blockstates/{state}.json", {
                    "variants": {"render=static": {"model": f"{NS}:{name}", **rotation}}
                })

        rotations = [(meta, {"y": (180, 270, 0, 90)[meta]}) for meta in range(4)]
        with ZipFile(MODS / "ProjectE-1.12.2-PE1.4.8-14-technic.jar") as jar:
            names = [f"{family}_mk{tier}" for family in ("collector", "relay") for tier in range(1, 4)]
            names += ["dm_furnace", "dm_furnace_lit", "rm_furnace", "rm_furnace_lit",
                      "dm_pedestal", "transmutation_table", "nova_catalyst", "nova_cataclysm",
                      "alchemical_chest", "condenser_mk1", "condenser_mk2"]
            for name in names:
                block = f"projecte:{name}"
                state = read_json(jar, block, "blockstates")
                default = state["defaults"]
                if "model" in default:
                    metas = ([(i, state["variants"]["facing"][direction]) for i, direction in enumerate(HORIZONTAL)]
                             if "facing" in state["variants"] else [(0, {})])
                    add(jar, block, metas, default["model"], default.get("textures", {}))
                else:
                    inventory = state["variants"]["inventory"][0]
                    add(jar, block, rotations, inventory["model"], inventory["textures"])
            for name, textures in (
                ("matter_block", ("dm", "rm")),
                ("fuel_block", ("fuels_0", "fuels_1", "fuels_2")),
            ):
                for meta, texture in enumerate(textures):
                    add(jar, f"projecte:{name}", [(meta, {})], "minecraft:cube_all",
                        {"all": f"projecte:blocks/{texture}"})

        with ZipFile(MODS / "ironchest-1.12.2-7.0.72.847.jar") as jar:
            for filename in sorted(jar.namelist()):
                if not filename.startswith("assets/ironchest/blockstates/") or not filename.endswith(".json"):
                    continue
                name = filename.rsplit("/", 1)[1][:-5]
                if name != "iron_chest" and not name.startswith("iron_shulker_box_"):
                    continue
                state = json.loads(jar.read(filename))
                if name.endswith("_upgrades"):
                    continue
                variants = state["variants"]["variant"]
                tiers = ("iron", "gold", "diamond", "copper", "silver", "crystal", "obsidian")
                if name == "iron_chest":
                    tiers += ("dirtchest9000",)
                for meta, tier in enumerate(tiers):
                    add(jar, f"ironchest:{name}", [(meta, {})], state["defaults"]["model"],
                        variants[tier]["textures"])
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} static storage and ProjectE states")


if __name__ == "__main__":
    main()
