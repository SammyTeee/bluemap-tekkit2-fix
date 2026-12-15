"""Identify the in-world blocks behind BlueMap's visible fallback cubes."""
from collections import Counter
import csv
import gzip
import json
import math
from pathlib import Path
import re
import sys

import nbtlib
from scan import OUT, ROOT, SAVE, read_region


def missing_faces(root):
    textures = json.loads((root / "textures.json").read_text())["textures"]
    missing = next(i for i, texture in enumerate(textures)
                   if texture["id"] == "assets/bluemap/textures/blocks/missing.png")
    settings = json.loads((root / "settings.json").read_text())["maps"]["world"]["hires"]
    size, origin = settings["tileSize"], settings["translate"]
    faces = Counter()
    for tile in (root / "world/hires").glob("**/*.gz"):
        match = re.fullmatch(r"x(-?\d(?:/\d)*)/z(-?\d(?:/\d)*)\.json\.gz", tile.relative_to(root / "world/hires").as_posix())
        tx, tz = (int(part.replace("/", "")) for part in match.groups())
        offset = (tx * size["x"] + origin["x"], 0, tz * size["z"] + origin["z"])
        with gzip.open(tile, "rt") as compressed:
            data = json.load(compressed)["data"]
        positions = data["attributes"]["position"]["array"]
        normals = data["attributes"]["normal"]["array"]
        for group in data["groups"]:
            if group["materialIndex"] != missing:
                continue
            for vertex in range(group["start"], group["start"] + group["count"], 3):
                i = vertex * 3
                point = tuple(math.floor(offset[axis] + (positions[i + axis] + positions[i + 3 + axis]
                              + positions[i + 6 + axis]) / 3 - normals[i + axis] / 100)
                              for axis in range(3))
                faces[point] += 1
    return faces


def lookup_blocks(points):
    level = nbtlib.load(SAVE / "level.dat")
    registry = {int(item["V"]): str(item["K"])
                for item in level["FML"]["Registries"]["minecraft:blocks"]["ids"]}
    wanted = {}
    for x, y, z in points:
        wanted.setdefault((x // 16, z // 16), {}).setdefault(y // 16, []).append((x, y, z))
    for region in sorted({(cx // 32, cz // 32) for cx, cz in wanted}):
        path = SAVE / "region" / f"r.{region[0]}.{region[1]}.mca"
        if not path.is_file():
            continue
        for chunk in read_region(path):
            sections = wanted.get((int(chunk["xPos"]), int(chunk["zPos"])), {})
            for section in chunk.get("Sections", []):
                block_ids = section["Blocks"].tobytes()
                add = section["Add"].tobytes() if "Add" in section else bytes(2048)
                meta = section["Data"].tobytes()
                for x, y, z in sections.get(int(section["Y"]), []):
                    pos = (y % 16) * 256 + (z % 16) * 16 + (x % 16)
                    shift = (pos % 2) * 4
                    block_id = block_ids[pos] | (((add[pos // 2] >> shift) & 15) << 8)
                    metadata = (meta[pos // 2] >> shift) & 15
                    yield (x, y, z), f"{registry.get(block_id, block_id)}:{metadata}"


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "map-terrain/web/data"
    points = missing_faces(root)
    rows = [(key, *point, points[point]) for point, key in lookup_blocks(points)]
    rows.sort()
    with (OUT / "visible-missing-blocks.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("mapping_key", "x", "y", "z", "missing_triangles"))
        writer.writerows(rows)
    counts = Counter(row[0] for row in rows)
    print(f"{len(rows)} located fallback blocks out of {len(points)} mesh positions")
    for key, count in counts.most_common(20):
        print(count, key)
