@echo off
setlocal
cd /d "%~dp0map-spawn"
start "BlueMap renderer" java -Xms128M -Xmx1G -jar ../map/BlueMap-1.5.5-cli.jar -v 1.12.2 -r -u
cd /d "%~dp0map-viewer"
java -Xmx256M -jar ../map/BlueMap-1.5.5-cli.jar -w
