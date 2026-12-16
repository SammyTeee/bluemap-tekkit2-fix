"""List every packaged mapping and reject overlaps between packs."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
PACKS = {
    "tekkit2-fixtures-1.2.6.zip": "static mounts, birch chest approximation and bubble water",
    "tekkit2-chisel-registry-1.2.6.zip": "static Chisel variants selected from the Forge registry",
    "tekkit2-generated-assets-1.2.6.zip": "static Debark logs and fluids from Forge registry data",
    "tekkit2-registry-statics-1.2.6.zip": "static models selected from Forge metadata and installed JSON assets",
    "tekkit2-launch-equipment-1.2.6.zip": "static launch equipment and quarry fixer verified in yard",
    "tekkit2-chisel-1.2.6.zip": "static stone and pillar variants verified in yard",
    "tekkit2-ic2-machines-1.2.6.zip": "all 69 inactive north-facing states verified in yard",
    "tekkit2-galacticraft-machines-1.2.6.zip": "static Galacticraft machine variants verified in yard",
    "tekkit2-industry-1.2.6.zip": "static Railcraft and Industrial Foregoing variants verified in yard",
    "tekkit2-slants-1.2.6.zip": "24 diagonal slants and 16 stepped outer corners verified in yard; frame textures only",
    "tekkit2-buildcraft-machines-1.2.6.zip": "verified in machine yard",
    "tekkit2-storage-1.2.6.zip": "verified in machine yard; static orientation and contents where applicable",
    "tekkit2-ores-1.2.6.zip": "all variants verified in fixture",
    "tekkit2-terrain-1.2.6.zip": "all variants verified in fixture",
    "tekkit2-caves-1.2.6.zip": "observed variants verified in live map",
    "tekkit2-oil-1.2.6.zip": "all six observed levels verified in live map; static surfaces",
    "tekkit2-extra-trees-1.2.6.zip": "observed variants verified in live map; fruit overlay omitted",
    "tekkit2-wood-1.2.6.zip": "observed variants verified in live map; static shrub and root geometry",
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
