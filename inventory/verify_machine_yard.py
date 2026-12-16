"""Verify the rendered machine yard at every placement coordinate."""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
data = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "map-machines/web/data"
with (ROOT / "inventory/machine-yard.csv").open(encoding="utf-8", newline="") as handle:
    placements = {tuple(int(row[axis]) for axis in "xyz"): row["mapping_key"]
                  for row in csv.DictReader(handle)}
settings = json.loads((data / "settings.json").read_text())["maps"]["machines"]["hires"]
textures = json.loads((data / "textures.json").read_text())["textures"]
size, translate = settings["tileSize"], settings["translate"]
materials = defaultdict(set)
fronts = defaultdict(set)
laser_fronts = defaultdict(set)
refinery_fronts = defaultdict(set)
ic2_faces = defaultdict(set)
pad_heights = defaultdict(set)
launch_faces = defaultdict(set)
slants = set()
corners = defaultdict(set)
frame_vertices = defaultdict(set)
table_doors = defaultdict(set)
logistics_faces = defaultdict(set)
table_atlas = "assets/tekkit2_fixtures/textures/blocks/crafting_table_iv.png"
forestry_fronts = defaultdict(set)
detector_fronts = defaultdict(set)
rail_slopes = set()
caltrop_normals = set()
cable_vertices = defaultdict(set)
grid_faces = set()
grid_texture = "assets/translocators/textures/blocks/crafting_grid.png"
caltrop_texture = "assets/tekkit2_fixtures/textures/blocks/caltrop.png"
forestry_front_textures = {
    "apiary": "assets/forestry/textures/blocks/apiary.2.png",
    "bee_house": "assets/forestry/textures/blocks/beehouse.2.png",
    "fabricator": "assets/forestry/textures/blocks/fabricator.3.png",
}

for tile in data.glob("machines/hires/**/*.json.gz"):
    match = re.fullmatch(r"x(-?\d(?:/\d)*)/z(-?\d(?:/\d)*)\.json\.gz", tile.relative_to(data / "machines/hires").as_posix())
    x, z = (int(part.replace("/", "")) for part in match.groups())
    offset = (x * size["x"] + translate["x"], 0, z * size["z"] + translate["z"])
    with gzip.open(tile, "rt") as handle:
        mesh = json.load(handle)["data"]
    positions = mesh["attributes"]["position"]["array"]
    normals = mesh["attributes"]["normal"]["array"]
    for group in mesh["groups"]:
        texture = textures[group["materialIndex"]]["id"]
        if texture == "assets/bluemap/textures/blocks/missing.png" and group["count"]:
            raise SystemExit(f"Pink fallback in {tile}")
        for vertex in range(group["start"], group["start"] + group["count"], 3):
            i = 3 * vertex
            inward = 0.0001 if texture == grid_texture else 0.01
            point = tuple(math.floor(offset[a] + (positions[i+a] + positions[i+3+a] + positions[i+6+a]) / 3
                          - normals[i+a] * inward) for a in range(3))
            if point in placements:
                materials[point].add(texture)
                if "/tekkit2_slants/" in texture and sum(abs(n) > 0.1 for n in normals[i:i + 3]) >= 2:
                    slants.add(placements[point])
                key = placements[point]
                if key == "reforged:caltrop:0" and texture == caltrop_texture:
                    caltrop_normals.add(tuple(round(n, 3) for n in normals[i:i+3]))
                if key.startswith(("cableflux:", "fluxcables:")):
                    for v in range(3):
                        cable_vertices[key].add(tuple(round(
                            16 * (positions[i + 3*v + axis] + offset[axis] - point[axis]), 3
                        ) for axis in range(3)))
                if key == "translocators:craftinggrid:0" and texture == grid_texture and normals[i+1] > 0.99:
                    grid_faces.add(round(positions[i+1] - point[1], 4))
                if key.startswith("blockcraftery:editable_") and "/tekkit2_slants/" in texture:
                    for v in range(3):
                        frame_vertices[key].add(tuple(round(
                            16 * (positions[i + 3*v + axis] + offset[axis] - point[axis]), 4
                        ) for axis in range(3)))
                if texture == "assets/railcraft/textures/blocks/detector_any_1.png":
                    detector_fronts[key].add(tuple(round(n) for n in normals[i:i + 3]))
                if key.startswith("railcraft:track_flex_abandoned:") and texture.endswith("/abandoned_flat_0.png"):
                    if sum(abs(n) > 0.1 for n in normals[i:i + 3]) >= 2:
                        rail_slopes.add(key)
                if key.startswith("forestry:") and texture == forestry_front_textures.get(key.split(":")[1]):
                    forestry_fronts[key].add(tuple(round(n) for n in normals[i:i + 3]))
                if key.startswith("logisticspipes:"):
                    logistics_faces[key].add(tuple(round(n) for n in normals[i:i + 3]))
                if texture == table_atlas and key.startswith("craftingtableiv:") and abs(normals[i + 1]) < 0.1:
                    spans = [round((max(positions[i + 3*v + axis] for v in range(3)) -
                                    min(positions[i + 3*v + axis] for v in range(3))) * 16)
                             for axis in range(3)]
                    if spans[1] == 16 and max(spans[0], spans[2]) == 13:
                        table_doors[key].add(tuple(round(n) for n in normals[i:i + 3]))
                if key.startswith(('blockcraftery:editable_outer_corner:', 'blockcraftery:editable_outer_corner_reinforced:')) and normals[i + 1] > 0.9:
                    for v in range(3):
                        corners[key].add(tuple(round(positions[i + 3*v + axis] + offset[axis] - point[axis], 5) for axis in range(3)))
                if key.startswith(("galacticraftcore:landing_pad", "galacticraftcore:block_multi:", "zettaindustries:quarryfixer:")):
                    normal = tuple(round(v) for v in normals[i:i + 3])
                    launch_faces[key].add((texture.rsplit("/", 1)[-1], normal, positions[i+1]))
                if texture.startswith("assets/tekkit2_ic2_machines/"):
                    ic2_faces[placements[point]].add((texture, tuple(round(v) for v in normals[i:i + 3])))
                    if key.startswith("ic2:chargepad:") and normals[i + 1] > 0.9:
                        pad_heights[key].add(round(positions[i + 1] - point[1], 6))
                if texture.endswith("/refinery_front.png"):
                    refinery_fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))
                if texture.endswith("/laser_drill_front.png"):
                    laser_fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))
                if texture.endswith("/quarry/normal/front.png"):
                    fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))

