$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$name = 'forge-1.12.2-14.23.5.2860.jar'
$scan = New-Item -ItemType Directory -Path registry-scan -Force
$classes = New-Item -ItemType Directory -Path registry-scan/classes -Force
New-Item -ItemType Directory -Path registry-scan/mods -Force | Out-Null

javac --release 8 -proc:none -cp "server/$name" -d $classes "$PSScriptRoot/RegistryExport.java"
if ($LASTEXITCODE) { throw 'Registry exporter compilation failed' }
jar cf registry-scan/mods/tekkit-registry-export.jar -C $classes .
if ($LASTEXITCODE) { throw 'Registry exporter packaging failed' }

foreach ($file in @($name, 'minecraft_server.1.12.2.jar')) {
    if (!(Test-Path "registry-scan/$file")) {
        New-Item -ItemType HardLink -Path "registry-scan/$file" -Target "server/$file" | Out-Null
    }
}
if (!(Test-Path registry-scan/libraries)) {
    New-Item -ItemType Junction -Path registry-scan/libraries -Target (Resolve-Path server/libraries) | Out-Null
}
Copy-Item server/config,server/scripts,server/eula.txt -Destination $scan -Recurse -Force
robocopy server/mods registry-scan/mods /E /NFL /NDL /NJH /NJS /NC /NS
if ($LASTEXITCODE -ge 8) { throw 'Copying installed mods failed' }
Set-Content registry-scan/server.properties @'
server-ip=127.0.0.1
server-port=25567
level-name=diagnostic-world
'@
$java8 = Resolve-Path runtime/jdk8u514-b01-jre/bin/java.exe
Push-Location $scan
try {
    $report = New-Item -ItemType Directory -Path ("export-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss'))
    $output = Join-Path $report.FullName 'blockstates.tsv'
    & $java8 "-Dtekkit.registryExport=$output" -Xms512M -Xmx2G -jar $name nogui
    if ($LASTEXITCODE -or !(Test-Path $output)) {
        throw 'Forge did not export the registry'
    }
    Get-ChildItem $report -Filter '*.tsv' | Copy-Item -Destination $scan -Force
} finally {
    Pop-Location
}
