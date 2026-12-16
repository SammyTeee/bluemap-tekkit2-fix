# Tekkit 2 models for BlueMap

This resource pack targets Tekkit 2 1.2.6 (Minecraft 1.12.2) and BlueMap 1.5.5. Download the drop-in ZIP from [Releases](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases).

1. Put the ZIP, still zipped, in BlueMap's `resourcepacks` directory beside `core.conf`. For the legacy Sponge setup this is usually `config/bluemap/resourcepacks/`. For the standalone CLI use the config directory passed with `-c` or the CLI working directory. This package is a BlueMap resource pack.
2. Remove earlier experimental Tekkit BlueMap packs from that directory if you installed them. Restart or reload BlueMap.
3. Render into a fresh web output directory. Keep the old render as a backup until the new one is working. If you serve the map through nginx or another proxy, publish the new render under a fresh URL prefix so browsers fetch the new tiles and texture atlas together.

## Supported mods

The pack contains 14,969 mappings across 39 Forge namespaces. BlueMap verified 14,706 placements in the model yard. Coverage varies by mod and block state. The [mapping index](inventory/processed-mappings.csv) lists every packaged ID and metadata value.

- BuildCraft, Additional Pipes, Zetta Industries, Railcraft, Industrial Foregoing, IC2 Classic, Energy Control, Modular Force Field System, Iron Chests, and Iron Tanks.
- Forestry, Binnie Core, Botany, Extra Bees, Extra Trees, Genetics, Debark, Netherending Ores, Quark, Chisel, Chisels & Bits, Blockcraftery, and MCMultiPart.
- Galacticraft Core and Planets, CC: Tweaked, Computronics, Plethora, Player Plates, ProjectE, ProjectRed Exploration, Steve’s Carts, and iChunUtil.

The live test quarry mined a 9×9 plot. BlueMap renders its body and the 92-block border BuildCraft placed.

## Pending

- [255 block IDs without explicit mappings](inventory/remaining-blocks.md) and [1,855 unmapped metadata states reported by Forge](inventory/remaining-states.csv). The largest remaining groups are Forestry, Blockcraftery, IC2 Classic, Railcraft, and Extra Trees.
- The quarry’s moving gantry and drill, parked and flying Galacticraft rockets, and other entity models require renderer support. BlueMap renders the assembled launch pads.
- Some appearances depend on neighboring blocks, tile-entity data, or animation. Examples include Blockcraftery camouflage, Chisels & Bits designs, connected textures, machine activity, and tank contents.

The builders use artwork from the matching local mod JARs. See [work notes](WORK-NOTES.md) for the test fixtures and [AGENTS.md](AGENTS.md) to continue from a fresh checkout.
