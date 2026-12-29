[CmdletBinding()]
param(
    [string]$BatoceraHost = "batocera",
    [switch]$PlaylistsOnly,
    [switch]$TagsOnly,
    [switch]$RemoveStockDemos,
    [switch]$NoBackup
)

$ErrorActionPreference = 'Stop'

if ($PlaylistsOnly -and $TagsOnly) {
    throw "Cannot specify both -PlaylistsOnly and -TagsOnly."
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$shareRoot = "\\$BatoceraHost\share"
$esCfgDir = Join-Path $shareRoot "system\configs\emulationstation"

if (-not (Test-Path -LiteralPath $esCfgDir)) {
    throw "Batocera EmulationStation config folder not reachable at '$esCfgDir'. Make sure Batocera is powered on and reachable as '\\$BatoceraHost\share' (or pass -BatoceraHost <IP>)."
}

if (-not $PlaylistsOnly) {
    $srcGdb = Join-Path $repoRoot "resources\gamesdb.xml"
    $dstResDir = Join-Path $esCfgDir "resources"
    $dstGdb = Join-Path $dstResDir "gamesdb.xml"

    if (-not (Test-Path -LiteralPath $srcGdb)) {
        throw "Missing source file: $srcGdb"
    }
    if (-not (Test-Path -LiteralPath $dstResDir)) {
        New-Item -ItemType Directory -Path $dstResDir -Force | Out-Null
    }
    if ((Test-Path -LiteralPath $dstGdb) -and (-not $NoBackup)) {
        Copy-Item -LiteralPath $dstGdb -Destination "$dstGdb.bak" -Force
        Write-Host "Backed up existing gamesdb.xml -> $dstGdb.bak"
    }
    Copy-Item -LiteralPath $srcGdb -Destination $dstGdb -Force
    Write-Host "Installed lightgun tags -> $dstGdb"
}

if (-not $TagsOnly) {
    $srcCollDir = Join-Path $repoRoot "collections"
    $dstCollDir = Join-Path $esCfgDir "collections"
    if (-not (Test-Path -LiteralPath $dstCollDir)) {
        New-Item -ItemType Directory -Path $dstCollDir -Force | Out-Null
    }
    $cfgs = Get-ChildItem -LiteralPath $srcCollDir -Filter "custom-*.cfg" -File
    foreach ($cfg in $cfgs) {
        Copy-Item -LiteralPath $cfg.FullName -Destination (Join-Path $dstCollDir $cfg.Name) -Force
    }
    Write-Host "Installed $($cfgs.Count) custom lightgun playlist(s) -> $dstCollDir"
}

if ($RemoveStockDemos) {
    $romsDir = Join-Path $shareRoot "roms"
    $singleDemos = @(
        "c64\fix_it_felix_64.d64",
        "megadrive\Old-Towers.bin",
        "nes\2048 (tsone).nes",
        "snes\DonkeyKongClassic (Shiru).smc",
        "pygame\retrotrivia"
    )
    foreach ($rel in $singleDemos) {
        $target = Join-Path $romsDir $rel
        if (Test-Path -LiteralPath $target) {
            Remove-Item -LiteralPath $target -Recurse -Force
            Write-Host "Removed demo: $target"
        }
    }

    $demoSystems = @("colortvgame", "gba", "mrboom", "pcengine", "prboom", "sdlpop")
    foreach ($sys in $demoSystems) {
        $sysDir = Join-Path $romsDir $sys
        if (Test-Path -LiteralPath $sysDir) {
            $items = Get-ChildItem -LiteralPath $sysDir -Force | Where-Object { $_.Name -ne "_info.txt" }
            foreach ($it in $items) {
                Remove-Item -LiteralPath $it.FullName -Recurse -Force
                Write-Host "Removed ($sys): $($it.Name)"
            }
        }
    }
}

Write-Host ""
Write-Host "Next steps on Batocera:"
Write-Host "  1. Restart EmulationStation (Start -> Quit -> Restart EmulationStation) or reboot."
Write-Host "     ('Update Games Lists' alone does not reload gamesdb.xml or new collection files.)"
Write-Host "  2. Enable the playlists you want under:"
Write-Host "     Start -> Game Collection Settings -> Custom Game Collections"
