<p align="center">
  <img src="../assets/upgrade-banner.svg" alt="LGL v43 to Batocera v45 Upgrade Guide" width="100%" />
</p>

<p align="center">
  <a href="../README.md">← Toolkit Home</a> ·
  <strong>Upgrade Guide</strong> ·
  <a href="GAME_AND_SYSTEM_FIXES.md">Game &amp; System Fixes</a> ·
  <a href="ALIENS_EXTERMINATION_WINE_FIX.md">Aliens Wine Fix</a> ·
  <a href="../recoil/README.md">Sinden Recoil</a>
</p>

# LGL v43 → Batocera v45 (Butterfly) Upgrade Guide & Fixes

How to upgrade an **LGL Batocera v43** image (x86_64 PC / mini-PC) cleanly onto **Batocera v45 / Butterfly** (and future `v46+` builds) without `/boot/overlay` breakages, keeping custom Wine/TeknoParrot `.wsquashfs` games, Chihiro `.squashfs`, ArcadeDuck, OpenRaven, Keisho, lightgun tags, and per-game Sinden recoil working automatically.

> [!WARNING]
> **Unofficial & YMMV — Read Before Upgrading!**
> - **This guide and toolkit are unofficial and are NOT affiliated with, endorsed by, or supported by LGL (Light Gun Lunatics), RGS Team, Batocera.linux, or Sinden Lightgun in any way** — this project simply builds on their work. Please do not ask them for support on these third-party scripts.
> - **Back up before making changes:** Always back up `/userdata/system/` (especially `batocera.conf`, `services/`, and `configs/emulationstation/`) before running `batocera-upgrade` or `--fix`.
> - **Never run `batocera-save-overlay`** on v45+. Stale `/boot/overlay` snapshots shadow new Batocera system files across updates. All fixes here live safely under `/userdata/system/`.

---

## Why Upgrading LGL v43 Directly Breaks Stuff (and What Each Fix Does)

Batocera v44 and v45 (Butterfly) introduced Python `3.14`, replaced `emulatorlauncher` with `batocera-launch`, added **OpenRaven**, **Keisho**, **ArcadeDuck**, and **xemu-chihiro**, and changed several launcher modules. Everything below is handled automatically at boot by [`upgrade-toolkit/`](../upgrade-toolkit/):

