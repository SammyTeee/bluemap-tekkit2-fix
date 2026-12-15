"""Convert selected BuildCraft machine blockstates to BlueMap 1.5.5 models."""
import json
from zipfile import ZIP_DEFLATED, ZipFile

from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_buildcraft"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-buildcraft-machines-1.2.6.zip"
JAR = MODS / "buildcraft-all-7.99.24.8.jar"
HORIZONTAL = ("south", "west", "north", "east")
DIRECTIONS = ("down", "up", "north", "south", "west", "east")
FACED_BLOCKS = {
    "buildcraftbuilders:quarry": "buildcraftbuilders:quarry",
    "buildcraftbuilders:builder": "buildcraftbuilders:builder/main",
    "buildcraftbuilders:filler": "buildcraftbuilders:filler/main",
    "buildcraftbuilders:architect": "buildcraftbuilders:architect_off",
    "buildcraftbuilders:library": "buildcraftbuilders:library",
    "buildcraftbuilders:replacer": "buildcraftbuilders:replacer",
    "buildcraftfactory:mining_well": "buildcraftfactory:mining_well",
}
FIXED_BLOCKS = {
    "buildcraftbuilders:frame": "buildcraftbuilders:frame/base",
    "buildcraftfactory:pump": "buildcraftfactory:pump",
    "buildcraftfactory:tank": "buildcraftfactory:tank",
    "buildcraftfactory:autoworkbench_item": "buildcraftfactory:autoworkbench_item",
    "buildcrafttransport:filtered_buffer": "buildcrafttransport:filtered_buffer",
}


def read_json(jar, resource, group):
    namespace, path = resource.split(":", 1)
    return json.loads(jar.read(f"assets/{namespace}/{group}/{path}.json"))


def main():
    mappings, written_textures = {}, set()
    with ZipFile(JAR) as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static BuildCraft machines for BlueMap 1.5.5"}
        })

        def add_model(block, source):
            name = block.replace(":", "_")
            data = read_json(jar, source, "models/block")
            textures = data.get("textures", {})
            if all(face in textures for face in DIRECTIONS):
                data["parent"] = "minecraft:block/cube"
            for value in sorted(set(textures.values())):
                if value.startswith(("#", "minecraft:")):
                    continue
                namespace, path = value.split(":", 1)
                filename = f"assets/{namespace}/textures/{path}.png"
                if filename not in written_textures:
                    pack.writestr(filename, jar.read(filename))
                    written_textures.add(filename)
            write_json(pack, f"{BASE}/models/block/{name}.json", data)
            return f"{NS}:{name}"

        def add_state(block, metadata, model, **rotation):
            path = block.replace(":", "_")
            name = f"{path}_{metadata}"
            mappings[f"{block}:{metadata}"] = f"{NS}:{name}[render=static]"
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": model, **rotation}},
            })

        for block, source in FACED_BLOCKS.items():
            state = read_json(jar, block, "blockstates")
            model = add_model(block, source)
            for metadata, direction in enumerate(HORIZONTAL):
                rotation = state["variants"]["facing"][direction]
                add_state(block, metadata, model, **rotation)

        for block, source in FIXED_BLOCKS.items():
            add_state(block, 0, add_model(block, source))

        block = "buildcraftfactory:chute"
        model = add_model(block, block)
        state = read_json(jar, block, "blockstates")
        for metadata, direction in enumerate(DIRECTIONS):
            transform = state["variants"]["facing"][direction]["submodel"]["main"]
            add_state(block, metadata, model, x=transform["x"], y=transform["y"])

        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{PACK.name}: {len(mappings)} machine states")


if __name__ == "__main__":
    main()
