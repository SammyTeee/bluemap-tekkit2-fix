"""Build static models for missing fixtures found in the downloaded world."""
import json
from io import BytesIO
from math import degrees
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from build_ore_pack import MODS, ROOT, write_json
from logistics_solid_model import solid_elements

NS = "tekkit2_fixtures"
BASE = f"assets/{NS}"
FACES = ("down", "up", "north", "south", "west", "east")


def crafting_table_elements():
    # ModelCraftingTableIV's closed ModelRenderer boxes, with its atlas offsets.
    boxes = (
        ((-7, 0, -7), (9, 16, 14), (0, 0)),
        ((6, 0, -6), (1, 16, 13), (96, 0)),
        ((2, 0, -7), (4, 16, 1), (61, 0)),
        ((2, 0, 6), (4, 16, 1), (71, 0)),
        ((2, 0, -6), (4, 1, 12), (0, 46)),
        ((2, 15, -6), (4, 1, 12), (0, 33)),
        ((-2, -1, 3.5), (5, 1, 3), (61, 23)),
    )
    for (x, y, z), (width, height, depth), (u, v) in boxes:
        # The renderer flips X and Y and centers the model in the block.
        strip = v + depth
        uv = {
            "west": (u, strip, u + depth, strip + height),
            "north": (u + depth, strip, u + depth + width, strip + height),
            "east": (u + depth + width, strip, u + 2 * depth + width, strip + height),
            "south": (u + 2 * depth + width, strip, u + 2 * depth + 2 * width, strip + height),
            "up": (u + depth, v, u + depth + width, strip),
            "down": (u + depth + width, v, u + depth + 2 * width, strip),
        }
        yield {
            "from": [8 - x - width, 16 - y - height, 8 + z],
            "to": [8 - x, 16 - y, 8 + z + depth],
            "faces": {face: {"texture": "#atlas", "uv": [edge / 8 for edge in rect]}
                      for face, rect in uv.items()},
        }


def caltrop_elements():
    # ModelCaltrop uses four ModelRenderer boxes on the same atlas origin.
    # The tile renderer's 1.5 block Y translation cancels the -24 pixel pivot.
    for (x, z), (width, height, depth), angle in (
        ((0, 0), (3, 1, 1), 0),
        ((-0.5, 0.4), (1, 1, 3), -0.5462881),
        ((0.4, 0), (1, 1, 3), -2.5953045),
        ((0.2, -0.3), (1, 4, 1), -0.8196066),
    ):
        u1, u2 = depth, depth + width
        u3, u4 = u2 + depth, u2 + depth + width
        uv = {
            "west": (0, depth, u1, depth + height),
            "north": (u1, depth, u2, depth + height),
            "east": (u2, depth, u3, depth + height),
            "south": (u3, depth, u4, depth + height),
            "up": (u1, 0, u2, depth),
            "down": (u2, 0, u2 + width, depth),
        }
        x, z = x + 8, z + 8
        element = {
            "from": [x, 0, z],
            "to": [x + width, height, z + depth],
            "faces": {face: {"texture": "#atlas", "uv": [edge / 4 for edge in rect]}
                      for face, rect in uv.items()},
        }
        if angle:
            element["rotation"] = {"origin": [x, 0, z], "axis": "y", "angle": degrees(angle)}
        yield element


