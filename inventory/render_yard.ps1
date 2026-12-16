param(
    [Parameter(Mandatory = $true)][string] $Version,
    [Parameter(Mandatory = $true)][string] $RenderDirectory
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$release = Resolve-Path "dist/tekkit2-bluemap-1.2.6-$Version.zip"
$render = New-Item -ItemType Directory -Path $RenderDirectory
$env:PYTHONPATH = (Resolve-Path inventory/.deps).Path
$packs = @(
    'buildcraft-machines', 'storage', 'slants', 'industry', 'galacticraft-machines',
    'ic2-machines', 'chisel', 'launch-equipment', 'terrain', 'fixtures', 'registry-statics', 'generated-assets', 'chisel-registry'
) | ForEach-Object { "tekkit2-$_-1.2.6.zip" }
python inventory/build_machine_yard.py --yard "$($render.FullName)/fixture" @packs
if ($LASTEXITCODE) { throw 'Fixture generation failed' }

$maxZ = (Import-Csv inventory/machine-yard.csv | ForEach-Object { [int] $_.z } | Measure-Object -Maximum).Maximum
$maxZ = [Math]::Ceiling(($maxZ + 3) / 32) * 32 - 1
New-Item -ItemType Directory "$($render.FullName)/data","$($render.FullName)/resourcepacks" | Out-Null
Copy-Item map/core.conf $render
Set-Content "$($render.FullName)/render.conf" @"
webroot: "web"
maps: [
  {
    id: "machines"
    name: "Tekkit 2 model yard"
    world: "fixture"
    minX: 0
    maxX: 63
    minZ: 0
    maxZ: $maxZ
    renderCaves: true
  }
]
"@
Get-ChildItem map/data -File | ForEach-Object {
    New-Item -ItemType HardLink -Path "$($render.FullName)/data/$($_.Name)" -Target $_.FullName | Out-Null
}
Copy-Item $release "$($render.FullName)/resourcepacks"
$bluemap = Resolve-Path map/BlueMap-1.5.5-cli.jar
Push-Location $render
try {
    java -Xmx1600M -jar $bluemap -v 1.12.2 -r
    if ($LASTEXITCODE) { throw 'BlueMap render failed' }
} finally {
    Pop-Location
}
python inventory/verify_machine_yard.py "$($render.FullName)/web/data"
if ($LASTEXITCODE) { throw 'Fixture verification failed' }
