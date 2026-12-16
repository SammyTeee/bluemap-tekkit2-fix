"""Build static models for launch equipment and the Quarry Fixer."""
from zipfile import ZIP_DEFLATED, ZipFile

from build_buildcraft_pack import HORIZONTAL, read_json
from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_launch_equipment"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-launch-equipment-1.2.6.zip"


def main():
    mappings = {}
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static launch equipment and Quarry Fixer models"},
        })

        def state(jar, block, meta, model, rotation):
            textures = model["textures"]
            for resource in sorted(set(textures.values())):
                if resource.startswith(("#", "minecraft:")):
                    continue
                namespace, path = resource.split(":", 1)
                filename = f"assets/{namespace}/textures/{path}.png"
                if filename not in pack.NameToInfo:
                    pack.writestr(filename, jar.read(filename))
            name = f"{block.replace(':', '_')}_{meta}"
            resource = f"{NS}:{name}"
            write_json(pack, f"{BASE}/models/block/{name}.json", model)
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": resource, **rotation}},
            })
            mappings[f"{block}:{meta}"] = resource + "[render=static]"

        with ZipFile(MODS / "Galacticraft-1.12.2-4.0.7-technic-ic2c.jar") as jar:
            for block in ("landing_pad", "landing_pad_full", "telemetry", "dishbase", "cargo"):
                key = f"galacticraftcore:{block}"
                variants = read_json(jar, key, "blockstates")["variants"]
                if block.startswith("landing_pad"):
                    selections = [(0, "type=rocket"), (1, "type=buggy")]
                elif block == "cargo":
                    selections = [
                        (base + facing, f"facing={direction},type={kind}")
                        for base, kind in ((0, "cargo_loader"), (4, "cargo_unloader"))
                        for facing, direction in enumerate(HORIZONTAL)
                    ]
                else:
                    selections = [(0, "normal")]
                for meta, selection in selections:
                    variant = variants[selection]
                    model = read_json(jar, variant["model"], "models/block")
                    rotation = {axis: variant[axis] for axis in ("x", "y") if axis in variant}
                    state(jar, key, meta, model, rotation)

            # The eight surrounding cells of an assembled pad are saved as
            # BlockMulti dummy blocks, not as landing_pad_full blocks.
            variants = read_json(jar, "galacticraftcore:landing_pad_full", "blockstates")["variants"]
            for meta, kind in ((2, "rocket"), (6, "buggy")):
                model = read_json(jar, variants[f"type={kind}"]["model"], "models/block")
                state(jar, "galacticraftcore:block_multi", meta, model, {})

        with ZipFile(MODS / "zettaindustries-1.3-1.12.2-166.jar") as jar:
            key = "zettaindustries:quarryfixer"
            data = read_json(jar, key, "blockstates")
            for meta in range(4, 12):
                # Match the block's decoder for all emitted metadata values.
                direction = ("north", "east", "south", "west")[(meta >> 1) & 3]
                textures = {
                    **data["defaults"]["textures"],
                    **data["variants"]["on_off"][str(meta & 1)]["textures"],
                }
                state(jar, key, meta, {"parent": "minecraft:block/cube", "textures": textures},
                      data["variants"]["front"][direction])

        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} launch and quarry equipment states")


if __name__ == "__main__":
    main()
