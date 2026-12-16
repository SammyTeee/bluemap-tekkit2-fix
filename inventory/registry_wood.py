"""Resolve Forestry and Extra Trees wood variants that share client models."""

WOOD_MODEL = "forestry:arboriculture"
SHARED_STATES = {
    "logs": "log",
    "planks": "planks",
    "slabs": "slab",
    "stairs": "stairs",
    "doors": "door",
    "fence": "fence_gate",
}


def log_textures(namespace, species):
    if namespace == "extratrees":
        return (f"extratrees:blocks/logs/{species}_bark",
                f"extratrees:blocks/logs/{species}_trunk")
    if namespace == "forestry":
        return (f"forestry:blocks/wood/bark.{species}",
                f"forestry:blocks/wood/heart.{species}")
    name = "big_oak" if species in {"dark_oak", "darkoak"} else species
    return f"minecraft:blocks/log_{name}", f"minecraft:blocks/log_{name}_top"


def wood_variant(block, state):
    namespace, name = block.split(":", 1)
    family, *suffix = name.split(".")
    if namespace not in {"forestry", "extratrees"} or family not in {*SHARED_STATES, "fences"} or not suffix:
        return None
    material = "minecraft" if "vanilla" in suffix else namespace
    species = state.get("variant", suffix[-1])
    selector = {key: value for key, value in state.items() if key not in {"variant", "powered"}}
    if family == "logs":
        bark, heart = log_textures(material, species)
        textures = {"side": bark, "end": heart, "all": bark}
    elif family == "doors":
        textures = {key: f"{namespace}:blocks/doors/{species}_{half}"
                    for key, half in (("bottom", "lower"), ("top", "upper"))}
    else:
        if material == "extratrees":
            plank = f"extratrees:blocks/planks/{species}"
        elif material == "forestry":
            plank = f"forestry:blocks/wood/planks.{species}"
        else:
            name = "big_oak" if species in {"darkoak", "dark_oak"} else species
            plank = f"minecraft:blocks/planks_{name}"
        textures = dict.fromkeys(("all", "texture", "particle", "side", "top", "bottom"), plank)
    if family == "fences":
        return f"{WOOD_MODEL}/fence_post", None, textures
    template = "double_slab" if family == "slabs" and "double" in suffix else SHARED_STATES[family]
    if family == "doors" and selector["half"] == "upper":
        # The top half stores hinge and power. Its direction lives in the lower block.
        selector.update(facing="east", open="false")
    return f"{WOOD_MODEL}/{template}", selector, textures