| What Changed in Batocera v44–v45 | Symptom After Upgrading from LGL v43 | Upgrade-Safe Fix Included Here |
|---|---|---|
| **1. Stale `/boot/overlay` & legacy `rgs_config`** | Old v43 `/boot/overlay` shadows the new Python/Mesa/ES binaries (`wineGenerator.py` crashes or wrong Python ABI), and v43's `rgs_config` re-runs `batocera-save-overlay` at every boot. | Replace `/userdata/system/services/rgs_config` with [`services/rgs_config`](../upgrade-toolkit/services/rgs_config) and clean `/boot/overlay` via `post_upgrade_check.py --fix`. |
| **2. `emulatorlauncher` → `batocera-launch`** | Custom LGL `es_systems_*.cfg` files (`segarw`, `segare`, `arcadepc`, `typex`, `typex2`, `globalvr`, `konamipc`, `namcoes3`, etc.) call `emulatorlauncher`, which no longer exists by default in v45. | `apply_v45_patches.py` creates `/usr/bin/emulatorlauncher` → `/usr/bin/batocera-launch` in RAM on every boot (`custom_service`). |
| **3. Python `3.11` → `3.14` & `wine.py` rewrite** | LGL v43's hardcoded `wineGenerator.py` breaks; Wine lightgun `.wsquashfs` games lose `WINE_FORCE_RAWINPUT=1`, `WINE_RAWMOUSE_COUNT`, custom system allowance, and `batocera-wine-guns` / DemulShooter launching. | `apply_v45_patches.py` discovers `wine.py` dynamically via `entry_points.txt` (works across `python3.14` → `3.15+`) and injects `_setup_lgl_guns`, `_start_lgl_guns`, and `_stop_lgl_guns` at boot. |
| **4. Chihiro `.squashfs` & `usb-xbox-lightgun` in `xemu.py`** | Custom RGS Chihiro AppImage (`128 MB`, custom BIOS/HDD/EEPROM) and Xbox `usb-xbox-lightgun` bindings stop loading when `xemu.py` changes. | `apply_v45_patches.py` patches `xemu.py` dynamically at boot (using AppImage when `.squashfs` + `use_guns=1`, otherwise falling back to stock v45 `xemu-chihiro` / `xemu`). |
| **5. `virtual-sindenlightgun-add` recoil case handling** | Stock Batocera v45 doesn't differentiate `gun` (single `100`) vs `machinegun-quiet` (`100` tap / `40` rapid auto @ `1ms`) vs `mixed`. *(Sinden Lightguns only.)* | `apply_v45_patches.py` injects the clean recoil `case` override into `/usr/bin/virtual-sindenlightgun-add` at boot and triggers `sinden_recoil.py apply-default`. |
| **6. Shadowing `es_systems.cfg` & hybrid emulators** | A full `/userdata/system/configs/emulationstation/es_systems.cfg` hides new v45 systems; old `es_systems_*.cfg` files miss v45's **OpenRaven**, **Keisho**, and **xemu-chihiro**. | Remove stale full `es_systems.cfg` (`post_upgrade_check.py --fix`) and optionally install hybrid configs in [`es_systems_fixes/`](../upgrade-toolkit/es_systems_fixes/) (`chihiro`, `hikaru`, `model2`, `rawthrills`). |
| **7. Legacy `.core=mess`, Mesen HD Packs & Lightgun Tags** | Old `batocera.conf` lines with `.core=mess` break; custom LGL systems lose gun icons in ES; NES Duck Hunt may still boot an HD pack unless disabled. | `post_upgrade_check.py --fix` converts `.core=mess` → `mame` and fixes `system.services`; [`resources/gamesdb.xml`](../resources/gamesdb.xml) tags all `490` lightgun games across custom LGL systems. |

---

## Step-by-Step Upgrade Runbook (LGL v43 → v45 / Butterfly)

### Step 1 — Back Up & Clear Any Old `/boot/overlay` Before Updating

Over SSH (`ssh root@batocera`) or Batocera terminal (`F1` → Applications → xterm):

```sh
# 1. Check if a legacy /boot/overlay exists
ls -la /boot/boot/overlay /boot/overlay 2>/dev/null || true

# 2. If present, remount /boot read-write, back it up to /userdata, and remove it
mkdir -p /userdata/system/backups/pre_v45_upgrade
cp -p /userdata/system/batocera.conf /userdata/system/backups/pre_v45_upgrade/batocera.conf.bak
cp -p /userdata/system/services/rgs_config /userdata/system/backups/pre_v45_upgrade/rgs_config.v43.bak 2>/dev/null || true

mount -o remount,rw /boot
for ov in /boot/boot/overlay /boot/overlay; do
  if [ -e "$ov" ]; then
    cp -p "$ov" /userdata/system/backups/pre_v45_upgrade/overlay.v43.bak
    rm -f "$ov"
  fi
done
mount -o remount,ro /boot
```

### Step 2 — Upgrade Batocera to v45 / Butterfly

1. If you want to track **Batocera Butterfly (v45-dev)** instead of stable releases:
   - In `/userdata/system/batocera.conf`, set `updates.type=butterfly` (or in EmulationStation: **Main Menu → Updates & Downloads → Update Type → Butterfly**).
2. Run **Main Menu → Updates & Downloads → Start Update** (or `batocera-upgrade` over SSH) and reboot when prompted.

> [!NOTE]
> Upgrading Batocera only replaces the read-only OS image (`/boot/batocera` + `/boot/rufomaculata`). Your `/userdata` partition (`roms`, `bios`, `saves`, `batocera.conf`, `system/`) stays intact.

### Step 3 — Install the Upgrade Toolkit & Safe Boot Services

