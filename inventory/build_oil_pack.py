"""Create a static projection of BuildCraft's cold crude oil."""
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_ore_pack import MODS, ROOT, write_json

NS = "tekkit2_oil"
BASE = f"assets/{NS}"
PACK = ROOT / "inventory/tekkit2-oil-1.2.6.zip"
FACES = ("down", "up", "north", "south", "west", "east")
QUANTA = 6


def main():
    mappings, properties = {}, {}
    with ZipFile(MODS / "buildcraft-all-7.99.24.8.jar") as jar, ZipFile(PACK, "w", ZIP_DEFLATED) as pack:
        write_json(pack, "pack.mcmeta", {
            "pack": {"pack_format": 3, "description": "Static BuildCraft crude oil for BlueMap"}
        })
        for name in ("still", "flow"):
            asset = f"assets/buildcraftenergy/textures/blocks/fluids/oil_{name}.png"
            with Image.open(BytesIO(jar.read(asset))) as source:
                frame = source.crop((0, 0, source.width, source.width)).convert("RGBA").convert("RGB")
                output = BytesIO()
                frame.save(output, format="PNG")
                pack.writestr(f"{BASE}/textures/blocks/oil_{name}.png", output.getvalue())
        for level in range(QUANTA):
            name = f"cold_oil_{level}"
            state = f"{NS}:{name}"
            height = round(16 * (QUANTA - level) / (QUANTA + 1), 4)
            faces = {face: {"texture": "#still" if face == "up" else "#flow"}
                     for face in FACES}
            faces["down"]["cullface"] = "down"
            write_json(pack, f"{BASE}/models/block/{name}.json", {
                "textures": {"still": f"{NS}:blocks/oil_still", "flow": f"{NS}:blocks/oil_flow",
                             "particle": "#still"},
                "elements": [{"from": [0, 0, 0], "to": [16, height, 16], "faces": faces}],
            })
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": state}},
            })
            mappings[f"buildcraftenergy:fluid_block_oil_heat_0:{level}"] = state + "[render=static]"
            properties[state] = {"culling": False, "occluding": False, "flammable": False}
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)


if __name__ == "__main__":
    main()
