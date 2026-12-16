# Tekkit 2 models for BlueMap

This resource pack targets Tekkit 2 1.2.6 (Minecraft 1.12.2) and BlueMap 1.5.5. Download the drop-in ZIP from [Releases](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases).

1. Put the ZIP, still zipped, in BlueMap's `resourcepacks` directory beside `core.conf`. For the legacy Sponge setup this is usually `config/bluemap/resourcepacks/`. For the standalone CLI use the config directory passed with `-c` or the CLI working directory. This package is a BlueMap resource pack.
2. Remove earlier experimental Tekkit BlueMap packs from that directory if you installed them. Restart or reload BlueMap.
3. Render into a fresh web output directory. Keep the old render as a backup until the new one is working. If you serve the map through nginx or another proxy, publish the new render under a fresh URL prefix so browsers fetch the new tiles and texture atlas together.

## Optional Sphax / PureBDcraft textures

Put your Sphax Tekkit 2 ZIP in the same `resourcepacks` directory as the fix. BlueMap loads ZIPs alphabetically. If your base pack and mod patch are separate, name them `10-PureBDcraft-1.12.zip` and `20-Sphax-Tekkit-2.zip`. Prefix the Tekkit 2 fix ZIP with `90-` so its compatibility assets load last. For a combined Sphax ZIP, use the `20-` prefix.

Restart BlueMap and render to a fresh output directory and URL. Blocks with matching texture paths pick up the Sphax art. Some blocks rendered using custom textures from the fix may keep their original look.

## Supported mods

The pack contains 15,593 mappings. Coverage varies by mod and block state. The [mapping index](inventory/processed-mappings.csv) lists every packaged ID and metadata value.

- BuildCraft, Additional Pipes, Logistics Pipes, CableFlux, Flux Cables, Zetta Industries, Railcraft, Industrial Foregoing, IC2 Classic, Advanced Solar Panels, Classic Fabricators, Energy Control, Modular Force Field System, Iron Chests, and Iron Tanks.
- Forestry, Binnie Core, Botany, Extra Bees, Extra Trees, Genetics, Debark, Netherending Ores, Quark, Chisel, Chisels & Bits, Blockcraftery, HammerLib, and MCMultiPart.
- Galacticraft Core and Planets, CC: Tweaked, Computronics, CraftingTable IV, Plethora, Player Plates, ProjectE, ProjectRed Exploration, Reforged, Steve’s Carts, Translocators, and iChunUtil.

The live test quarry mined a 9×9 plot. BlueMap renders its body and the 92-block border BuildCraft placed.

## Pending

- [141 block IDs without explicit mappings](inventory/remaining-blocks.md) and [1,231 unmapped metadata states reported by Forge](inventory/remaining-states.csv).
- The quarry’s moving gantry and drill, parked and flying Galacticraft rockets, and other entity models require renderer support. BlueMap renders the assembled launch pads.
- Some appearances depend on neighboring blocks, tile-entity data, or animation. Examples include Blockcraftery camouflage, Chisels & Bits designs, connected textures, machine activity, and tank contents.

The builders use artwork from the matching local mod JARs. See [work notes](WORK-NOTES.md) for the test fixtures and [AGENTS.md](AGENTS.md) to continue from a fresh checkout.
