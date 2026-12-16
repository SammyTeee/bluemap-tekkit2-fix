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


def frame_model(jar):
    """Extend the frame lattice to each boundary with the original connection shape."""
    frame = read_json(jar, "buildcraftbuilders:frame/base", "models/block")
    axes = (("west", "east"), ("down", "up"), ("north", "south"))
    for axis, ends in enumerate(axes):
        faces = {face: {"texture": "#all"} for face in DIRECTIONS if face not in ends}
        for start, end in ((0, 4), (12, 16)):
            lower, upper = [4, 4, 4], [12, 12, 12]
            lower[axis], upper[axis] = start, end
            frame["elements"].extend((
                {"from": lower, "to": upper, "faces": faces},
                {"from": upper, "to": lower, "faces": faces},
            ))
    return frame


def engine_model(jar, source, creative):
    skin = read_json(jar, source, "models/block")["textures"]
    template = read_json(jar, "buildcraftlib:engine_base", "models/block")
    trunk = "#trunk_creative" if creative else "#trunk_blue"
    textures = {key[1:]: value for key, value in skin.items()}
    textures.update(chamber=template["textures"]["#chamber"],
                    trunk=f"buildcraftlib:blocks/engine/{trunk[1:]}")
    elements = []
    for element in template["elements"]:
        for field in ("from", "to"):
            element[field] = [int(value.partition(" ")[0]) + 3 if isinstance(value, str) else value
                              for value in element[field]]
        for face in element["faces"].values():
            face["texture"] = "#trunk" if face["texture"] == "trunk_tex" else face["texture"].strip("'")
        elements.append({field: element[field] for field in ("from", "to", "faces")})
    return {"textures": textures, "elements": elements}


def main():
    mappings, written_textures = {}, set()
    with ZipFile(JAR) as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static BuildCraft machines for BlueMap 1.5.5"}
        })

        def add_model(block, source, name=None, data=None):
            name = name or block.replace(":", "_")
            if data is None:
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
            model = frame_model(jar) if block == "buildcraftbuilders:frame" else None
            add_state(block, 0, add_model(block, source, data=model))

        block = "buildcraftcore:engine"
        engines = ("buildcraftcore:engine_redstone", "buildcraftenergy:engine_stone",
                   "buildcraftenergy:engine_iron", "buildcraftcore:engine_creative")
        for meta, source in enumerate(engines):
            model = engine_model(jar, source, creative=meta == 3)
            name = f"buildcraft_engine_{meta}"
            add_state(block, meta, add_model(block, source, name, model), x=90, y=90)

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
