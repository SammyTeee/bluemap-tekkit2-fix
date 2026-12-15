"""Create a disposable one-chunk BlueMap world with each ore exposed."""
import io
import shutil
import struct
import zlib
from pathlib import Path
from zipfile import ZipFile
import json

import nbtlib
from nbtlib import Byte, ByteArray, Compound, Int, IntArray, List

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "server/world"
FIXTURE = ROOT / "map-candidate/fixture"


level = nbtlib.load(SOURCE / "level.dat")
registry = {str(item["K"]): int(item["V"])
            for item in level["FML"]["Registries"]["minecraft:blocks"]["ids"]}
mappings = {}
for filename in ("tekkit2-ores-1.2.6.zip", "tekkit2-terrain-1.2.6.zip"):
    with ZipFile(ROOT / "inventory" / filename) as pack:
        for key in pack.namelist():
            if key.endswith("/bluemap/blockIds.json"):
                mappings.update(json.loads(pack.read(key)))
blocks, added, meta = bytearray(4096), bytearray(2048), bytearray(2048)
for i, key in enumerate(mappings):
    name, metadata = key.rsplit(":", 1)
    block = registry[name]
    pos = (i // 14 * 3) * 256 + (2 + (i // 7 % 2) * 3) * 16 + 1 + (i % 7) * 2
    blocks[pos] = block & 255
    shift = (pos & 1) * 4
    added[pos >> 1] |= (block >> 8) << shift
    meta[pos >> 1] |= int(metadata) << shift


def byte_array(value):
    return ByteArray([byte if byte < 128 else byte - 256 for byte in value])


section = Compound({
    "Y": Byte(4), "Blocks": byte_array(blocks), "Add": byte_array(added),
    "Data": byte_array(meta), "SkyLight": byte_array(bytes([255]) * 2048),
    "BlockLight": byte_array(bytes(2048)),
})
chunk = nbtlib.File({
    "DataVersion": Int(1343),
    "Level": Compound({
        "xPos": Int(0), "zPos": Int(0), "TerrainPopulated": Byte(1),
        "LightPopulated": Byte(1), "HeightMap": IntArray([74] * 256),
        "Biomes": byte_array(bytes([1]) * 256), "Sections": List[Compound]([section]),
    }),
})
raw = io.BytesIO()
chunk.write(raw)
payload = bytes([2]) + zlib.compress(raw.getvalue())
record = struct.pack(">I", len(payload)) + payload
assert len(record) <= 4096
region = struct.pack(">I", (2 << 8) | 1) + bytes(8188) + record.ljust(4096, b"\0")
(FIXTURE / "region").mkdir(parents=True, exist_ok=True)
(FIXTURE / "region/r.0.0.mca").write_bytes(region)
shutil.copyfile(SOURCE / "level.dat", FIXTURE / "level.dat")
