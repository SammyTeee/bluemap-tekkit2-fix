"""Flatten Quark's Forge blockstates for underground formations."""
import json
from zipfile import ZIP_DEFLATED, ZipFile

from build_ore_pack import MODS, ROOT, write_json

NAMESPACE = "tekkit2_caves"
BASE = f"assets/{NAMESPACE}"
PACK = ROOT / "inventory/tekkit2-caves-1.2.6.zip"


def main():
    mappings = {}
    textures = set()
    with ZipFile(MODS / "Quark-r1.6-185-technic.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Quark cave formations for BlueMap"},
        })
        states = sorted(name for name in jar.namelist()
                        if name.startswith("assets/quark/blockstates/") and name.endswith("_speleothem.json"))
        for filename in states:
            data = json.loads(jar.read(filename))
            name = filename.rsplit("/", 1)[1][:-5]
            texture = data["defaults"]["textures"]["block"]
            namespace, texture_path = texture.split(":")
            if namespace == "quark" and texture not in textures:
                asset = f"assets/quark/textures/{texture_path}.png"
                pack.writestr(asset, jar.read(asset))
                textures.add(texture)
            for meta, size in enumerate(("small", "medium", "big")):
                model_name = data["variants"][f"size={size}"][0]["model"].split(":")[1]
                model = json.loads(jar.read(f"assets/quark/models/block/{model_name}.json"))
                model["textures"]["block"] = texture
                state_name = f"{name}_{size}"
                resource = f"{NAMESPACE}:{state_name}"
                mappings[f"quark:{name}:{meta}"] = resource + "[render=static]"
                write_json(pack, f"{BASE}/models/block/{state_name}.json", model)
                write_json(pack, f"{BASE}/blockstates/{state_name}.json", {
                    "variants": {"render=static": {"model": resource}},
                })
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
    print(f"{PACK.name}: {len(mappings)} Quark cave mappings")


if __name__ == "__main__":
    main()
