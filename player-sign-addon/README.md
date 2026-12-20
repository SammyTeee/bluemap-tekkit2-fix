# Tekkit 2 map add-on (local test build)

For Forge 14.23.5.2860, Minecraft 1.12.2 and BlueMap 1.5.5. Keep the existing Tekkit compatibility ZIP installed.

## Player positions

Stop the Minecraft server, copy tekkitmapplayers.jar into its mods folder, and create config/tekkitmap.properties. Set the webroot to the actual map website directory, using forward slashes on Windows. For each dimension copy the exact world UUID from the matching entry in data/settings.json.

    webroot=C:/example/bluemap/web
    dimension.0=replace-with-overworld-uuid

Restart Forge. The mod writes live/players about once per second and clears it on orderly shutdown. It excludes invisible and spectator players. Test with someone online and after logout. Configure the host to bypass caching for the live/players URL. A separate web host needs a shared directory or a feed proxy. After an unclean shutdown the last feed may remain until restart.

## Sign text

Install Python 3 and nbtlib (python -m pip install nbtlib). Run this from the extracted add-on directory, once for each map. Use a consistent saved world copy. For a dimension pass the directory containing its region folder. Replace world with the ID from the webroot's data/settings.json.

    python export_signs.py "path/to/world" "path/to/webroot" world

This publishes text from vanilla standing and wall signs in that dimension. Run again after changes and reload the viewer. Text formatting is simplified. The installer creates tekkitmap files and adds two script tags to index.html. Rerun after replacing the viewer.

## Rollback

Stop Forge, remove tekkitmapplayers.jar and the configuration file. Restore live/players from live/players.before-tekkitmap if present, otherwise remove the generated feed. To remove sign support, restore index.html from tekkitmap/index-before-signs.html (or remove the two tekkitmap script tags if the viewer has since changed). Remove the installed tekkitmap folder after restoring the viewer. Map tiles, textures, settings, the compatibility ZIP and Minecraft region files are outside the add-on's write paths.
