"""List every packaged mapping and reject overlaps between packs."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
PACKS = {
    "tekkit2-ores-1.2.6.zip": "all variants verified in fixture",
    "tekkit2-terrain-1.2.6.zip": "all variants verified in fixture",
    "tekkit2-caves-1.2.6.zip": "observed variants verified in live map",
}

mappings = {}
for filename, verification in PACKS.items():
    with ZipFile(OUT / filename) as pack:
        for name in pack.namelist():
            if not name.endswith("/bluemap/blockIds.json"):
                continue
            for key, state in json.loads(pack.read(name)).items():
                if key in mappings:
                    raise SystemExit(f"Duplicate mapping {key} in {filename} and {mappings[key][1]}")
                mappings[key] = state, filename, verification

with (OUT / "processed-mappings.csv").open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(("mapping_key", "render_state", "pack", "verification"))
    writer.writerows((key, *mappings[key]) for key in sorted(mappings))
print(f"{len(mappings)} distinct mappings indexed")
