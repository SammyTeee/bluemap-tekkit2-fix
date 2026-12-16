"""Verify the mined basin and rendered frame in the local Tekkit 2 test world."""
import argparse
import gzip
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from scan import SAVE, read_region
from trace_missing import lookup_blocks

FRAME = "assets/buildcraftbuilders/textures/blocks/frame/default.png"
PAD = "assets/galacticraftcore/textures/blocks/landing_pad.png"
POSITIONS = {(x, y, z) for x in range(10, 23) for y in range(94, 102) for z in range(-57, -43)}


def rendered_material(data, texture_id, positions):
    settings = json.loads((data / "settings.json").read_text())["maps"]["world"]["hires"]
    textures = json.loads((data / "textures.json").read_text())["textures"]
    material = next(i for i, texture in enumerate(textures) if texture["id"] == texture_id)
    hires = data / "world/hires"
    found = defaultdict(set)
    for tile in hires.glob("**/*.json.gz"):
        match = re.fullmatch(r"x(-?\d(?:/\d)*)/z(-?\d(?:/\d)*)\.json\.gz", tile.relative_to(hires).as_posix())
        x, z = (int(part.replace("/", "")) for part in match.groups())
        size, origin = settings["tileSize"], settings["translate"]
        offset = (x * size["x"] + origin["x"], 0, z * size["z"] + origin["z"])
        if not any(offset[0] <= x < offset[0] + size["x"] and offset[2] <= z < offset[2] + size["z"]
                   for x, _, z in positions):
            continue
        with gzip.open(tile, "rt") as handle:
            mesh = json.load(handle)["data"]
        vertices = mesh["attributes"]["position"]["array"]
        normals = mesh["attributes"]["normal"]["array"]
        for group in mesh["groups"]:
            if group["materialIndex"] != material:
                continue
            for vertex in range(group["start"], group["start"] + group["count"], 3):
                start = 3 * vertex
                triangle = [tuple(vertices[start + 3 * v + a] + offset[a] for a in range(3))
                            for v in range(3)]
                block = tuple(math.floor(sum(p[a] for p in triangle) / 3 - normals[start + a] / 100)
                              for a in range(3))
                found[block].update(triangle)
    return found


def main(data):
    blocks = dict(lookup_blocks(POSITIONS))
    basin = {(x, z) for x in range(12, 21) for z in range(-54, -45)}
    if any(blocks.get((x, 95, z)) != "minecraft:air:0" or
           blocks.get((x, 94, z)) != "minecraft:bedrock:0" for x, z in basin):
        raise SystemExit("The 9 by 9 quarry basin is not cleared down to its bedrock floor")
    frame = {position for position, block in blocks.items() if block == "buildcraftbuilders:frame:0"}
    if len(frame) != 92:
        raise SystemExit(f"Expected 92 BuildCraft frame blocks, found {len(frame)}")
    mesh = rendered_material(data, FRAME, POSITIONS)
    for position in sorted(frame):
        if position not in mesh:
            raise SystemExit(f"Missing frame geometry at {position}")
        for axis in range(3):
            adjacent = tuple(value + (a == axis) for a, value in enumerate(position))
            if adjacent not in frame:
                continue
            boundary = position[axis] + 1
            edges = [set(p for p in mesh[block] if math.isclose(p[axis], boundary, abs_tol=1e-5))
                     for block in (position, adjacent)]
            if not edges[0] & edges[1]:
                raise SystemExit(f"Gap in frame mesh between {position} and {adjacent}")
    print("Verified the excavated 9 by 9 basin, intact bedrock, and all 92 connected frame blocks.")


def verify_launch_pads(data):
    pads = {(35, 96, z) for z in (-50, -43, -36)}
    cells = {(x + dx, y, z + dz) for x, y, z in pads for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    placed = dict(lookup_blocks(cells))
    expected_blocks = {cell: "galacticraftcore:landing_pad_full:0" if cell in pads
                       else "galacticraftcore:block_multi:2" for cell in cells}
    if placed != expected_blocks:
        raise SystemExit("An assembled launch pad cell is missing from the test world")
    rendered = rendered_material(data, PAD, cells)
    if not cells <= rendered.keys():
        raise SystemExit(f"Missing launch pad geometry at {sorted(cells - rendered.keys())}")
    expected = {"galacticraftcore:rocket_t1": -50, "galacticraftplanets:rocket_t2": -43,
                "galacticraftplanets:rocket_t3": -36}
    parked = set()
    for chunk in read_region(SAVE / "region/r.0.-1.mca"):
        for entity in chunk.get("Entities", []):
            name = str(entity["id"])
            if name in expected and int(entity["launchPhase"]) == 1:
                location = tuple(math.floor(float(coordinate)) for coordinate in entity["Pos"])
                if location == (35, 96, expected[name]):
                    parked.add(name)
    if parked != expected.keys():
        raise SystemExit(f"Missing parked rocket entities: {sorted(expected.keys() - parked)}")
    print("Verified all 27 cells of three assembled rocket pads and their parked rockets in the Minecraft save.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("--launch-pads", action="store_true")
    args = parser.parse_args()
    main(args.data)
    if args.launch_pads:
        verify_launch_pads(args.data)
