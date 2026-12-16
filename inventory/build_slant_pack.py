"""Build static slants for BlueMap's cuboid-based model renderer."""
import math
from zipfile import ZipFile, ZIP_DEFLATED

from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_slants"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-slants-1.2.6.zip"


def face():
    return {"texture": "#frame"}


def frame_element(low, high, hidden=()):
    return {"from": low, "to": high, "faces": {
        side: face() for side in ("down", "up", "north", "south", "west", "east")
        if side not in hidden
    }}


def frame_shapes():
    cube = [frame_element([0, 0, 0], [16, 16, 16])]
    yield "block", 0, cube
    for meta in range(2):
        yield "double_slab", meta, cube
        yield "wall", meta, [frame_element([4, 0, 4], [12, 16, 12])]
    yield "fence", 0, [frame_element([6, 0, 6], [10, 16, 10])]
    for meta in range(3):
        bottom = 0 if meta == 2 else 8
        yield "slab", meta, [frame_element([0, bottom, 0], [16, bottom + 8, 16])]
        for trigger in ("all", "items", "mobs", "player"):
            height = 0.5 if meta == 2 else 1
            yield f"pressure_plate_{trigger}", meta, [frame_element([1, 0, 1], [15, height, 15])]
    for meta in range(8):
        facing = meta % 4
        top = meta >= 4
        step_y, base_y = (0, 8) if top else (8, 0)
        x0, z0, x1, z1 = ((8, 0, 16, 16), (0, 0, 8, 16),
                          (0, 8, 16, 16), (0, 0, 16, 8))[facing]
        yield "stairs", meta, [
            frame_element([0, base_y, 0], [16, base_y + 8, 16]),
            frame_element([x0, step_y, z0], [x1, step_y + 8, z1],
                          hidden=("up" if top else "down",)),
        ]


def shape(kind):
    # A rotated face covers the diagonal. Thin slices approximate the triangular edges.
    run = 8 * math.sqrt(2)
    if kind == 1:
        plane = {"from": [8, 0, 8-run], "to": [8, 16, 8+run],
                 "rotation": {"origin": [8, 8, 8], "axis": "y", "angle": -45},
                 "faces": {"east": {**face(), "uv": [0, 0, 16, 16]}}}
    else:
        plane = {"from": [0, 8, 8-run], "to": [16, 8, 8+run],
                 "rotation": {"origin": [8, 8, 8], "axis": "x", "angle": 45 if kind == 0 else -45},
                 "faces": {"up" if kind == 0 else "down": {**face(), "uv": [0, 0, 16, 16]}}}
    elements = [plane]
    for z in range(16):
        limit = 15 - z
        if kind == 0:
            bottom, top = [0, 0, z], [16, limit, z + 1]
            sides = ["down", "west", "east"]
        elif kind == 1:
            bottom, top = [0, 0, z], [limit, 16, z + 1]
            sides = ["down", "up", "west"]
        else:
            bottom, top = [0, z + 1, z], [16, 16, z + 1]
            sides = ["up", "west", "east"]
        if z == 0:
            sides.append("north")
        if limit:
            elements.append({"from": bottom, "to": top, "faces": {side: face() for side in sides}})
    return elements


def corner_shape(direction, upside_down, inner):
    # Both corner types use these high edges in metadata order.
    high_x, high_z = ((0, 0), (1, 0), (1, 1), (0, 1))[direction]
    elements = []
    for x in range(0, 16, 2):
        for z in range(0, 16, 2):
            hx = x + 2 if high_x else 16 - x
            hz = z + 2 if high_z else 16 - z
            height = max(hx, hz) if inner else min(hx, hz)
            low, high = (16 - height, 16) if upside_down else (0, height)
            uv = {
                'up': [x, z, x + 2, z + 2], 'down': [x, z, x + 2, z + 2],
                'north': [x, 16 - high, x + 2, 16 - low],
                'south': [x, 16 - high, x + 2, 16 - low],
                'west': [z, 16 - high, z + 2, 16 - low],
                'east': [z, 16 - high, z + 2, 16 - low],
            }
            elements.append({'from': [x, low, z], 'to': [x + 2, high, z + 2],
                             'faces': {side: {**face(), 'uv': uv[side]} for side in uv}})
    return elements


