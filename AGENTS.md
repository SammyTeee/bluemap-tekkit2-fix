# Agent guide

## Project and handoff

This is a BlueMap resource pack for Tekkit 2 **1.2.6**, Minecraft **1.12.2**, and BlueMap **1.5.5**. The repository is `SammyTeee/bluemap-tekkit2-fix`.

- Read `WORK-NOTES.md`, the latest GitHub release, and `git status` before resuming. Check `inventory/processed-mappings.csv` to avoid duplicating verified work.
- Use `inventory/remaining-blocks.md` for the per-namespace backlog. It lists registry IDs without explicit mappings. Existing assets may already render some of them, and mapped IDs can still have uncovered metadata variants.

## Fresh checkout on another machine

1. Clone `https://github.com/SammyTeee/bluemap-tekkit2-fix.git` and track `origin/main`. Read the most recent section of `WORK-NOTES.md` and the latest published release before choosing a batch.
2. Extract the Tekkit 2 **1.2.6** server distribution into `server/` under the checkout. The builders need the installed JARs under `server/mods/` and a Forge-created `server/world/level.dat` with the pack's registry. You can generate a disposable local world with Forge `14.23.5.2860`. Use a dedicated local test world and port 25566 when reproducing the live exhibits.
3. Install Python 3.10 or newer and its `nbtlib` and `Pillow` dependencies. The PowerShell helpers look in `inventory/.deps`, which can be prepared with `python -m pip install --target inventory/.deps nbtlib Pillow`. Set `PYTHONPATH` to that directory for manual commands. Install a Java 8 runtime for Forge, a JDK with `javac --release 8` and `jar` for the export mod, and a Java runtime for BlueMap. The Windows helpers expect a Java 8 runtime under `runtime/jdk8u514-b01-jre`; adjust the helper path to match your installed JRE if needed.
4. Download `BlueMap-1.5.5-cli.jar` from the upstream v1.5.5 release into `map/`. Run it with `-v 1.12.2` and its configuration under `map/`. BlueMap generates `core.conf` and downloads its Minecraft assets after its download setting is configured. The builders expect `map/data/minecraft-client-1.12.0.jar`.
5. Run `python inventory/scan.py` to reconstruct the installed registry inventory. Run `inventory/export_registry.ps1` to reconstruct the runtime TSVs. Generated files, the full modpack, cached assets, local server saves, testing tools under `registry-scan/`, and rendered tiles are ignored by Git. The release can be tested directly from its published ZIP if you only need to inspect the result.

## Rebuild an existing release

1. Check out its tag or use the build script's current version on `main`. Run the pack builders in `inventory/` against the exact Tekkit 2 1.2.6 mods. Build the hand-authored packs first. The generated builders read the processed index to avoid overriding the handcrafted mappings.
2. The three registry-driven builders run in order as `build_registry_pack.py`, `build_generated_assets.py`, and `build_chisel_registry_pack.py`. The tracked `inventory/processed-mappings.csv` provides the baseline on a fresh checkout. After changes, run `index_processed.py`, `build_backlog.py`, and `build_release.py`. The index rejects duplicate mappings and the release builder rejects asset conflicts.
3. Run `inventory/render_yard.ps1 -Version <release-tag> -RenderDirectory <fresh-local-directory>` to generate the fixture, render from the merged ZIP alone, and run the mesh verifier. Test the live quarry and rockets separately if the local Minecraft save contains them. Record the verifier results and unresolved visuals in `WORK-NOTES.md`.
4. To publish from another machine, use authenticated GitHub release tooling and upload the single verified ZIP from `dist/`. Local scripts inside `dist/` are deliberately untracked. The repository itself contains no release credentials.

After serving the verified yard, generate the local navigation page with `python inventory/build_showcase.py /<yard-url-prefix> /<exhibit-url-prefix> map-viewer/web/showcase/index.html`. The page links each block in the current yard manifest to its camera position.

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
