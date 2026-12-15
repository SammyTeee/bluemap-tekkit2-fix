import csv
import io
import json
import re
import struct
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import nbtlib

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "inventory"
SAVE = ROOT / "server/world"
BOUND = 128


def read_region(path):
    data = path.read_bytes()
    for slot in range(1024):
        header = int.from_bytes(data[slot * 4:slot * 4 + 4], "big")
        if header == 0:
            continue
        offset = (header >> 8) * 4096
        length, codec = struct.unpack_from(">IB", data, offset)
        end = offset + 4 + length
        if end > len(data) or length < 1:
            raise ValueError(f"Incomplete chunk {slot} in {path}")
        payload = data[offset + 5:end]
        if codec in (1, 2):
            payload = zlib.decompress(payload, 31 if codec == 1 else 15)
        elif codec != 3:
            raise ValueError(f"Unsupported chunk compression {codec} in {path}")
        yield nbtlib.File.parse(io.BytesIO(payload))["Level"]


def count_blocks(registry):
    counts = Counter()
    examples = {}
    for path in sorted((SAVE / "region").glob("r.*.*.mca")):
        for chunk in read_region(path):
            cx, cz = int(chunk["xPos"]) * 16, int(chunk["zPos"]) * 16
            if cx > BOUND or cx + 15 < -BOUND or cz > BOUND or cz + 15 < -BOUND:
                continue
            for section in chunk.get("Sections", []):
                blocks = section["Blocks"].tobytes()
                meta = section["Data"].tobytes()
                add = section["Add"].tobytes() if "Add" in section else bytes(2048)
                for i, block in enumerate(blocks):
                    shift = (i & 1) * 4
                    block |= ((add[i >> 1] >> shift) & 15) << 8
                    if block == 0 or registry.get(block, "minecraft:").startswith("minecraft:"):
                        continue
                    x, z = cx + (i & 15), cz + ((i >> 4) & 15)
                    if abs(x) > BOUND or abs(z) > BOUND:
                        continue
                    y = int(section["Y"]) * 16 + (i >> 8)
                    key = block, (meta[i >> 1] >> shift) & 15
                    counts[key] += 1
                    if key not in examples or y > examples[key][1]:
                        examples[key] = x, y, z
    return counts, examples


def asset_index():
    jars = []
    state_index = defaultdict(list)
    for path in sorted((ROOT / "server/mods").rglob("*.jar")):
        with ZipFile(path) as jar:
            assets = [
                name for name in jar.namelist()
                if re.match(r"^assets/[^/]+/(blockstates/.*\.json|models/.*\.json|textures/.*\.(png|mcmeta))$", name)
            ]
            namespaces = sorted({name.split("/")[1] for name in assets})
            states = [name for name in assets if "/blockstates/" in name]
            jars.append({
                "jar": path.relative_to(ROOT / "server/mods").as_posix(),
                "namespaces": namespaces,
                "blockstates": len(states),
                "models": sum("/models/" in name for name in assets),
                "textures": sum(name.endswith(".png") for name in assets),
                "asset_paths": assets,
            })
            for name in states:
                _, namespace, _, state_path = name.split("/", 3)
                try:
                    data = json.loads(jar.read(name))
                    shape = "forge" if "forge_marker" in data else "multipart" if "multipart" in data else "variants" if "variants" in data else "other"
                    variants = list(data.get("variants", {}))
                except (ValueError, AttributeError, TypeError):
                    shape, variants = "unparsed", []
                state_index[f"{namespace}:{state_path[:-5]}"].append({
                    "jar": path.name, "path": name, "format": shape, "variants": variants,
                })
    return jars, state_index


def normalize(name):
    namespace, path = name.split(":", 1)
    return namespace, re.sub(r"[^a-z0-9/]", "", path.lower())


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    level = nbtlib.load(SAVE / "level.dat")
    entries = level["FML"]["Registries"]["minecraft:blocks"]["ids"]
    registry = {int(entry["V"]): str(entry["K"]) for entry in entries}
    jars, states = asset_index()
    normalized = defaultdict(list)
    for key, assets in states.items():
        normalized[normalize(key)].extend(assets)
    counts, examples = count_blocks(registry)
    registry_rows = []
    for number, name in sorted(registry.items(), key=lambda pair: pair[1]):
        if name.startswith("minecraft:"):
            continue
        exact = states.get(name, [])
        candidates = normalized.get(normalize(name), []) if not exact else []
        registry_rows.append({
            "registry_name": name,
            "local_numeric_id": number,
            "exact_blockstates": exact,
            "similar_blockstates": candidates,
            "spawn_metadata": [
                {"meta": meta, "count": counts[number, meta], "highest_example_xyz": examples[number, meta]}
                for meta in range(16) if (number, meta) in counts
            ],
        })
    result = {
        "tekkit_version": "1.2.6",
        "spawn_scan_bounds_inclusive": [-BOUND, BOUND],
        "spawn_xyz": [int(level["Data"][f"Spawn{axis}"]) for axis in "XYZ"],
        "jars": jars,
        "blocks": registry_rows,
    }
    (OUT / "tekkit2-assets.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    rows = []
    for block in registry_rows:
        for seen in block["spawn_metadata"]:
            matches = block["exact_blockstates"] or block["similar_blockstates"]
            rows.append({
                "mapping_key": f'{block["registry_name"]}:{seen["meta"]}',
                "count": seen["count"],
                "highest_example_xyz": " ".join(map(str, seen["highest_example_xyz"])),
                "asset_match": "exact" if block["exact_blockstates"] else "similar" if matches else "none",
                "format": " | ".join(item["format"] for item in matches),
                "blockstate": " | ".join(item["path"] for item in matches),
                "jar": " | ".join(item["jar"] for item in matches),
            })
    rows.sort(key=lambda row: (-row["count"], row["mapping_key"]))
    write_csv(OUT / "spawn-blocks.csv", rows)
    print(f'{len(jars)} jars, {len(registry_rows)} modded registry blocks, {len(rows)} observed block/metadata pairs')
    print(f'{sum(bool(block["exact_blockstates"]) for block in registry_rows)} exact and {sum(bool(block["similar_blockstates"]) for block in registry_rows)} similar blockstate matches')
    for row in rows[:30]:
        print(row["mapping_key"], row["count"], row["highest_example_xyz"], row["asset_match"], row["format"])


if __name__ == "__main__":
    main()
