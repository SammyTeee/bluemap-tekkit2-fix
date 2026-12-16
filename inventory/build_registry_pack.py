"""Build static models for registry states with directly usable JSON assets."""
import csv
import json
from collections import defaultdict
from contextlib import ExitStack
from zipfile import ZIP_DEFLATED, ZipFile

from build_ore_pack import MODS, ROOT, write_json
from registry_wood import wood_variant

OUT = ROOT / "inventory"
PACK = OUT / "tekkit2-registry-statics-1.2.6.zip"
BASE = "assets/tekkit2_registry_statics"


def resource(value, group, extension="json"):
    namespace, _, path = value.rpartition(":")
    if group == "models/block" and path.startswith("block/"):
        path = path[6:]
    return f"assets/{namespace or 'minecraft'}/{group}/{path}.{extension}"


def flatten_model(source, overrides, assets):
    path = resource(source, "models/block")
    seen = set()
    textures = dict(overrides)
    elements = None
    while path in assets:
        if path in seen:
            raise ValueError("Circular model inheritance")
        seen.add(path)
        model = json.loads(assets[path].read(path))
        textures = model.get("textures", {}) | textures
        if elements is None:
            elements = model.get("elements")
        if "parent" not in model:
            break
        path = resource(model["parent"], "models/block")
    if not elements:
        raise ValueError("Model has no elements")
    included = {}
    face_textures = {}
    for element in elements:
        for face in element["faces"].values():
            value = face["texture"]
            aliases = set()
            while value.startswith("#"):
                if value in aliases:
                    raise ValueError("Circular texture reference")
                aliases.add(value)
                value = textures[value[1:]]
            texture = resource(value, "textures", "png")
            if texture not in included:
                included[texture] = assets[texture].read(texture)
            key = face_textures.setdefault(value, f"face_{len(face_textures)}")
            face["texture"] = f"#{key}"
    return {"elements": elements, "textures": {key: value for value, key in face_textures.items()}}, included


def select_variant(data, state):
    variants = data.get("variants", {})
    matches = []
    for selector, value in variants.items():
        if "=" not in selector:
            continue
        required = dict(part.split("=", 1) for part in selector.split(","))
        if required == state:
            matches.append(value)
    variant = matches[0] if len(matches) == 1 else None
    if set(variants) == {"normal"}:
        variant = variants["normal"]
    if isinstance(variant, list) and variant:
        variant = variant[0]
    if not isinstance(variant, dict):
        raise ValueError("No matching simple variant")
    defaults = data.get("defaults", {})
    merged = defaults | variant
    if merged.keys() - {"model", "textures", "x", "y", "uvlock", "weight", "transform"}:
        raise ValueError("Unsupported Forge variant")
    if merged.get("transform", "forge:default-block") != "forge:default-block":
        raise ValueError("Unsupported model transform")
    return merged


def main():
    registry = json.loads((OUT / "tekkit2-assets.json").read_text(encoding="utf-8"))
    installed = {row["registry_name"] for row in registry["blocks"]}
    with (OUT / "processed-mappings.csv").open(encoding="utf-8", newline="") as file:
        existing = [row for row in csv.DictReader(file) if row["pack"] != PACK.name]
    existing_keys = {row["mapping_key"] for row in existing}
    covered = {key.rsplit(":", 1)[0] for key in existing_keys}
    states = defaultdict(list)
    with (ROOT / "registry-scan/blockstates.tsv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            if row["block"] in installed and row["metadata"] == row["roundtrip"]:
                states[row["block"]].append(row)
    mappings = {}
    with ExitStack() as stack:
        assets = {}
        paths = [ROOT / "map/data/minecraft-client-1.12.0.jar", *sorted(MODS.rglob("*.jar"))]
        for path in paths:
            archive = stack.enter_context(ZipFile(path))
            assets.update((name, archive) for name in archive.namelist() if name.startswith("assets/"))
        pack = stack.enter_context(ZipFile(PACK, "w", ZIP_DEFLATED))
        released_assets = {}
        for filename in sorted({row["pack"] for row in existing}):
            archive = stack.enter_context(ZipFile(OUT / filename))
            released_assets.update((name, archive) for name in archive.namelist())
        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Static registry models"}})
        for block, rows in sorted(states.items()):
            source = resource(block, "blockstates")
            try:
                converted = []
                dependencies = {}
                for row in rows:
                    if f"{block}:{row['metadata']}" in existing_keys:
                        continue
                    pairs = row["state"][1:-1].split(", ") if row["state"] != "{}" else []
                    state = dict(pair.split("=", 1) for pair in pairs)
                    wood = wood_variant(block, state)
                    if wood is None:
                        if block in covered:
                            break
                        data = json.loads(assets[source].read(source))
                        variant = select_variant(data, state)
                        textures = data.get("defaults", {}).get("textures", {}) | variant.get("textures", {})
                    else:
                        template, selector, textures = wood
                        if selector is None:
                            variant = {"model": template}
                        else:
                            path = resource(template, "blockstates")
                            data = json.loads(assets[path].read(path))
                            variant = select_variant(data, selector)
                    model = variant["model"]
                    model = model if ":" in model else f"minecraft:{model}"
                    model, included = flatten_model(model, textures, assets)
                    dependencies.update(included)
                    converted.append((row["metadata"], model, variant))
                if any(raw != released_assets[path].read(path) for path, raw in dependencies.items()
                       if path in released_assets):
                    continue
            except (KeyError, ValueError):
                continue
            for path, raw in dependencies.items():
                if not path.startswith("assets/minecraft/") and path not in pack.NameToInfo:
                    pack.writestr(path, raw)
            for metadata, model, variant in converted:
                name = f"{block.replace(':', '_')}_{metadata}"
                target = f"tekkit2_registry_statics:{name}"
                write_json(pack, f"{BASE}/models/block/{name}.json", model)
                rotation = {field: variant[field] for field in ("x", "y", "uvlock") if field in variant}
                write_json(pack, f"{BASE}/blockstates/{name}.json", {
                    "variants": {"render=static": {"model": target, **rotation}},
                })
                mappings[f"{block}:{metadata}"] = target + "[render=static]"
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} states across {len({key.rsplit(':', 1)[0] for key in mappings})} blocks")


if __name__ == "__main__":
    main()
