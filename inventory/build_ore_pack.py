"""Build the BlueMap 1.5.5 ore pack from the matching Tekkit 2 JARs."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "server/mods"
PACK = ROOT / "inventory/tekkit2-ores-1.2.6.zip"
NAMESPACE = "tekkit2_bluemap"

ORE_GROUPS = (
    (
        "IC2Classic-1.12.2-1.5.11.jar",
        "ic2:blockmetal",
        "ic2/textures/blocks/single/ore{}.png",
        ("copper", "tin", "uranium", "silver"),
    ),
    (
        "forestry_1.12.2-5.8.2.425.jar",
        "forestry:resources",
        "forestry/textures/blocks/ores/{}.png",
        ("apatite", "copper", "tin"),
    ),
    (
        "ProjectRed-1.12.2-4.9.4.120-world.jar",
        "projectred-exploration:ore",
        "projectred/textures/blocks/world/{}_ore.png",
        ("ruby", "sapphire", "peridot", "copper", "tin", "silver", "electrotine"),
    ),
)


def write_json(pack, path, value):
    pack.writestr(path, json.dumps(value, indent=2) + "\n")


def main():
    mappings = {}
    base = f"assets/{NAMESPACE}"
    with ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Tekkit 2 1.2.6 ore models for BlueMap"}
        })
        for jar_name, block, texture_path, ores in ORE_GROUPS:
            with ZipFile(MODS / jar_name) as jar:
                namespace = block.split(":")[0].replace("-", "_")
                for meta, ore in enumerate(ores):
                    path = f"{namespace}/{ore}_ore"
                    resource = f"{NAMESPACE}:{path}"
                    state_name = path.replace('/', '_')
                    mappings[f"{block}:{meta}"] = f"{NAMESPACE}:{state_name}[ore=true]"
                    pack.writestr(f"{base}/textures/blocks/{path}.png",
                                  jar.read(f"assets/{texture_path.format(ore)}"))
                    write_json(pack, f"{base}/models/block/{path}.json", {
                        "parent": "minecraft:block/cube_all",
                        "textures": {"all": f"{NAMESPACE}:blocks/{path}"},
                    })
                    write_json(pack, f"{base}/blockstates/{state_name}.json", {
                        "variants": {"ore=true": {"model": resource}},
                    })
        write_json(pack, f"{base}/bluemap/blockIds.json", mappings)
    with ZipFile(PACK) as pack:
        assert pack.testzip() is None
    print(f"{PACK.name}: {len(mappings)} ore mappings")


if __name__ == "__main__":
    main()
