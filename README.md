# tekkit 2 models for bluemap

a resource pack for Tekkit 2 **1.2.6**, Minecraft **1.12.2**, and BlueMap **1.5.5**. it adds block models for machines, pipes, cables, and more.

[**download the drop-in ZIP**](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases/download/v0.1.32/tekkit2-bluemap-1.2.6-v0.1.32.zip) · [all releases](https://github.com/SammyTeee/bluemap-tekkit2-fix/releases)

![aerial view of the downloaded Tekkit 2 world with its forest, lakes, and buildings](docs/images/world-overview.webp)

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

![closer view of the hillside build and its blockcraftery roof](docs/images/world-detail.webp)

*screenshots from BlueMap with 128× [PureBDcraft by BDcraft](https://bdcraft.net/).*

## coverage

[block mappings](inventory/processed-mappings.csv) · [remaining blocks](inventory/remaining-blocks.md) · [work notes](WORK-NOTES.md)

connected textures, moving machine parts, and entities such as assembled rockets have limited coverage.
