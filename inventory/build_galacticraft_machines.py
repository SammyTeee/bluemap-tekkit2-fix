"""Package Galacticraft machines that have static JSON models."""
from zipfile import ZIP_DEFLATED, ZipFile

from build_buildcraft_pack import HORIZONTAL, read_json
from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_galacticraft_machines"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-galacticraft-machines-1.2.6.zip"
TYPED = {
    "machine": ((0, "coal_generator"), (12, "ingot_compressor")),
    "oxygen_compressor": ((0, "compressor"), (4, "decompressor")),
    "solar": ((0, "basic_solar"), (4, "advanced_solar")),
}


def main():
    mappings = {}
    with ZipFile(MODS / "Galacticraft-1.12.2-4.0.7-technic-ic2c.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static Galacticraft machines for BlueMap"},
        })

        def add(block, meta, variant):
            source = variant["model"]
            name = source.split(":")[1]
            model_file = f"{BASE}/models/block/{name}.json"
            if model_file not in pack.NameToInfo:
                model = read_json(jar, source, "models/block")
                for value in sorted(set(model.get("textures", {}).values())):
                    if value.startswith(("#", "minecraft:")):
                        continue
                    namespace, path = value.split(":", 1)
                    filename = f"assets/{namespace}/textures/{path}.png"
                    if filename not in pack.NameToInfo:
                        pack.writestr(filename, jar.read(filename))
                write_json(pack, model_file, model)
            state = f"{block}_{meta}"
            mappings[f"galacticraftcore:{block}:{meta}"] = f"{NS}:{state}[render=static]"
            rotations = {key: variant[key] for key in ("x", "y") if key in variant}
            write_json(pack, f"{BASE}/blockstates/{state}.json", {
                "variants": {"render=static": {"model": f"{NS}:{name}", **rotations}},
            })

        for block, types in TYPED.items():
            variants = read_json(jar, f"galacticraftcore:{block}", "blockstates")["variants"]
            for base, kind in types:
                for meta, direction in enumerate(HORIZONTAL, base):
                    add(block, meta, variants[f"facing={direction},type={kind}"])
        for block in ("refinery", "fuel_loader", "machine3"):
            variants = read_json(jar, f"galacticraftcore:{block}", "blockstates")["variants"]
            for meta, direction in enumerate(HORIZONTAL):
                if block == "refinery":
                    model = variants[f"facing={direction}"]
                else:
                    model = {**variants["inventory"][0], **variants["facing"][direction]}
                add(block, meta, model)
        for meta in (0, 1):
            add("oxygen_detector", meta, {"model": "galacticraftcore:detector_model"})
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{len(mappings)} Galacticraft machine states")


if __name__ == "__main__":
    main()
