"""Create a disposable flat machine yard using real Forge registry IDs."""
import argparse
import csv
import io
import json
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import nbtlib
from nbtlib import Byte, ByteArray, Compound, Int, IntArray, List, Long

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "inventory"
SOURCE = ROOT / "server/world/level.dat"
YARD = ROOT / "map-machines/fixture"


def encoded_bytes(data):
    return ByteArray([value if value < 128 else value - 256 for value in data])


def create_chunk(cx, cz, blocks):
    ids, high, metadata = bytearray(4096), bytearray(2048), bytearray(2048)
    ids[:256] = bytes([1]) * 256
    heights = [65] * 256
    for x, z, numeric_id, meta in blocks:
        column = z % 16 * 16 + x % 16
        position = 256 + column
        shift = (position % 2) * 4
        ids[position] = numeric_id & 255
        high[position // 2] |= (numeric_id >> 8) << shift
        metadata[position // 2] |= meta << shift
        heights[column] = 66
    section = Compound({
        "Y": Byte(4), "Blocks": encoded_bytes(ids), "Add": encoded_bytes(high),
        "Data": encoded_bytes(metadata), "SkyLight": encoded_bytes(bytes([255]) * 2048),
        "BlockLight": encoded_bytes(bytes(2048)),
    })
    chunk = nbtlib.File({"DataVersion": Int(1343), "Level": Compound({
        "xPos": Int(cx), "zPos": Int(cz), "TerrainPopulated": Byte(1),
        "LightPopulated": Byte(1), "HeightMap": IntArray(heights),
        "Biomes": encoded_bytes(bytes([1]) * 256), "Sections": List[Compound]([section]),
        "InhabitedTime": Long(0), "LastUpdate": Long(0),
        "Entities": List[Compound](), "TileEntities": List[Compound](),
    })})
    raw = io.BytesIO()
    chunk.write(raw)
    payload = bytes([2]) + zlib.compress(raw.getvalue())
    return struct.pack(">I", len(payload)) + payload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--yard", type=Path, default=YARD)
    parser.add_argument("packs", nargs="*", default=["tekkit2-buildcraft-machines-1.2.6.zip"])
    args = parser.parse_args()
    level = nbtlib.load(SOURCE)
    registry = {str(item["K"]): int(item["V"])
                for item in level["FML"]["Registries"]["minecraft:blocks"]["ids"]}
    rows = defaultdict(set)
    for filename in args.packs:
        with ZipFile(OUT / filename) as pack:
            for path in pack.namelist():
                if path.endswith("/bluemap/blockIds.json"):
                    for key in json.loads(pack.read(path)):
                        block, meta = key.rsplit(":", 1)
                        rows[block].add(int(meta))
    chunks = defaultdict(list)
    placements = []
    for row, (block, metadata) in enumerate(rows.items()):
        for column, meta in enumerate(sorted(metadata)):
            x, z = 2 + column * 3, 2 + row * 3
            chunks[x // 16, z // 16].append((x, z, registry[block], meta))
            placements.append((f"{block}:{meta}", x, 65, z))
    regions = defaultdict(list)
    for (cx, cz), blocks in sorted(chunks.items()):
        regions[cx // 32, cz // 32].append((cx, cz, blocks))
    (args.yard / "region").mkdir(parents=True, exist_ok=True)
    for (rx, rz), region_chunks in regions.items():
        header = bytearray(8192)
        records = bytearray()
        for cx, cz, blocks in region_chunks:
            record = create_chunk(cx, cz, blocks)
            sectors = (len(record) + 4095) // 4096
            offset = 2 + len(records) // 4096
            slot = cx % 32 + cz % 32 * 32
            struct.pack_into(">I", header, 4 * slot, (offset << 8) | sectors)
            records.extend(record.ljust(sectors * 4096, b"\0"))
        (args.yard / "region" / f"r.{rx}.{rz}.mca").write_bytes(header + records)
    level["Data"]["SpawnX"] = Int(8)
    level["Data"]["SpawnY"] = Int(67)
    level["Data"]["SpawnZ"] = Int((len(rows) * 3) // 2)
    level.save(args.yard / "level.dat")
    with (OUT / "machine-yard.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("mapping_key", "x", "y", "z"))
        writer.writerows(placements)
    print(f"{len(placements)} test placements across {len(rows)} rows")


if __name__ == "__main__":
    main()
