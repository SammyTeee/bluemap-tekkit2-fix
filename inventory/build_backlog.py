"""Write the remaining registry IDs as a per-namespace checklist."""
import csv
import json
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
with (OUT / "processed-mappings.csv").open(encoding="utf-8", newline="") as file:
    mapped = {row["mapping_key"].rsplit(":", 1)[0] for row in csv.DictReader(file)}

registry = json.loads((OUT / "tekkit2-assets.json").read_text(encoding="utf-8"))
groups = defaultdict(list)
for block in registry["blocks"]:
    key = block["registry_name"]
    if key not in mapped:
        groups[key.split(":", 1)[0]].append(key)

order = sorted(groups, key=lambda name: (-len(groups[name]), name))
touched = {key.split(":", 1)[0] for key in mapped}
lines = [
    "# Remaining Tekkit 2 block IDs", "",
    f"{sum(map(len, groups.values()))} registered block IDs across {len(groups)} namespaces have no explicit mapping in the pack.", "",
    "Some may render from their original assets. IDs with at least one mapping can still have untested variants.",
    "Namespaces are the IDs used by Forge. A single mod may register several of them.", "",
]
for title, covered in (("Namespaces without mappings", False), ("Namespaces with partial mappings", True)):
    lines += [f"## {title}", ""]
    for name in order:
        if (name in touched) == covered:
            lines.append(f"- **{name}** ({len(groups[name])})")
            lines.extend(f"  - `{key}`" for key in sorted(groups[name]))
    lines.append("")
(OUT / "remaining-blocks.md").write_text("\n".join(lines), encoding="utf-8")

with (OUT / "remaining-namespaces.csv").open("w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(("namespace", "block_ids_without_explicit_mapping"))
    writer.writerows((name, len(groups[name])) for name in order)

print(f"{len(set(order) - touched)} untouched namespaces and {len(set(order) & touched)} partial namespaces")
