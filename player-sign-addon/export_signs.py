"""Install sign viewer assets and export one 1.12.2 dimension from a saved world."""
import argparse
import gzip
import io
import json
import os
import struct
import zlib
from pathlib import Path
import shutil
import nbtlib

def plain(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(map(plain, value))
    if isinstance(value, dict):
        return str(value.get("text", value.get("translate", ""))) + plain(value.get("extra", []))
    return ""

def scan(region):
    for path in sorted(region.glob("r.*.*.mca")):
        with path.open("rb") as stream:
            header = stream.read(4096)
            for offset in struct.unpack(">1024I", header):
                if not offset:
                    continue
                stream.seek((offset >> 8) * 4096)
                size, codec = struct.unpack(">IB", stream.read(5))
                raw = stream.read(size - 1)
                decode = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[codec]
                level = nbtlib.File.parse(io.BytesIO(decode(raw)))["Level"]
                for te in level.get("TileEntities", []):
                    if str(te.get("id", "")).lower() not in ("minecraft:sign","sign"):
                        continue
                    x,y,z = (int(te[k]) for k in "xyz")
                    section = next(s for s in level["Sections"] if int(s["Y"]) == y // 16)
                    i = (y % 16)*256 + (z % 16)*16 + x % 16
                    block = int(section["Blocks"][i]) & 255
                    if "Add" in section:
                        block |= ((int(section["Add"][i//2]) >> (4*(i%2))) & 15) << 8
                    if block not in (63,68):
                        continue
                    meta = (int(section["Data"][i//2]) >> (4*(i%2))) & 15
                    lines = []
                    for n in range(1,5):
                        text = str(te.get(f"Text{n}", ""))
                        try:
                            text = plain(json.loads(text))
                        except ValueError:
                            pass
                        lines.append(text)
                    if any(lines):
                        yield dict(x=x,y=y,z=z,wall=block==68,meta=meta,lines=lines)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("dimension","webroot","map"):
        p.add_argument(name)
    a = p.parse_args()
    web = Path(a.webroot)
    region = Path(a.dimension) / "region"
    if not region.is_dir() or a.map not in json.loads((web/"data/settings.json").read_bytes())["maps"]:
        p.error("Check dimension directory and map ID")
    signs = list(scan(region))
    folder = web/"tekkitmap"
    folder.mkdir(exist_ok=True)
    target = folder / (a.map + ".json")
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(signs), encoding="utf8")
    os.replace(temporary,target)
    for name in ("signs.js","three.min.js"):
        shutil.copyfile(Path(__file__).with_name(name), folder/name)
    index = web/"index.html"
    html = index.read_bytes()
    if b'tekkitmap/signs.js' not in html:
        if b"</body>" not in html:
            p.error("Missing closing body tag in viewer")
        shutil.copyfile(index, folder/"index-before-signs.html")
        staged = folder/"index-new.tmp"
        staged.write_bytes(html.replace(b"</body>",b'<script defer src="tekkitmap/three.min.js"></script><script defer src="tekkitmap/signs.js"></script></body>'))
        os.replace(staged, index)
    print(f"Exported {len(signs)} signs for {a.map}")