def main():
    mappings = {}
    properties = {}
    colors = {}
    with ZipFile(ROOT / "inventory/tekkit2-fixtures-1.2.6.zip", "w", ZIP_DEFLATED) as pack:
        def add(block, metas, name, model, rotation=None):
            state = f"{NS}:{name}"
            write_json(pack, f"{BASE}/models/block/{name}.json", model)
            write_json(pack, f"{BASE}/blockstates/{name}.json", {
                "variants": {"render=static": {"model": state, **(rotation or {})}},
            })
            properties[state] = {"culling": False, "occluding": False}
            for meta in metas:
                mappings[f"{block}:{meta}"] = state + "[render=static]"
            return state

        with ZipFile(MODS / "CraftingTableIV-1.12.2-1.5.123-technic.jar") as jar:
            source = "assets/craftingtableiv/blocktextures/ctiv.png"
            with Image.open(BytesIO(jar.read(source))) as image:
                if image.size != (128, 64):
                    raise ValueError("Unexpected CraftingTable IV atlas size")
                atlas = Image.new("RGBA", (128, 128))
                atlas.paste(image.convert("RGBA"))
            data = BytesIO()
            atlas.save(data, format="PNG")
            pack.writestr(f"{BASE}/textures/blocks/crafting_table_iv.png", data.getvalue())
            model = {
                "textures": {"atlas": f"{NS}:blocks/crafting_table_iv"},
                "elements": list(crafting_table_elements()),
            }
            for meta, rotation in enumerate((180, 180, 90, 270, 0, 180)):
                add("craftingtableiv:craftingtableiv", (meta,), f"crafting_table_iv_{meta}", model, {"y": rotation})

        with ZipFile(MODS / "Reforged-0.7.9-1.12+.jar") as jar:
            with Image.open(BytesIO(jar.read("assets/reforged/textures/entity/caltrop.png"))) as image:
                if image.size != (64, 32):
                    raise ValueError("Unexpected Reforged caltrop atlas size")
                atlas = Image.new("RGBA", (64, 64))
                atlas.paste(image.convert("RGBA"))
            data = BytesIO()
            atlas.save(data, format="PNG")
            pack.writestr(f"{BASE}/textures/blocks/caltrop.png", data.getvalue())
        add("reforged:caltrop", (0,), "caltrop", {
            "textures": {"atlas": f"{NS}:blocks/caltrop"},
            "elements": list(caltrop_elements()),
        })

        with ZipFile(MODS / "Translocators-1.12.2-2.5.2.81-universal.jar") as jar:
            texture = "assets/translocators/textures/blocks/crafting_grid.png"
            pack.writestr(texture, jar.read(texture))
        add("translocators:craftinggrid", (0,), "crafting_grid", {
            "textures": {"grid": "translocators:blocks/crafting_grid"},
            "elements": [{"from": [0, 0.016, 0], "to": [16, 0.016, 16], "faces": {
                "up": {"texture": "#grid", "rotation": 90},
            }}],
        })

        # Both registrations use CableFlux's BakedPipeModel. Connections come
        # from neighbors, so use its disconnected center for the base state.
        with ZipFile(MODS / "CableFlux-1.12.2-12.2.3-technic2.jar") as jar:
            for tier, voltage in enumerate(("lv", "mv", "hv"), start=1):
                texture = f"fe.{tier}"
                sprite = jar.read(f"assets/cableflux/textures/pipes/{texture}.png")
                pack.writestr(f"assets/cableflux/textures/blocks/{texture}.png", sprite)
                model = {
                    "textures": {"pipe": f"cableflux:blocks/{texture}"},
                    "elements": [{"from": [5, 5, 5], "to": [11, 11, 11], "faces": {
                        side: {"texture": "#pipe", "uv": [0, 0, 6, 6]} for side in FACES
                    }}],
                }
                add(f"cableflux:fec_{tier}", (0,), f"cableflux_{tier}", model)
                add(f"fluxcables:cable_{voltage}", (0,), f"fluxcables_{voltage}", model)

        with ZipFile(MODS / "logisticspipes-0.10.4.49.jar") as jar:
            elements = solid_elements(jar.read("logisticspipes/models/BlockModel_result.obj").decode())
            for block in (
                "crafting_table", "crafting_table_fuzzy", "frame", "power_junction",
                "power_provider_eu", "power_provider_mj", "power_provider_rf",
                "program_compiler", "security_station", "statistics_table",
            ):
                name = f"logistics_{block}"
                pack.writestr(f"{BASE}/textures/blocks/{name}.png",
                              jar.read(f"assets/logisticspipes/textures/solid_block/{block}.png"))
                add(f"logisticspipes:{block}", (0,), name, {
                    "textures": {"atlas": f"{NS}:blocks/{name}"},
                    "elements": elements,
                })

        with ZipFile(MODS / "fairylights-2.2.0-1.12.2.jar") as jar:
            base = "assets/fairylights"
            model = json.loads(jar.read(f"{base}/models/block/fastener.json"))
            texture = f"{base}/textures/blocks/fastener.png"
            pack.writestr(texture, jar.read(texture))
            variants = json.loads(jar.read(f"{base}/blockstates/fastener.json"))["variants"]
            for meta, facing in enumerate(FACES):
                rotation = {k: v for k, v in variants[f"facing={facing}"].items() if k != "model"}
                add("fairylights:fastener", (meta, meta + 8), f"fastener_{facing}", model, rotation)

        with ZipFile(MODS / "forestry_1.12.2-5.8.2.425.jar") as jar:
            base = "assets/forestry"
            variants = json.loads(jar.read(f"{base}/blockstates/candle.json"))["variants"]
            layers = []
            for layer in ("stump", "tip"):
                with Image.open(BytesIO(jar.read(f"{base}/textures/blocks/candle_{layer}_unlit.png"))) as image:
                    layers.append(image.convert("RGBA"))
            with BytesIO() as output:
                Image.alpha_composite(*layers).save(output, "PNG")
                pack.writestr(f"{BASE}/textures/blocks/candle_unlit.png", output.getvalue())
            for meta, facing in enumerate(("east", "west", "south", "north", "up"), 1):
                variant = variants[f"facing={facing},state=off"]
                leaf = variant["model"].split(":")[1]
                parent = json.loads(jar.read(f"{base}/models/block/{leaf}.json"))["parent"]
                model = json.loads(jar.read(f"{base}/models/{parent.split(':')[1]}.json"))
                model["elements"] = model["elements"][:3]
                model["textures"] = {"candle": f"{NS}:blocks/candle_unlit", "particle": "#candle"}
                for element in model["elements"]:
                    for face in element["faces"].values():
                        face["texture"] = "#candle"
                        face.pop("tintindex", None)
                rotation = {key: value for key, value in variant.items() if key != "model"}
                add("forestry:candle", (meta,), f"candle_{facing}", model, rotation)

        with ZipFile(MODS / "Quark-r1.6-185-technic.jar") as jar:
            texture = "assets/quark/textures/blocks/chests/birch.png"
            pack.writestr(texture, jar.read(texture))
        elements = []
        for low, high, top, bottom, row in (
            ([1, 0, 1], [15, 10, 15], 19, 19, 33),
            ([1, 10, 1], [15, 14, 15], 0, 0, 14),
        ):
            uv = {
                "up": [14, top, 28, top + 14],
                "down": [28, bottom, 42, bottom + 14],
                "north": [14, row, 28, row + high[1] - low[1]],
                "east": [28, row, 42, row + high[1] - low[1]],
                "south": [42, row, 56, row + high[1] - low[1]],
                "west": [0, row, 14, row + high[1] - low[1]],
            }
            elements.append({"from": low, "to": high, "faces": {
                face: {"texture": "#chest", "uv": [v / 4 for v in coords]}
                for face, coords in uv.items()}})
        elements.append({"from": [7, 8, 0], "to": [9, 12, 1], "faces": {
            face: {"texture": "#chest", "uv": [0.25, 0.25, 0.75, 1.25]} for face in FACES}})
        for meta, angle in ((2, 0), (3, 180), (4, 270), (5, 90)):
            add("quark:custom_chest", (meta,), f"birch_chest_{meta}",
                {"textures": {"chest": "quark:blocks/chests/birch"}, "elements": elements}, {"y": angle})

        state = add("aquaacrobatics:bubble_column", (0, 1), "bubble_water", {
            "textures": {"water": "minecraft:blocks/water_still"},
            "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": {
                side: {"texture": "#water", "tintindex": 0, "cullface": side} for side in FACES}}],
        })
        colors[state] = "@water"
        # The observed lamp stores its color and power in its tile entity.
        # Use its lit black texture as the static fallback for this metadata.
        with ZipFile(MODS / "ProjectRed-1.12.2-4.9.4.120-lighting.jar") as jar:
            texture = "assets/projectred/textures/blocks/lighting/lampon/15.png"
            pack.writestr(texture, jar.read(texture))
        add("projectred-illumination:lamp", (0,), "lamp", {
            "parent": "minecraft:block/cube_all",
            "textures": {"all": "projectred:blocks/lighting/lampon/15"},
        })
        # Railcraft's EnumColor RGB values in saved metadata order.
        railcraft_colors = (
            16383998, 16351261, 13061821, 3847130, 16701501, 8439583,
            15961002, 4673362, 10329495, 1481884, 8991416, 3949738,
            8606770, 6192150, 11546150, 1908001,
        )
        with ZipFile(MODS / "railcraft-12.1.0-beta-8.2.1-technic.jar") as jar:
            base = "assets/railcraft"
            model = json.loads(jar.read(f"{base}/models/block/post_column.json"))
            texture = f"{base}/textures/blocks/post_metal_painted.png"
            pack.writestr(texture, jar.read(texture))
            model["textures"]["texture"] = "railcraft:blocks/post_metal_painted"
        for meta, color in enumerate(railcraft_colors):
            state = add("railcraft:post_metal", (meta,), f"metal_post_{meta}", model)
            colors[state] = f"#{color:06x}"

        write_json(pack, "pack.mcmeta", {"pack": {"pack_format": 3, "description": "Static Tekkit 2 fixtures"}})
        write_json(pack, f"{BASE}/bluemap/blockIds.json", mappings)
        write_json(pack, f"{BASE}/bluemap/blockProperties.json", properties)
        write_json(pack, f"{BASE}/bluemap/blockColors.json", colors)


if __name__ == "__main__":
    main()
