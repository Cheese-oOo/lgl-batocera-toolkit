<p align="center">
  <img src="../assets/recoil-banner.svg" alt="Per-Game Sinden Recoil Switcher" width="100%" />
</p>

<p align="center">
  <a href="../README.md">← Toolkit Home</a> ·
  <a href="../docs/UPGRADE_GUIDE_V43_TO_V45.md">Upgrade Guide</a> ·
  <a href="../docs/GAME_AND_SYSTEM_FIXES.md">Game &amp; System Fixes</a> ·
  <a href="../docs/ALIENS_EXTERMINATION_WINE_FIX.md">Aliens Wine Fix</a> ·
  <strong>Sinden Recoil</strong>
</p>

# Per-Game Sinden Recoil Switcher (Single Shot vs. Machine Gun vs. Off)

Stock Batocera only gives you **one global recoil setting** (`controllers.guns.recoil`) for your whole system. Switching between a single-shot game (*Time Crisis*, *Point Blank*, *Duck Hunt*, *House of the Dead 1–3*) and a full-auto machine-gun game (*Operation Wolf*, *Alien 3*, *Terminator 2*, *Ghost Squad*, *House of the Dead 4*, *Let's Go Jungle*, *Aliens Armageddon*) normally means holding D-Pad Up on every gun for 3–5 seconds every time you launch a game.

[`sinden_recoil.py`](sinden_recoil.py) and [`sinden_recoil.sh`](sinden_recoil.sh) automate recoil switching per game via Batocera's EmulationStation `gameStart` / `gameStop` scripting hook in `/userdata/system/scripts/`. Everything stays inside `/userdata/system/`, so it **survives Batocera upgrades with zero `/boot/overlay` edits**.

> [!WARNING]
> **Hardware Disclaimer (YMMV — Sinden Lightguns Only)**
> This recoil switcher is built and tested specifically for **Sinden Lightguns** (`LightgunMono` + `virtual-sindenlightgun-add`). I only own Sinden Lightguns and **do not know if this approach can be adapted for other recoil gun brands** (GUN4IR, Retro Shooter, OpenFIRE, etc.).

---

## Recoil Modes Supported

Leave Batocera's global default on **Single Shot** (`controllers.guns.recoil=gun`), then override only full-auto / disabled titles in `/userdata/system/batocera.conf` using `<system>["<exact_rom_filename>"].sinden_recoil=<mode>` or `<system>.sinden_recoil=<mode>`:

| Mode Key | Alias | Behavior | `TriggerRecoilNormalOrRepeat` | `RecoilStrength` | `AutoRecoilStrength` | `AutoRecoilStartDelay` |
|---|---|---|---:|---:|---:|---:|
| `gun` *(default)* | `single` | True single-shot heavy kick | `0` | `100` | `40` | `150 ms` |
| `gun-quiet` | `single-quiet` | Quieter single-shot kick | `0` | `40` | `40` | `150 ms` |
| `machinegun-quiet` *(recommended auto)* | — | Full-auto rapid pulses without battering the solenoid | `1` | `100` | `40` | `1 ms` |
| `machinegun` | — | Full-auto rapid pulses at max strength | `1` | `100` | `100` | `1 ms` |
| `mixed` | — | Hard single shot (`100`) on tap, quiet auto (`40`) if held after `25 ms` | `1` | `100` | `40` | `25 ms` |
| `off` | `disabled`, `0` | Recoil disabled (e.g. *Fruit Ninja FX2*) | `0` | `100` | `40` | `150 ms` |

- Included preset file [`sinden_recoil_lgl_overrides.conf`](sinden_recoil_lgl_overrides.conf) comes with **144 pre-classified overrides** (`machinegun-quiet` + `off`) verified against an LGL Batocera build (arcade + home consoles + retro computers + TeknoParrot/Wine `.wsquashfs`). *(Includes the SNES single-shot fix keeping *Yoshi's Safari*, *Battle Clash*, and *Metal Combat* on default `gun`.)*
- Automatically preserves `LD_PRELOAD=/usr/lib/libjpeg.so.8` if running on PS5 Batocera (`/etc/init.d/S00ps5runexec`).

---

## Installation on Batocera

### Install scripts only (classify your own games)

```sh
bash recoil/install_sinden_recoil.sh
```

### Install scripts + merge all 144 LGL overrides into `/userdata/system/batocera.conf`

```sh
bash recoil/install_sinden_recoil.sh --merge-overrides
```

*(Creates a timestamp-safe backup `batocera.conf.bak.recoil` first and preserves existing custom overrides.)*

Or use the repo-wide installer flags from the root directory:
- SSH / Linux: `bash tools/install.sh --with-recoil --with-recoil-overrides`
- Windows SMB: `powershell -ExecutionPolicy Bypass -File tools\install_windows_smb.ps1 -WithRecoil -MergeRecoilOverrides`

---

## CLI Commands (SSH / Terminal)

```sh
# Check active LightgunMono daemons and live XML recoil values
python3 /userdata/system/sinden_recoil/sinden_recoil.py status

# Verify every .sinden_recoil override in batocera.conf exists on disk
python3 /userdata/system/sinden_recoil/sinden_recoil.py audit

# Set or change a game override cleanly
python3 /userdata/system/sinden_recoil/sinden_recoil.py set wii "Ghost Squad (USA).rvz" machinegun-quiet

# Revert a game back to global default (gun)
python3 /userdata/system/sinden_recoil/sinden_recoil.py set wii "Ghost Squad (USA).rvz" default

# Export full Markdown + CSV inventory of your ROMs
python3 /userdata/system/sinden_recoil/sinden_recoil.py export

# Dry-run test without restarting mono-service
python3 /userdata/system/sinden_recoil/sinden_recoil.py --dry-run gameStart mame mame mame /userdata/roms/mame/opwolf.zip
```

---

## Auto-Classify Your Own Custom ROM Set With AI

If your ROM filenames differ from [`sinden_recoil_lgl_overrides.conf`](sinden_recoil_lgl_overrides.conf), paste [`prompts/SINDEN_RECOIL_PROMPT.md`](../prompts/SINDEN_RECOIL_PROMPT.md) into Antigravity, Claude Code, Codex, or Cursor. It scans every ROM folder on disk, classifies single-shot vs. machine-gun titles, shows you the list to review first, writes exact `batocera.conf` overrides, and runs `audit` to guarantee zero filename mismatches.