if "reforged:caltrop:0" in placements.values() and sum(
    abs(x) > 0.1 and abs(z) > 0.1 for x, _, z in caltrop_normals
) < 8:
    raise SystemExit(f"Missing rotated caltrop faces: {sorted(caltrop_normals)}")
if "translocators:craftinggrid:0" in placements.values() and grid_faces != {0.001}:
    raise SystemExit(f"Incorrect Translocators crafting grid faces: {sorted(grid_faces)}")

for point, key in placements.items():
    if key.startswith(("cableflux:", "fluxcables:")):
        block = key.split(":")[1]
        tier = {"lv": "1", "mv": "2", "hv": "3"}.get(block[-2:], block[-1])
        texture = f"assets/cableflux/textures/blocks/fe.{tier}.png"
        expected = {(x, y, z) for x in (5, 11) for y in (5, 11) for z in (5, 11)}
        if materials[point] != {texture} or cable_vertices[key] != expected:
            raise SystemExit(f"Incorrect cable geometry or texture for {key}: {materials[point]}, {cable_vertices[key]}")
    if not key.startswith("blockcraftery:editable_"):
        continue
    _, block, meta = key.split(":")
    kind = block.removeprefix("editable_").removesuffix("_reinforced")
    meta = int(meta)
    bounds = {
        "block": ((0, 0, 0), (16, 16, 16)),
        "double_slab": ((0, 0, 0), (16, 16, 16)),
        "fence": ((6, 0, 6), (10, 16, 10)),
        "wall": ((4, 0, 4), (12, 16, 12)),
        "slab": ((0, 0 if meta == 2 else 8, 0), (16, 8 if meta == 2 else 16, 16)),
        "stairs": ((0, 0, 0), (16, 16, 16)),
    }.get(kind)
    if kind.startswith("pressure_plate_"):
        bounds = ((1, 0, 1), (15, 0.5 if meta == 2 else 1, 15))
    if bounds is None:
        continue
    reinforced = "_reinforced" if block.endswith("_reinforced") else ""
    frame = f"assets/tekkit2_slants/textures/blocks/editable_block{reinforced}.png"
    vertices = frame_vertices[key]
    actual = tuple(tuple(extreme(axis) for axis in zip(*vertices)) for extreme in (min, max))
    if any(len(face) != 3 for face in actual) or any(
        abs(measured - expected) > 0.002
        for measured_face, expected_face in zip(actual, bounds)
        for measured, expected in zip(measured_face, expected_face)
    ) or materials[point] != {frame}:
        raise SystemExit(f"Incorrect frame geometry or texture for {key}: {actual}, {materials[point]}")
    if kind == "stairs":
        axis, low, high = ((0, 8, 16), (0, 0, 8), (2, 8, 16), (2, 0, 8))[meta % 4]
        step = {vertex[axis] for vertex in vertices if vertex[1] == (0 if meta >= 4 else 16)}
        if step != {low, high}:
            raise SystemExit(f"Incorrect stair orientation for {key}: {step}")

