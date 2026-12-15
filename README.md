# Tekkit 2 models for BlueMap

This resource pack targets Tekkit 2 1.2.6 (Minecraft 1.12.2) and BlueMap 1.5.5. Download the ZIP from Releases.

1. Put the ZIP, still zipped, in BlueMap's `resourcepacks` directory beside `core.conf`. For the legacy Sponge setup this is usually `config/bluemap/resourcepacks/`. For the standalone CLI use the config directory passed with `-c` or the CLI working directory. This package is a BlueMap resource pack.
2. Remove earlier experimental Tekkit BlueMap packs from that directory if you installed them. Restart or reload BlueMap.
3. Render into a fresh web output directory. Keep the old render as a backup until the new one is working. If you serve the map through nginx or another proxy, publish the new render under a fresh URL prefix so browsers fetch the new tiles and texture atlas together.

Coverage is listed in [the mapping index](inventory/processed-mappings.csv). The quarry body, machines, and storage models are static. Many Tekkit 2 blocks outside the test areas still need mappings.

The builders use artwork from matching local mod JARs. The custom render mappings are maintained in this repository. See [work notes](WORK-NOTES.md) for the test fixtures.
