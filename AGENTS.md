# Agent guide

## Project and handoff

This is a BlueMap resource pack for Tekkit 2 **1.2.6**, Minecraft **1.12.2**, and BlueMap **1.5.5**. The repository is `SammyTeee/bluemap-tekkit2-fix`.

- Read `WORK-NOTES.md`, the latest GitHub release, and `git status` before resuming. Check `inventory/processed-mappings.csv` to avoid duplicating verified work.
- Use `inventory/remaining-blocks.md` for the per-namespace backlog. It lists registry IDs without explicit mappings. Existing assets may already render some of them, and mapped IDs can still have uncovered metadata variants.

## Build and verify

- Read the exact installed mod JARs in `server/mods`. Use the local Forge registry and mod metadata decoding to confirm valid inputs. Use namespaced `namespace:block:metadata` keys in the release because numeric IDs are world-specific.
- Run `inventory/export_registry.ps1` with Java 8 available under `runtime/` and a current JDK on PATH. It copies the local mod set into an isolated scan directory and exports the metadata round trips, Debark state links, fluid sprites and colors, and Chisel variant paths.
- Static models are acceptable. Document approximations and any appearance that relies on tile entities, live animation, or neighbor state. Verify a machine actually exists in the installed registry before adding it to the fixture.
- Keep builders in `inventory/`. Register new subpacks in `inventory/index_processed.py`, run it, and regenerate the backlog with `python inventory/build_backlog.py`. Add the new pack alongside the previous machine-yard packs when generating the fixture. The yard builder and region scanner use `nbtlib`. Some texture builders also require Pillow.
- Build the merged release ZIP with `python inventory/build_release.py`. Use a fresh render root and load the merged ZIP by itself. Verify it with `python inventory/verify_machine_yard.py <web-data-directory>`. Extend the verification for the new models where practical. Check actual texture usage and significant orientations, along with the existing quarry and slant checks. For terrain changes, run `inventory/trace_missing.py` against the updated render.
- Give each changed atlas a fresh URL prefix. BlueMap 1.5.5 caches tiles, and pairing tiles from one render with another render's atlas will scramble textures. Use the shared local BlueMap JAR and serve the verified fixture on port 8100 when that local setup is available.
- The working quarry in the local Minecraft world is at (16, 96, -56). Run `inventory/verify_powered_quarry.py` on its rendered BlueMap data to check the real border and mined area. Three assembled rocket pads sit beside it at x=35, y=96, and z=-50, -43, and -36. Tier 1 through Tier 3 rockets can be inspected in Minecraft.

## Publish and report

- Update `WORK-NOTES.md` with the verified states, caveats, current yard URL, and next unfinished work. Keep runtime downloads, worlds, render outputs, screenshots, and generated packs out of Git.
- For compatibility changes, commit and push the source and publish the verified drop-in ZIP as a new versioned GitHub release. Check that the uploaded asset is present and report the download link. Users install the ZIP in BlueMap's `resourcepacks` directory beside `core.conf`.
- Production deployment requires a separate user request.
- In the handoff, give the test-yard URL, release link, verification scope, and remaining work. List the mods touched in lowercase, separated by commas.
