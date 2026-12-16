"""Build static models for registry states with directly usable JSON assets."""
import csv
import json
import re
from collections import defaultdict
from contextlib import ExitStack
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_ore_pack import MODS, ROOT, write_json
from registry_wood import wood_variant

OUT = ROOT / "inventory"
PACK = OUT / "tekkit2-registry-statics-1.2.6.zip"
BASE = "assets/tekkit2_registry_statics"
FORESTRY_ALVEARIES = {"fan", "heater", "hygro", "plain", "sieve", "stabiliser", "swarmer"}
FORESTRY_HORIZONTAL = {
    "apiary", "bee_house", "database", "fabricator", "habitat_former",
    "mailbox", "raintank", "stamp_collector", "trade_station", "worktable",
}


def resource(value, group, extension="json"):
    namespace, _, path = value.rpartition(":")
    if group == "models/block" and path.startswith("block/"):
        path = path[6:]
    return f"assets/{namespace or 'minecraft'}/{group}/{path}.{extension}"


def texture_asset(path, assets):
    if path in assets:
        return assets[path].read(path)
    match = re.fullmatch(r"assets/railcraft/textures/blocks/([a-z0-9_]+)_(\d+)\.png", path)
    if not match:
        raise KeyError(path)
    name, slot = match.groups()
    if name.startswith("brick_"):
        columns, rows = 6, 1
    elif name.startswith(("boiler_firebox_", "worldspike_")):
        columns, rows = 3, 1
    elif name.startswith(("boiler_tank_pressure_", "charge_feeder_", "detector_")):
        columns, rows = 2, 1
    elif name == "steam_turbine":
        columns, rows = 3, 3
    else:
        raise KeyError(path)
    index = int(slot)
    if index >= columns * rows:
        raise ValueError(f"Railcraft sprite index outside sheet: {path}")
    sheet_path = f"assets/railcraft/textures/blocks/{name}.png"
    with Image.open(BytesIO(assets[sheet_path].read(sheet_path))) as sheet:
        cell, remainder = divmod(sheet.height, rows)
        if not cell or remainder or sheet.width != columns * cell:
            raise ValueError(f"Unexpected Railcraft sheet dimensions: {sheet_path}")
        x, y = index % columns * cell, index // columns * cell
        tile = BytesIO()
        sheet.crop((x, y, x + cell, y + cell)).save(tile, "PNG")
        return tile.getvalue()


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
    if not elements or not any(sum(start != end for start, end in zip(element["from"], element["to"])) >= 2
                               for element in elements):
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
                included[texture] = texture_asset(texture, assets)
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
        if required.items() <= state.items():
            matches.append((len(required), value))
    exact = [value for count, value in matches if count == len(state)]
    if len(exact) == 1:
        return merge_variant(data.get("defaults", {}), exact[0])
    options = {name: choices for name, choices in variants.items()
               if name not in {"normal", "inventory"} and "=" not in name}
    if options and data.get("forge_marker") != 1:
        raise ValueError("Unsupported variant selector")
    if matches:
        score = max(count for count, _ in matches)
        candidates = [value for count, value in matches if count == score]
        if len(candidates) != 1:
            raise ValueError("Ambiguous variant selector")
        overrides = candidates
    elif options:
        overrides = [options[key][state[key]] for key in sorted(options)]
    elif set(variants) <= {"normal", "inventory"} and "normal" in variants:
        overrides = [variants["normal"]]
    else:
        raise ValueError("No matching simple variant")
    return merge_variant(data.get("defaults", {}), *overrides)


def merge_variant(defaults, *overrides):
    merged = defaults.copy()
    fields = {}
    for value in overrides:
        variant = value[0] if isinstance(value, list) and value else value
        if not isinstance(variant, dict):
            raise ValueError("No matching simple variant")
        for field in ("x", "y", "model"):
            if field in variant and field in fields and fields[field] != variant[field]:
                raise ValueError("Conflicting blockstate overrides")
        fields.update(variant)
        textures = merged.get("textures", {}) | variant.get("textures", {})
        merged.update(variant)
        merged["textures"] = textures
    if merged.keys() - {"model", "textures", "x", "y", "uvlock", "weight", "transform"}:
        raise ValueError("Unsupported Forge variant")
    if merged.get("transform", "forge:default-block") != "forge:default-block":
        raise ValueError("Unsupported model transform")
    return merged


def matches_condition(condition, state):
    for prop, value in condition.items():
        if prop == "OR":
            if not any(matches_condition(option, state) for option in value):
                return False
        elif prop == "AND":
            if not all(matches_condition(option, state) for option in value):
                return False
        elif state.get(prop) not in str(value).lower().split("|"):
            return False
    return True