def main():
    mappings = {}
    with ZipFile(MODS / "blockcraftery-1.12.2-1.3.1.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Static Blockcraftery slants"}})
        for suffix in ("", "_reinforced"):
            texture = "editable_block" + suffix
            path = f"textures/blocks/{texture}.png"
            pack.writestr(f"{BASE}/{path}", jar.read(f"assets/blockcraftery/{path}"))
            for kind, meta, elements in frame_shapes():
                block = f"editable_{kind}{suffix}"
                name = f"{block}_meta_{meta}"
                resource = f"{NS}:{name}"
                mappings[f"blockcraftery:{block}:{meta}"] = resource + "[render=static]"
                write_json(pack, f"{BASE}/models/block/{name}.json", {
                    "textures": {"frame": f"{NS}:blocks/{texture}", "particle": "#frame"},
                    "elements": elements,
                })
                write_json(pack, f"{BASE}/blockstates/{name}.json", {
                    "variants": {"render=static": {"model": resource}},
                })
            block = "editable_slant" + suffix
            for kind in range(3):
                model = f"{block}_{kind}"
                write_json(pack, f"{BASE}/models/block/{model}.json", {
                    "textures": {"frame": f"{NS}:blocks/{texture}", "particle": "#frame"},
                    "elements": shape(kind),
                })
                rotations = (0, 90, 180, 270) if kind == 1 else (0, 180, 270, 90)
                for direction, angle in enumerate(rotations):
                    meta = kind * 4 + direction
                    state = f"{block}_meta_{meta}"
                    mappings[f"blockcraftery:{block}:{meta}"] = f"{NS}:{state}[render=static]"
                    write_json(pack, f"{BASE}/blockstates/{state}.json", {
                        "variants": {"render=static": {"model": f"{NS}:{model}", "y": angle}},
                    })
            for kind in ('outer', 'inner'):
                block = f'editable_{kind}_corner{suffix}'
                for meta in range(8):
                    name = f'{block}_meta_{meta}'
                    resource = f'{NS}:{name}'
                    mappings[f'blockcraftery:{block}:{meta}'] = resource + '[render=static]'
                    write_json(pack, f'{BASE}/models/block/{name}.json', {
                        'textures': {'frame': f'{NS}:blocks/{texture}', 'particle': '#frame'},
                        'elements': corner_shape(meta % 4, meta >= 4, kind == 'inner'),
                    })
                    write_json(pack, f'{BASE}/blockstates/{name}.json', {
                        'variants': {'render=static': {'model': resource}},
                    })
            block = f"editable_trap_door{suffix}"
            for meta in range(16):
                if meta & 4:
                    low, high = (
                        ([0, 0, 13], [16, 16, 16]), ([0, 0, 0], [16, 16, 3]),
                        ([13, 0, 0], [16, 16, 16]), ([0, 0, 0], [3, 16, 16]),
                    )[meta & 3]
                else:
                    bottom = 13 if meta & 8 else 0
                    low, high = [0, bottom, 0], [16, bottom + 3, 16]
                name = f"{block}_meta_{meta}"
                resource = f"{NS}:{name}"
                mappings[f"blockcraftery:{block}:{meta}"] = resource + "[render=static]"
                write_json(pack, f"{BASE}/models/block/{name}.json", {
                    "textures": {"frame": f"{NS}:blocks/{texture}"},
                    "elements": [{"from": low, "to": high, "faces": {
                        side: face() for side in ("down", "up", "north", "south", "west", "east")}}],
                })
                write_json(pack, f"{BASE}/blockstates/{name}.json", {
                    "variants": {"render=static": {"model": resource}},
                })
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)


if __name__ == "__main__":
    main()
