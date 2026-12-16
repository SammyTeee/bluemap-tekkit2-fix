"""Extract the original inactive IC2 Classic machine textures by saved type."""
from contextlib import ExitStack
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_ic2_machines"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-ic2-machines-1.2.6.zip"
# BlockMultiID's face offsets when the tile faces north. Facing and activity
# are supplied by the tile entity, so the pack uses the inactive north state.
FACES = {"down": 0, "up": 1, "north": 3, "south": 2, "west": 5, "east": 4}
SHEETS = (
    ("blockgenerator", "block_generator", 17, 15),
    ("blockcompactedgenerator", "block_generator_compact", 16, 9),
    ("blockmachinelv", "block_machine_lv", 16, 16),
    ("blockmachinelv2", "block_machine_lv_2", 16, 8),
    ("blockmachinemv", "block_machine_mv", 16, 14),
    ("blockmachinehv", "block_machine_hv", 16, 7),
    ("blockelectric", "block_electric", 16, 14),
    ("blockpersonal", "block_personal", 16, 9),
    ("chargepad", "block_pads", 4, 4),
)
UNMAPPED_VARIANTS = {
    "blockelectric": {6, 7},  # No machine type uses these columns.
    "blockpersonal": {3, 5, 6, 7},  # Custom chest, energy subtypes, and unused columns.
}


def main():
    mappings = {}
    with ExitStack() as stack:
        ic2 = stack.enter_context(ZipFile(MODS / "IC2Classic-1.12.2-1.5.11.jar"))
        solar = stack.enter_context(ZipFile(MODS / "advancedsolars-1.0.11.jar"))
        pack = stack.enter_context(ZipFile(PACK, "w", ZIP_DEFLATED))
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static IC2 Classic generators and machines"}
        })
        atlases = [("ic2", ic2, *entry) for entry in SHEETS]
        atlases.extend(("advancedsolars", solar, panel, panel, 1, 1)
                       for panel in ("advancedsolarpanel", "hybridsolarpanel", "ultimatesolarpanel"))
        for namespace, jar, block, sheet, columns, count in atlases:
            asset = f"assets/{namespace}/textures/sprites/{sheet}.png"
            with Image.open(BytesIO(jar.read(asset))) as atlas:
                if atlas.size != (columns * 16, 12 * 16):
                    raise ValueError(f"Unexpected sprite layout for {sheet}: {atlas.size}")
                for meta in range(count):
                    if meta in UNMAPPED_VARIANTS.get(block, ()):
                        continue
                    name = f"{block}_{meta}"
                    faces = {}
                    for face, row in FACES.items():
                        x, y = meta * 16, row * 16
                        path = f"blocks/{name}/{face}"
                        sprite = BytesIO()
                        atlas.crop((x, y, x+16, y+16)).save(sprite, "PNG")
                        pack.writestr(f"{BASE}/textures/{path}.png", sprite.getvalue())
                        faces[face] = f"{NS}:{path}"
                    faces["particle"] = faces["north"]
                    model = {
                        "parent": "minecraft:block/cube", "textures": faces,
                    }
                    if block == "chargepad":
                        model = {
                            "textures": faces,
                            "elements": [{
                                "from": [0, 0, 0], "to": [16, 4, 16],
                                "faces": {
                                    face: {"texture": f"#{face}", "uv": [0, 12, 16, 16]
                                           if face not in ("up", "down") else [0, 0, 16, 16]}
                                    for face in FACES
                                },
                            }],
                        }
                    write_json(pack, f"{BASE}/models/block/{name}.json", model)
                    state = f"{NS}:{name}"
                    write_json(pack, f"{BASE}/blockstates/{name}.json", {
                        "variants": {"render=static": {"model": state}},
                    })
                    mappings[f"{namespace}:{block}:{meta}"] = state + "[render=static]"
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} static IC2 machine states")


if __name__ == "__main__":
    main()
