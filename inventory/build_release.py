"""Merge the tested resource packs into one BlueMap drop-in ZIP."""
import csv
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "inventory"
DEST = ROOT / "dist" / "tekkit2-bluemap-1.2.6-v0.1.27.zip"


def main():
    with (SOURCE / "processed-mappings.csv").open(newline="", encoding="utf-8") as index:
        rows = list(csv.DictReader(index))
    entries = {}
    mappings = {}
    for name in sorted({row["pack"] for row in rows}):
        with ZipFile(SOURCE / name) as pack:
            for path in pack.namelist():
                if path == "pack.mcmeta":
                    continue
                data = pack.read(path)
                if path in entries and entries[path] != data:
                    raise ValueError(f"Conflicting resource: {path}")
                entries[path] = data
                if path.endswith("/bluemap/blockIds.json"):
                    for key, state in json.loads(data).items():
                        if key in mappings:
                            raise ValueError(f"Duplicate mapping: {key}")
                        mappings[key] = state
    expected = {row["mapping_key"]: row["render_state"] for row in rows}
    if mappings != expected:
        raise ValueError("Pack mappings differ from the verified index")
    DEST.parent.mkdir(exist_ok=True)
    with ZipFile(DEST, "w", ZIP_DEFLATED) as output:
        output.writestr("pack.mcmeta", json.dumps({
            "pack": {"pack_format": 3, "description": "Tekkit 2 1.2.6 static models for BlueMap 1.5.5"}
        }))
        for path, data in sorted(entries.items()):
            output.writestr(path, data)
    with ZipFile(DEST) as output:
        if output.testzip() is not None:
            raise ValueError("Pack failed ZIP integrity check")
    print(f"{DEST.name}: {len(mappings)} mappings")


if __name__ == "__main__":
    main()
