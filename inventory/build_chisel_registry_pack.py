"""Bake the remaining Chisel variants selected by the installed registry."""
import csv
import json
from collections import Counter
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_generated_assets import save_texture, table, texture_image
from build_ore_pack import MODS, ROOT, write_json
from build_registry_pack import flatten_model, resource

OUT = ROOT / "inventory"
BASE = "assets/tekkit2_chisel_registry"
NS = "tekkit2_chisel_registry"
PACK = OUT / "tekkit2-chisel-registry-1.2.6.zip"


class CaseInsensitiveAssets:
    def __init__(self, archive):
        self.archive = archive
        self.paths = {path.lower(): path for path in archive.namelist()}

    def read(self, path):
        return self.archive.read(self.paths[path.lower()])


def variation(jar, path):
    asset = f"assets/chisel/blockstates/{path.lower()}.json"
    if asset in jar.NameToInfo:
        selector = "inventory"
    else:
        path, _, selector = path.rpartition("/")
        asset = f"assets/chisel/blockstates/{path.lower()}.json"
    data = json.loads(jar.read(asset))
    defaults = data.get("defaults", {})
    variants = data["variants"]
    if selector == "inventory" and "east=false,north=false,south=false,west=false" in variants:
        selector = "east=false,north=false,south=false,west=false"
    entry = variants[selector.lower()]
    if isinstance(entry, list):
        entry = entry[0]
    textures = defaults.get("textures", {}) | entry.get("textures", {})
    return defaults | entry, {key: value.lower() for key, value in textures.items()}


def composite(assets, pack, name, textures, bottom_key, top_key):
    bottom = texture_image(assets, textures[bottom_key])
    top = texture_image(assets, textures[top_key])
    if top.size != bottom.size:
        top = top.resize(bottom.size, Image.Resampling.NEAREST)
    return save_texture(pack, name, Image.alpha_composite(bottom, top), namespace=NS)


def main():
    with (OUT / "processed-mappings.csv").open(encoding="utf-8", newline="") as file:
        covered = {row["mapping_key"] for row in csv.DictReader(file) if row["pack"] != PACK.name}
    mappings, properties, pending = {}, {}, Counter()
    with (ZipFile(MODS / "Chisel-MC1.12.2-1.0.2.45.jar") as jar,
          ZipFile(ROOT / "map/data/minecraft-client-1.12.0.jar") as vanilla,
          ZipFile(PACK, "w", ZIP_DEFLATED) as pack):
        assets = {}
        for archive in (vanilla, jar):
            source_assets = CaseInsensitiveAssets(archive)
            assets.update(dict.fromkeys(source_assets.paths, source_assets))
        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Static Chisel variants"}})
        for row in table("chisel.tsv"):
            block, metadata, source = row["block"], row["metadata"], row["variation"]
            key = f"{block}:{metadata}"
            if key in covered:
                continue
            name = f"{block.split(':', 1)[1]}_{metadata}".replace(".", "_")
            try:
                variant, textures = variation(jar, source)
                model = variant["model"]
                model = model if ":" in model else f"minecraft:{model}"
                if model in {"chisel:cube_2_layer", "chisel:cube_2_layer_topshaded"}:
                    merged = composite(assets, pack, f"chisel_{name}", textures, "bot", "top")
                    geometry = {"parent": "minecraft:block/cube_all", "textures": {"all": merged}}
                    resources = {}
                elif model == "chisel:cube_2_layer_sides":
                    merged = composite(assets, pack, f"chisel_{name}", textures, "all", "side")
                    end = textures["all"] if ":" in textures["all"] else f"minecraft:{textures['all']}"
                    geometry = {"parent": "minecraft:block/cube_column", "textures": {"side": merged, "end": end}}
                    path = resource(end, "textures", "png")
                    resources = {path: assets[path].read(path)}
                else:
                    geometry, resources = flatten_model(model, textures, assets)
            except (IndexError, KeyError, ValueError):
                pending[source.rsplit("/", 1)[0]] += 1
                continue
            geometry["textures"] = {
                key: (value if ":" in value else f"minecraft:{value}").lower()
                for key, value in geometry["textures"].items()
            }
            for path, data in resources.items():
                path = path.lower()
                if not path.startswith("assets/minecraft/") and path not in pack.NameToInfo:
                    pack.writestr(path, data)
            target = f"{NS}:{name}"
            write_json(pack, f"{BASE}/models/block/{name}.json", geometry)
            rotation = {axis: variant[axis] for axis in ("x", "y", "uvlock") if axis in variant}
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": target, **rotation}},
            })
            mappings[key] = target + "[render=static]"
            if any(word in block for word in ("glass", "ice", "bars")):
                properties[target] = {"culling": False, "occluding": False, "flammable": False}
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)
    print(f"{len(mappings)} states across {len({key.rsplit(':', 1)[0] for key in mappings})} blocks")
    print(f"Unsupported state sources: {dict(pending)}")


if __name__ == "__main__":
    main()