def block_variants(source, block, state, assets):
    if block in {f"hammercore:{material}_bordered_cobblestone"
                 for material in ("diamond", "emerald", "gold", "iron", "quartz")}:
        return [{"model": "minecraft:cube_all",
                 "textures": {"all": block.replace(":", ":blocks/", 1)}}]
    if block in {"classicfabs:lavafab", "classicfabs:oilfab"}:
        model_path = resource(block, "models/block")
        model = json.loads(assets[model_path].read(model_path))
        return [{"model": block,
                 "textures": {key: value.lower() for key, value in model["textures"].items()}}]
    if block == "quark:crystal_pane":
        source = resource(f"quark:{state['variant']}_pane", "blockstates")
    if block.startswith("forestry:"):
        name = block.split(":", 1)[1]
        if name in {f"alveary.{part}" for part in FORESTRY_ALVEARIES}:
            source = resource("forestry:apiculture/" + name.replace(".", "_"), "blockstates")
        elif name in {f"ash_block_{index}" for index in range(4)}:
            source = resource("forestry:ash_block", "blockstates")
        elif name in {"pods.cocoa", "pods.dates", "pods.papaya"}:
            source = resource("forestry:" + name.replace(".", "/"), "blockstates")
    data = json.loads(assets[source].read(source))
    if block == "railcraft:track_flex_abandoned":
        variants = data["variants"]
        shape = state["shape"]
        options = variants["shape"][shape]
        texture = variants.get(f"grass={state['grass']},shape={shape}", {})
        return [merge_variant(data["defaults"], options, texture)]
    if block == "railcraft:wire" and state.get("addon") == "frame":
        inner = select_variant(data, state | {"addon": "none"})
        frame = data["variants"]["addon"]["frame"]["submodel"]["frame"]
        return [inner, frame]
    if "multipart" not in data:
        try:
            return [select_variant(data, state)]
        except ValueError:
            if block.startswith("forestry:") and block.split(":", 1)[1] in FORESTRY_HORIZONTAL:
                if state.get("facing") in {"up", "down"}:
                    return [select_variant(data, state | {"facing": "north"})]
            raise
    if block.endswith("_wall") and not any(state.get(side) == "true"
                                             for side in ("north", "east", "south", "west")):
        state["up"] = "true"
    variants = [merge_variant({}, part["apply"]) for part in data["multipart"]
                if matches_condition(part.get("when", {}), state)]
    if not variants:
        raise ValueError("No visible multipart geometry")
    return variants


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
                        variants = block_variants(source, block, state, assets)
                    else:
                        template, selector, textures = wood
                        if selector is None:
                            variant = {"model": template, "textures": textures}
                        else:
                            path = resource(template, "blockstates")
                            data = json.loads(assets[path].read(path))
                            variant = select_variant(data, selector) | {"textures": textures}
                        variants = [variant]
                    parts = []
                    for variant in variants:
                        model, included = flatten_model(variant["model"], variant.get("textures", {}), assets)
                        dependencies.update(included)
                        rotation = {key: variant[key] for key in ("x", "y", "uvlock") if key in variant}
                        parts.append((model, rotation))
                    converted.append((row["metadata"], parts))
                if any(raw != released_assets[path].read(path) for path, raw in dependencies.items()
                       if path in released_assets):
                    continue
            except (KeyError, ValueError):
                continue
            for path, raw in dependencies.items():
                if not path.startswith("assets/minecraft/") and path not in pack.NameToInfo:
                    pack.writestr(path, raw)
            for metadata, parts in converted:
                name = f"{block.replace(':', '_')}_{metadata}"
                target = f"tekkit2_registry_statics:{name}"
                models = []
                for index, (model, rotation) in enumerate(parts):
                    part = f"{name}_part{index}" if len(parts) > 1 else name
                    write_json(pack, f"{BASE}/models/block/{part}.json", model)
                    models.append({"model": f"tekkit2_registry_statics:{part}", **rotation})
                blockstate = ({"variants": {"render=static": models[0]}} if len(parts) == 1 else
                              {"multipart": [{"apply": model} for model in models]})
                write_json(pack, f"{BASE}/blockstates/{name}.json", blockstate)
                mappings[f"{block}:{metadata}"] = target + "[render=static]"
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} states across {len({key.rsplit(':', 1)[0] for key in mappings})} blocks")


if __name__ == "__main__":
    main()