invisible = {point for point, key in placements.items() if key == "galacticraftcore:block_multi:3"}
missing = set(placements) - materials.keys() - invisible
if missing:
    raise SystemExit(f"No machine geometry at {[(point, placements[point]) for point in sorted(missing)]}")
registry_states = {}
for filename, namespace in (("tekkit2-registry-statics-1.2.6.zip", "tekkit2_registry_statics"),
                            ("tekkit2-generated-assets-1.2.6.zip", "tekkit2_generated"),
                            ("tekkit2-chisel-registry-1.2.6.zip", "tekkit2_chisel_registry")):
    path = ROOT / "inventory" / filename
    if not path.exists():
        continue
    with ZipFile(path) as pack:
        base = f"assets/{namespace}"
        unpacked = json.loads(pack.read(f"{base}/bluemap/blockIds.json"))
        registry_states.update(unpacked)
        for point, key in placements.items():
            if key not in unpacked:
                continue
            name = unpacked[key].split(":", 1)[1].split("[", 1)[0]
            state = json.loads(pack.read(f"{base}/blockstates/{name}.json"))
            parts = [part["apply"]["model"].split(":", 1)[1] for part in state.get("multipart", [])] or [name]
            textures_by_part = [json.loads(pack.read(f"{base}/models/block/{part}.json"))["textures"]
                                for part in parts]
            expected = {f"assets/{namespace}/textures/{path}.png"
                        for textures in textures_by_part for value in textures.values()
                        for namespace, path in [(value if ":" in value else f"minecraft:{value}").split(":", 1)]}
            if not materials[point] <= expected:
                raise SystemExit(f"Incorrect registry model textures for {key}: {materials[point] - expected}")
for meta, expected in enumerate(((0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0))):
    name = f"buildcraftbuilders:quarry:{meta}"
    if name in placements.values() and fronts[name] != {expected}:
        raise SystemExit(f"Quarry orientation incorrect for {name}: {fronts[name]}")
with ZipFile(ROOT / "inventory/tekkit2-terrain-1.2.6.zip") as pack:
    terrain_states = set(json.loads(pack.read("assets/tekkit2_terrain/bluemap/blockIds.json")))
for point, key in placements.items():
    if point in invisible:
        continue
    namespace = key.split(":", 1)[0]
    if key.startswith("railcraft:detector:"):
        metadata = int(key.rsplit(":", 1)[1])
        front = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))[metadata]
        # The downward detector face can be hidden by the yard's floor.
        if metadata and detector_fronts[key] != {front}:
            raise SystemExit(f"Incorrect Railcraft detector front for {key}")
    if key.startswith("railcraft:track_flex_abandoned:"):
        metadata = int(key.rsplit(":", 1)[1])
        if (key in rail_slopes) != (2 <= metadata <= 5):
            raise SystemExit(f"Incorrect Railcraft slope geometry for {key}")
    if namespace == "forestry" and key.split(":")[1] in forestry_front_textures:
        metadata = int(key.rsplit(":", 1)[1])
        front = ((0, 0, -1), (0, 0, -1), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))[metadata]
        if forestry_fronts[key] != {front}:
            raise SystemExit(f"Incorrect Forestry front orientation for {key}: {forestry_fronts[key]}")
    if namespace == "logisticspipes":
        block = key.split(":")[1]
        expected = {f"assets/tekkit2_fixtures/textures/blocks/logistics_{block}.png"}
        sides = {(sign, 0, 0) for sign in (-1, 1)}
        sides.update((0, sign, 0) for sign in (-1, 1))
        sides.update((0, 0, sign) for sign in (-1, 1))
        if materials[point] != expected or not sides <= logistics_faces[key]:
            raise SystemExit(f"Incorrect Logistics Pipes atlas or missing side for {key}")
    if namespace == "craftingtableiv":
        metadata = int(key.rsplit(":", 1)[1])
        door = ((1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0))[metadata]
        if materials[point] != {table_atlas} or door not in table_doors[key]:
            raise SystemExit(f"Incorrect CraftingTable IV atlas or door orientation for {key}")
    if key not in registry_states and namespace in {"railcraft", "industrialforegoing", "galacticraftcore"}:
        asset_namespace = "tekkit2_terrain" if key in terrain_states else namespace
        if not any(texture.startswith(f"assets/{asset_namespace}/") for texture in materials[point]):
            raise SystemExit(f"No expected {namespace} material on {key} at {point}")

for meta, expected in enumerate(((0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0))):
    name = f"industrialforegoing:laser_drill:{meta}"
    if name in placements.values() and laser_fronts[name] != {expected}:
        raise SystemExit(f"Laser drill orientation incorrect for {name}: {laser_fronts[name]}")

for meta, expected in enumerate(((0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0))):
    name = f"galacticraftcore:refinery:{meta}"
    if name in placements.values() and refinery_fronts[name] != {expected}:
        raise SystemExit(f"Refinery orientation incorrect for {name}: {refinery_fronts[name]}")

