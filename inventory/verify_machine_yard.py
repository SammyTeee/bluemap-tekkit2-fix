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
slants = set()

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
        if texture == "assets/minecraft/textures/blocks/stone.png":
            continue
        for vertex in range(group["start"], group["start"] + group["count"], 3):
            i = 3 * vertex
            point = tuple(math.floor(offset[a] + (positions[i+a] + positions[i+3+a] + positions[i+6+a]) / 3
                          - normals[i+a] / 100) for a in range(3))
            if point in placements:
                materials[point].add(texture)
                if "/tekkit2_slants/" in texture and sum(abs(n) > 0.1 for n in normals[i:i + 3]) >= 2:
                    slants.add(placements[point])
                if texture.startswith("assets/tekkit2_ic2_machines/"):
                    ic2_faces[placements[point]].add((texture, tuple(round(v) for v in normals[i:i + 3])))
                if texture.endswith("/refinery_front.png"):
                    refinery_fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))
                if texture.endswith("/laser_drill_front.png"):
                    laser_fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))
                if texture.endswith("/quarry/normal/front.png"):
                    fronts[placements[point]].add(tuple(round(v) for v in normals[i:i + 3]))

missing = set(placements) - materials.keys()
if missing:
    raise SystemExit(f"No machine geometry at {[(point, placements[point]) for point in sorted(missing)]}")
for meta, expected in enumerate(((0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0))):
    name = f"buildcraftbuilders:quarry:{meta}"
    if name in placements.values() and fronts[name] != {expected}:
        raise SystemExit(f"Quarry orientation incorrect for {name}: {fronts[name]}")
for point, key in placements.items():
    namespace = key.split(":", 1)[0]
    if namespace in {"railcraft", "industrialforegoing", "galacticraftcore"}:
        if not any(texture.startswith(f"assets/{namespace}/") for texture in materials[point]):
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
                        ("blockmachine", "blockgenerator", "blockcompactedgenerator"))}
if set(ic2_faces) != expected_ic2:
    raise SystemExit(f"Missing IC2 machine models: {sorted(expected_ic2 - ic2_faces.keys())}")

chisel = {point: key for point, key in placements.items() if key.startswith("chisel:")}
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
print(f"Verified {len(placements)} placements, {len(slants)} diagonal slant states, four quarry fronts, and no pink material.")
