# tekkit 2 models for bluemap

a resource pack for Tekkit 2 **1.2.6**, Minecraft **1.12.2**, and BlueMap **1.5.5**. it adds block models for machines, pipes, cables, and more.

[**download the drop-in ZIP**](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases/download/v0.1.32/tekkit2-bluemap-1.2.6-v0.1.32.zip) · [all releases](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases)

![close-up of a hillside build with a Blockcraftery roof and a solar panel](docs/images/world-detail.webp)

*downloaded Tekkit 2 world with 128× [PureBDcraft by BDcraft](https://bdcraft.net/).*

## install

1. drop the ZIP into BlueMap's `resourcepacks` folder beside `core.conf`. leave it zipped.
2. remove any old versions of the fix, then restart BlueMap.
3. render to a fresh output directory and URL so the tiles and textures stay in sync.

## optional sphax textures

put the packs in the same folder. BlueMap loads them alphabetically.

1. `10-PureBDcraft-1.12.zip` for the base pack
2. `20-Tekkit2.zip` for the mod patch or a combined pack
3. prefix this project's fix ZIP with `90-` so it loads last

restart and rerender. in our 128× test, vanilla blocks picked up Sphax and many modded blocks kept the fix pack's textures.

## coverage

v0.1.32 has **15,593 block and metadata mappings**. the test yard verified **15,367 placements**, including 24 diagonal slant states and all four quarry facings.

- **machines and power** — BuildCraft quarries and engines, Railcraft boiler parts and tracks, IC2 Classic electrical storage, and disconnected CableFlux and Flux Cables models.
- **storage and launch pads** — Iron Chests, Iron Tanks, assembled Galacticraft rocket and buggy pads, and a static NASA Workbench.
- **building and terrain** — Blockcraftery slants, stairs and frames, Chisel variants, Forestry and Extra Trees wood, and ores from IC2 Classic, Galacticraft, and ProjectRed.

![BuildCraft quarry frame, engine, and mined bedrock floor](docs/images/quarry.webp)

*the local quarry test verified the machine body and all 92 frame blocks around the mined 9×9 plot.*

the models are mostly static. quarry gantry motion, rocket entities, cable connections, and Blockcraftery camouflage still have gaps. the release backlog includes 141 block IDs without explicit mappings.

[full mapping list](inventory/processed-mappings.csv) · [remaining blocks](inventory/remaining-blocks.md) · [work notes](WORK-NOTES.md)

### Optional player markers and sign text

The [player and sign test add-on](player-sign-addon/tekkitmap-addon-test.zip) works alongside the Tekkit 2 resource pack. See the [installation and rollback guide](player-sign-addon/README.md) for the server-side Forge JAR, viewer setup and sign export.
