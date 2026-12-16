"""Create a local index that opens each verified block in the BlueMap yard."""
import argparse
import csv
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("yard", help="URL prefix for the verified yard")
    parser.add_argument("exhibit", help="URL prefix for the live-world exhibit")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    by_namespace = defaultdict(lambda: defaultdict(list))
    with (ROOT / "inventory/machine-yard.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            block, metadata = row["mapping_key"].rsplit(":", 1)
            by_namespace[block.split(":", 1)[0]][block].append((metadata, row["x"], row["y"], row["z"]))
    sections = []
    for namespace, blocks in sorted(by_namespace.items()):
        entries = []
        for block, placements in sorted(blocks.items()):
            _, x, y, z = placements[len(placements) // 2]
            link = f"{args.yard.rstrip('/')}/#machines:{x}:{y}:{z}:27:-2.96:0.65:0:0:perspective"
            entries.append(f'<li><a href="{escape(link)}">{escape(block)}</a>'
                           f'<span>{len(placements)} states</span></li>')
        sections.append(f"<details><summary>{escape(namespace)} <small>{len(blocks)} blocks</small></summary>"
                        f"<ul>{''.join(entries)}</ul></details>")
    exhibit = escape(args.exhibit.rstrip("/"))
    yard = escape(args.yard.rstrip("/"))
    html = f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tekkit 2 test maps</title>
<style>
body {{ margin: 2rem auto; padding: 0 1rem; max-width: 60rem; color: #e9ecef; background: #171b21;
        font: 1rem/1.5 system-ui, sans-serif; }}
h1 {{ margin-bottom: .25rem; }}
a {{ color: #9cdbff; }}
nav {{ display: flex; flex-wrap: wrap; gap: .75rem 1.5rem; margin: 1.3rem 0; }}
input {{ width: 100%; box-sizing: border-box; padding: .65rem; margin: .35rem 0 1rem;
         font: inherit; color: inherit; background: #242c35; border: 1px solid #87919c; border-radius: .25rem; }}
details {{ border-top: 1px solid #47505c; padding: .55rem 0; }}
summary {{ cursor: pointer; }}
small, li span {{ color: #bcc5ce; padding-left: .75rem; }}
ul {{ padding: 0; list-style: none; }}
li {{ padding: .25rem .75rem; overflow-wrap: anywhere; }}
</style>
<main>
<h1>Tekkit 2 test maps</h1>
<nav aria-label="Test maps">
  <a href="{yard}/">Model yard</a>
  <a href="{exhibit}/#world:16:98:-50:32:-2.96:0.6:0:0:perspective">Powered quarry</a>
  <a href="{exhibit}/#world:35:97:-43:32:-2.96:0.6:0:0:perspective">Launch pads</a>
  <a href="/terrain-v4/">Spawn terrain</a>
</nav>
<p>Connect to <code>127.0.0.1:25566</code> in Tekkit 2 to see the three parked rockets beside the quarry.</p>
<label for="search">Find a block by registry ID</label>
<input id="search" type="search">
{"".join(sections)}
</main>
<script>
const search = document.querySelector("#search");
search.addEventListener("input", () => {{
  const query = search.value.trim().toLowerCase();
  for (const group of document.querySelectorAll("details")) {{
    let visible = 0;
    for (const row of group.querySelectorAll("li")) {{
      row.hidden = !row.querySelector("a").textContent.toLowerCase().includes(query);
      visible += Number(!row.hidden);
    }}
    group.hidden = visible === 0;
    group.open = query !== "" && visible > 0;
  }}
}});
</script>
</html>
"""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