for key, faces in ic2_faces.items():
    _, block, meta = key.split(":")
    path = f"assets/tekkit2_ic2_machines/textures/blocks/{block}_{meta}"
    expected = {(f"{path}/north.png", (0, 0, -1)), (f"{path}/up.png", (0, 1, 0))}
    if not expected <= faces:
        raise SystemExit(f"Missing or misplaced IC2 textures for {key}: {expected - faces}")

expected_ic2 = {key for key in placements.values() if key.startswith("ic2:block")
                and any(key.split(":")[1].startswith(group) for group in
                        ("blockmachine", "blockgenerator", "blockcompactedgenerator", "blockelectric",
                         "blockpersonal"))}
expected_ic2.update(key for key in placements.values() if key.startswith("advancedsolars:"))
chargepads = {key for key in placements.values() if key.startswith("ic2:chargepad:")}
expected_ic2.update(chargepads)
for key in chargepads:
    if pad_heights[key] != {0.25}:
        raise SystemExit(f"Incorrect charge pad height for {key}: {pad_heights[key]}")
if set(ic2_faces) != expected_ic2:
    raise SystemExit(f"Missing IC2 machine models: {sorted(expected_ic2 - ic2_faces.keys())}")

for key in placements.values():
    if key.startswith("galacticraftcore:landing_pad"):
        _, block, meta = key.split(":")
        height = 65 + (4 if block.endswith("_full") else 3) / 16
        texture = "landing_pad" if meta == "0" else "buggy_pad" + ("_full" if block.endswith("_full") else "")
        if (texture + ".png", (0, 1, 0), height) not in launch_faces[key]:
            raise SystemExit(f"Incorrect landing pad texture or height for {key}")
    if key in {"galacticraftcore:block_multi:2", "galacticraftcore:block_multi:6"}:
        texture = "landing_pad.png" if key.endswith(":2") else "buggy_pad_full.png"
        if (texture, (0, 1, 0), 65.25) not in launch_faces[key]:
            raise SystemExit(f"Incorrect assembled pad edge for {key}")
    if key.startswith("zettaindustries:quarryfixer:"):
        meta = int(key.rsplit(":", 1)[1])
        top = "quarry_fixer_top_" + ("on" if meta & 1 else "off") + "_1.png"
        normals = ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))
        expected_front = normals[(meta >> 1) & 3]
        faces = {(texture, normal) for texture, normal, _ in launch_faces[key]}
        if not {(top, (0, 1, 0)), ("quarry_fixer_front.png", expected_front)} <= faces:
            raise SystemExit(f"Incorrect Quarry Fixer facing or power texture for {key}: {faces}")

chisel = {point: key for point, key in placements.items() if key.startswith("chisel:") and key not in registry_states}
if chisel:
    with ZipFile(ROOT / "inventory/tekkit2-chisel-1.2.6.zip") as pack:
        base = "assets/tekkit2_chisel"
        mappings = json.loads(pack.read(f"{base}/bluemap/blockIds.json"))
        for point, key in chisel.items():
            name = mappings[key].split(":", 1)[1].split("[", 1)[0]
            model = json.loads(pack.read(f"{base}/models/block/{name}.json"))
            expected_textures = {
                f"assets/{namespace}/textures/{path}.png"
                for namespace, path in (value.split(":", 1) for value in model["textures"].values())
            }
            if materials[point] != expected_textures:
                raise SystemExit(f"Incorrect Chisel textures for {key}: {materials[point]}")

expected_slants = {key for key in placements.values() if key.startswith("blockcraftery:editable_slant")}
if expected_slants != slants:
    raise SystemExit(f"Missing diagonal slant faces: {sorted(expected_slants - slants)}")
expected_corners = {key for key in placements.values() if key.startswith(('blockcraftery:editable_outer_corner:', 'blockcraftery:editable_outer_corner_reinforced:'))}
if corners.keys() != expected_corners:
    raise SystemExit(f'Missing outer-corner geometry: {sorted(expected_corners - corners.keys())}')
for key, vertices in corners.items():
    meta = int(key.rsplit(':', 1)[1]); high_x, high_z = ((0, 0), (1, 0), (1, 1), (0, 1))[meta % 4]
    if meta < 4:
        target_x, target_z = (0.0625 if high_x == 0 else 0.9375), (0.0625 if high_z == 0 else 0.9375)
        near = [v[1] for v in vertices if abs(v[0]-target_x) <= .07 and abs(v[2]-target_z) <= .07]
        if not near or max(near) < .99:
            raise SystemExit(f'Incorrect outer-corner apex for {key}')
print(f"Verified {len(placements)} placements, {len(slants)} diagonal slant states, four quarry fronts, and no pink material.")
