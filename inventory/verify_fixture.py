"""Verify that every configured fixture block renders with its expected texture."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
terrain = "--ores-only" not in sys.argv
render = "web-fixture-terrain" if terrain else "web-fixture-variant"
data = ROOT / "map-candidate" / render / "data"
packs = ["tekkit2-ores-1.2.6.zip"]
if terrain:
    packs.append("tekkit2-terrain-1.2.6.zip")

expected = Counter()
for filename in packs:
    with ZipFile(ROOT / "inventory" / filename) as pack:
        for config in (key for key in pack.namelist() if key.endswith("/bluemap/blockIds.json")):
            for value in json.loads(pack.read(config)).values():
                state, variant = value[:-1].split("[")
                namespace, name = state.split(":")
                model = json.loads(pack.read(f"assets/{namespace}/blockstates/{name}.json"))["variants"][variant]["model"]
                namespace, name = model.split(":")
                texture = json.loads(pack.read(f"assets/{namespace}/models/block/{name}.json"))["textures"]["all"]
                namespace, name = texture.split(":")
                expected[f"assets/{namespace}/textures/{name}.png"] += 36

textures = json.loads((data / "textures.json").read_text())["textures"]
materials = Counter()
for tile in (data / "world/hires").rglob("*.json.gz"):
    with gzip.open(tile, "rt") as handle:
        for group in json.load(handle)["data"]["groups"]:
            if group["count"]:
                materials[textures[group["materialIndex"]]["id"]] += group["count"]

if materials != expected:
    raise SystemExit(f"Missing geometry: {dict(expected - materials)}; unexpected: {dict(materials - expected)}")
print(f"Verified {sum(materials.values()) // 36} fixture blocks, {len(materials)} textures, and no missing material.")