Clone or copy [`Cheese-oOo/lgl-batocera-toolkit`](https://github.com/Cheese-oOo/lgl-batocera-toolkit) onto Batocera over SSH and run:

```sh
git clone https://github.com/Cheese-oOo/lgl-batocera-toolkit.git
cd lgl-batocera-toolkit

# Install boot patcher, doctor, safe rgs_config & custom_service,
# plus hybrid v45 es_systems_*.cfg fixes (chihiro, hikaru, model2, rawthrills)
bash upgrade-toolkit/install_upgrade_toolkit.sh --with-es-fixes
```

What this installs cleanly under `/userdata/system/`:
- `/userdata/system/lgl_v45_patches/apply_v45_patches.py` (RAM boot patcher — run automatically at boot by `custom_service`)
- `/userdata/system/lgl_v45_patches/post_upgrade_check.py` (Post-upgrade doctor)
- `/userdata/system/lgl_v45_patches/sinden_recoil.py` + `/userdata/system/scripts/sinden_recoil.sh`
- `/userdata/system/services/custom_service` & [`services/rgs_config`](../upgrade-toolkit/services/rgs_config)
- Optional `--with-es-fixes`: installs [`es_systems_chihiro.cfg`](../upgrade-toolkit/es_systems_fixes/es_systems_chihiro.cfg), [`es_systems_hikaru.cfg`](../upgrade-toolkit/es_systems_fixes/es_systems_hikaru.cfg), [`es_systems_model2.cfg`](../upgrade-toolkit/es_systems_fixes/es_systems_model2.cfg), and [`es_systems_rawthrills.cfg`](../upgrade-toolkit/es_systems_fixes/es_systems_rawthrills.cfg) (backing up originals first).

### Step 4 — Run the Post-Upgrade Doctor (`post_upgrade_check.py`)

Check everything read-only first, then let it auto-repair any remaining v43 holdovers (`system.services`, `.core=mess`, stale `es_systems.cfg`, CRLF line endings):

```sh
python3 /userdata/system/lgl_v45_patches/post_upgrade_check.py
python3 /userdata/system/lgl_v45_patches/post_upgrade_check.py --fix
```

### Step 5 — Install Lightgun Tags, 19 Playlists & Optional Sinden Recoil Presets

Still inside `lgl-batocera-toolkit`:

```sh
# Install gamesdb.xml gun tags + 19 franchise playlists (safe, never touches es_settings.cfg):
bash tools/install.sh

# Or also merge all 144 LGL Sinden Single/Machine-Gun recoil presets (Sinden guns only):
# bash tools/install.sh --with-recoil-overrides
```

Then reboot cleanly (`reboot`) and enable the custom collections you want under **Start → Game Collection Settings → Custom Game Collections**.

---

## Sinden 2-Player, HOTD Remake & Theme Fixes (v45+)

Several LGL v43/v45 bugs affect **2-player Sinden reliability**, ***The House of the Dead: Remake***, and **custom EmulationStation themes**. Items 1–3 and 5 are audited (and auto-repaired with `--fix`) by [`post_upgrade_check.py`](../upgrade-toolkit/post_upgrade_check.py); per-game `.keys` templates live in [`upgrade-toolkit/keys/`](../upgrade-toolkit/keys/).

1. **Player 2 Sinden dead in RetroArch (`lr-mame` *Point Blank 1*, PSX, FBNeo, etc.):**
   - **Cause:** Some LGL builds ship `/userdata/system/configs/retroarch/config/remaps/common/common.rmp` with `input_libretro_device_p1 = "0"` and `input_libretro_device_p2 = "0"` (`RETRO_DEVICE_NONE`), which wipes out gun/mouse inputs on every RetroArch core without a core-specific `.rmp` override.
   - **Fix:** `post_upgrade_check.py --fix` backs up and removes the poisoned `common.rmp`.

2. **Sinden buttons stop responding intermittently after exiting Wine/arcade games (cursor still tracks):**
   - **Cause:** LGL's `/userdata/system/sinden/border.py` calls `subprocess.Popen('/usr/bin/virtual-sindenlightgun-remap', shell=True)` inside `for gun in guns:` on `gameStop` — spawning two overlapping remaps in parallel on 2-gun setups and racing `evsieve` / `LightgunMono`.
   - **Fix:** `post_upgrade_check.py --fix` replaces it with a single synchronous `subprocess.run(['/usr/bin/virtual-sindenlightgun-remap'], check=False)` + `break`.

3. ***Point Blank X* (`namcoes3`) P2 coin & trigger reliability:**
   - **Cause:** `PointBlankX_BepInEx_DemulShooter_Plugin.ini` listens on a single shared `COIN=53` (`KEY_5`), whereas `_LGL_PLAYER_MAPPING` defaults Gun 2 `BTN_1` to `KEY_6`. Additionally, older `batocera-wine-guns` copies sort `/dev/input/event*` lexicographically (`event10` before `event2`) and suppress triggers near screen edges even on games that lack a DemulShooter reload field (`pbx`, `rha`, `mib`, `pvz`).
   - **Fix:** Copy [`upgrade-toolkit/keys/Point Blank X (demul).wsquashfs.keys`](../upgrade-toolkit/keys/Point%20Blank%20X%20%28demul%29.wsquashfs.keys) into `/userdata/roms/namcoes3/` (maps Gun 2 Rear-Right `1` → `KEY_5`), and run `post_upgrade_check.py --fix` to patch `batocera-wine-guns`. Boot sync in `apply_v45_patches.py` automatically propagates updates from `/userdata/system/rgs/fix/batocera-wine-guns` to `/usr/bin/batocera-wine-guns`.

4. ***The House of the Dead: Remake* (`arcadepc`) dark *"Play to Start"* freeze + Sinden Start/Coin mapping:**
   - **Cause:** Running `The House of the Dead Remake.wsquashfs` under `wine-9.22-amd64` with v45 `ntsync` and AMD RADV stalls Unity 2020.3's Media Foundation `MainMenuMovieController` on a near-black *"Play to Start"* attract screen, and the Arcade Mod expects `KEY_1` / `KEY_2` to start P1 / P2.
   - **Fix:** Switch the game's Wine runner in `/userdata/system/batocera.conf` and copy [`upgrade-toolkit/keys/The House of the Dead Remake.wsquashfs.keys`](../upgrade-toolkit/keys/The%20House%20of%20the%20Dead%20Remake.wsquashfs.keys) into `/userdata/roms/arcadepc/`:
     ```ini
     arcadepc["The House of the Dead Remake.wsquashfs"].wine-runner=wine-proton-10.0-3-amd64
     ```

5. **Custom `/userdata/themes/es-theme-carbon` ignored by EmulationStation:**
   - **Cause:** Batocera's `ThemeData::getThemeSets()` scans `/userdata/themes` *first* and `/usr/share/emulationstation/themes` *second* using `sets[name] = set`, so built-in `es-theme-carbon` silently overwrites a custom folder with the same name.
   - **Fix:** Rename your custom copy (for example `/userdata/themes/es-theme-carbon-lgl`) and select it under **Main Menu → User Interface Settings → Theme Set**.

6. **Optional Sega Model 2 cleanup (if using native v45 Keisho `.zip` ROMs):**
   - If you run Batocera v45's native **Keisho** core with `bel.zip`, `gunblade.zip`, `hotd.zip`, `vcop2.zip`, you can optionally delete the 4 legacy Wine `.wsquashfs` duplicates (`Behind Enemy Lines`, `Gunblade NY`, `The House of The Dead`, `Virtua Cop 2`) and prune their playlist/config entries to avoid duplicate wheel entries. This repo keeps both formats in playlists/recoil presets for stock LGL v43 compatibility.

7. ***Aliens: Extermination* (`globalvr`), Hypseus-Singe 4K Borders & Additional Per-Game / Per-System Fixes:**
   - *Aliens: Extermination* crashes ~20s after TeknoParrot's *"Have Fun!"* (`0x00456DF1`) on every Wine runner because Wine rounds `.text` `SizeOfRawData` (`0x55DB6`) to 512 bytes instead of 4 KB, truncating 505 bytes of the HASP emulator + EEPROM. See [`docs/ALIENS_EXTERMINATION_WINE_FIX.md`](ALIENS_EXTERMINATION_WINE_FIX.md) and the automated GF(2) CRC32-preserving patcher [`tools/fix_aliens_extermination_wine.py`](../tools/fix_aliens_extermination_wine.py).
   - **Hypseus-Singe (`singe`) thin Sinden borders on 4K TVs:** Uncapped `singe` outputs at `3840×2160` with fixed-pixel `-sinden 7` (`28 px` = `0.73%` width). Add `singe.videomode=max-1920x1080` and `singe.controllers.guns.borderssize=big` (`-sinden 9` = `36 px` / `1.88%` width) without changing other systems.
   - For the full collected reference covering Hypseus-Singe borders, *The House of the Dead* series (*Remake*, *Scarlet Dawn*, *HOTD 3*, Model 2 `keisho`), *Point Blank X*, *Crisis Zone* (MAME & PS2), *Super Mario Brutality*, Sega CD (Menacer/Justifiers), SNES (hidden games + recoil), Atari 800 (no XG-1), and system-wide `use_guns=1` / `lightgun_map=true` baselines, see [`docs/GAME_AND_SYSTEM_FIXES.md`](GAME_AND_SYSTEM_FIXES.md).

---

## Optional Quick Tweaks (If Needed on Your LGL Build)

- **NES Duck Hunt keeps launching with an HD pack instead of the original NES sprites:**
  - Switch Duck Hunt to `fceumm` in `batocera.conf`: `nes["Duck Hunt (World).zip"].core=fceumm` (or rename `/userdata/bios/HdPacks` → `/userdata/bios/HdPacks.disabled` if Mesen HD packs interfere).
- **ArcadeDuck (`namco10`, `namco12`, `konamigq`, `konamigv`, `konami573`, `zn1`) & OpenRaven (`Halo: Fireteam Raven.game`):**
  - Check `post_upgrade_check.py` output to verify your `es_systems_*.cfg` and `batocera.conf` emulator/core overrides match Batocera v45's installed cores (`arcadeduck`, `openraven`, `keisho`, `xemu-chihiro`).
- **Wine `.wsquashfs` games missing or running stale `batocera-wine-guns`:**
  - Keep `/userdata/system/rgs/fix/batocera-wine-guns` intact from your LGL build; both [`services/rgs_config`](../upgrade-toolkit/services/rgs_config) and [`apply_v45_patches.py`](../upgrade-toolkit/apply_v45_patches.py) sync it to `/usr/bin/batocera-wine-guns` at boot whenever the file changes.

---

## Future Upgrades (`v45 → v46 → v47+`)

Whenever a newer Batocera build ships:

1. Run your normal Batocera update and reboot.
2. SSH in and run:
   ```sh
   python3 /userdata/system/lgl_v45_patches/post_upgrade_check.py
   ```
3. If upstream Python changes (e.g., `3.14` → `3.15+`), `apply_v45_patches.py` finds the new module dynamically via `entry_points.txt`. If an upstream file changed enough that an anchor no longer matches, that single patch reports `NEEDS_UPDATE` cleanly without crashing other emulators or boot — inspect `/userdata/system/logs/lgl_v45_patches.log` and adapt that anchor (or paste [`prompts/V43_TO_V45_UPGRADE_PROMPT.md`](../prompts/V43_TO_V45_UPGRADE_PROMPT.md) into an AI coding agent).

---

## Logs & Verification Commands

```sh
# Check boot patcher dry-run status
python3 /userdata/system/lgl_v45_patches/apply_v45_patches.py --root / --check

# Read boot patch log & per-game Sinden recoil log
cat /userdata/system/logs/lgl_v45_patches.log
cat /userdata/system/logs/sinden_recoil.log

# Audit Sinden recoil overrides against ROM files on disk
python3 /userdata/system/lgl_v45_patches/sinden_recoil.py audit
```
