[CmdletBinding()]
param(
    [string]$BatoceraHost = "batocera",
    [switch]$PlaylistsOnly,
    [switch]$TagsOnly,
    [switch]$WithRecoil,
    [switch]$MergeRecoilOverrides,
    [switch]$RemoveStockDemos,
    [switch]$NoBackup
)

$ErrorActionPreference = 'Stop'

if ($PlaylistsOnly -and $TagsOnly) {
    throw "Cannot specify both -PlaylistsOnly and -TagsOnly."
}
if ($MergeRecoilOverrides) {
    $WithRecoil = $true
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

if ($WithRecoil) {
    $srcRecoilDir = Join-Path $repoRoot "recoil"
    $dstRecoilDir = Join-Path $shareRoot "system\sinden_recoil"
    $dstScriptsDir = Join-Path $shareRoot "system\scripts"
    if (-not (Test-Path -LiteralPath $dstRecoilDir)) {
        New-Item -ItemType Directory -Path $dstRecoilDir -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $dstScriptsDir)) {
        New-Item -ItemType Directory -Path $dstScriptsDir -Force | Out-Null
    }
    Copy-Item -LiteralPath (Join-Path $srcRecoilDir "sinden_recoil.py") -Destination (Join-Path $dstRecoilDir "sinden_recoil.py") -Force
    Copy-Item -LiteralPath (Join-Path $srcRecoilDir "install_sinden_recoil.sh") -Destination (Join-Path $dstRecoilDir "install_sinden_recoil.sh") -Force
    Copy-Item -LiteralPath (Join-Path $srcRecoilDir "sinden_recoil_lgl_overrides.conf") -Destination (Join-Path $dstRecoilDir "sinden_recoil_lgl_overrides.conf") -Force
    Copy-Item -LiteralPath (Join-Path $srcRecoilDir "sinden_recoil.sh") -Destination (Join-Path $dstScriptsDir "sinden_recoil.sh") -Force
    Write-Host "Installed Sinden recoil switcher -> $dstRecoilDir and $dstScriptsDir"
    Write-Host "  (SMB reminder: if hooks do not fire, run 'chmod +x /userdata/system/sinden_recoil/sinden_recoil.py /userdata/system/scripts/sinden_recoil.sh' via SSH.)"

    if ($MergeRecoilOverrides) {
        $ovrPath = Join-Path $srcRecoilDir "sinden_recoil_lgl_overrides.conf"
        $confPath = Join-Path $shareRoot "system\batocera.conf"
        if ((Test-Path -LiteralPath $confPath) -and (-not $NoBackup)) {
            Copy-Item -LiteralPath $confPath -Destination "$confPath.bak.recoil" -Force
            Write-Host "Backed up batocera.conf -> $confPath.bak.recoil"
        }
        $existingLines = if (Test-Path -LiteralPath $confPath) {
            [System.IO.File]::ReadAllText($confPath) -split "\r?\n"
        } else { @() }
        if ($existingLines.Count -gt 0 -and $existingLines[$existingLines.Count - 1] -eq "") {
            $existingLines = $existingLines[0..($existingLines.Count - 2)]
        }

        $existingKeys = [System.Collections.Generic.HashSet[string]]::new()
        $sawGlobal = $false
        $outLines = [System.Collections.Generic.List[string]]::new()
        foreach ($ln in $existingLines) {
            $tr = $ln.Trim()
            if ($tr -and (-not $tr.StartsWith("#")) -and $tr.Contains("=")) {
                $k = $tr.Split("=", 2)[0].Trim()
                if ($k -eq "controllers.guns.recoil") {
                    $outLines.Add("controllers.guns.recoil=gun")
                    $sawGlobal = $true
                    [void]$existingKeys.Add($k)
                    continue
                }
                [void]$existingKeys.Add($k)
            }
            $outLines.Add($ln)
        }

        $toAppend = [System.Collections.Generic.List[string]]::new()
        foreach ($ln in ([System.IO.File]::ReadAllText($ovrPath) -split "\r?\n")) {
            $s = $ln.Trim()
            if (-not $s -or $s.StartsWith("#") -or (-not $s.Contains("="))) { continue }
            $k = $s.Split("=", 2)[0].Trim()
            if ($k -eq "controllers.guns.recoil") { continue }
            if (-not $existingKeys.Contains($k)) {
                $toAppend.Add($s)
                [void]$existingKeys.Add($k)
            }
        }

        if (-not $sawGlobal) {
            if ($outLines.Count -gt 0 -and $outLines[$outLines.Count - 1] -ne "") { $outLines.Add("") }
            $outLines.Add("controllers.guns.recoil=gun")
        }
        if ($toAppend.Count -gt 0) {
            if (-not ($outLines -contains "# --- Per-game Sinden recoil overrides ---")) {
                if ($outLines.Count -gt 0 -and $outLines[$outLines.Count - 1] -ne "") { $outLines.Add("") }
                $outLines.Add("# --- Per-game Sinden recoil overrides ---")
            }
            foreach ($item in $toAppend) { $outLines.Add($item) }
        }

        $utf8NoBom = [System.Text.UTF8Encoding]::new($false)
        [System.IO.File]::WriteAllText($confPath, ($outLines -join "`n") + "`n", $utf8NoBom)
        Write-Host "Merged $($toAppend.Count) new Sinden recoil override(s) into $confPath (UTF-8 no BOM, LF)."
    }
}

Write-Host ""
Write-Host "Next steps on Batocera:"
Write-Host "  1. Restart EmulationStation (Start -> Quit -> Restart EmulationStation) or reboot."
Write-Host "     ('Update Games Lists' alone does not reload gamesdb.xml or new collection files.)"
Write-Host "  2. Enable the playlists you want under:"
Write-Host "     Start -> Game Collection Settings -> Custom Game Collections"
