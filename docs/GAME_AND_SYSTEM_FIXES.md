<p align="center">
  <img src="../assets/fixes-banner.svg" alt="Per-Game &amp; Per-System Lightgun Fixes" width="100%" />
</p>

<p align="center">
  <a href="../README.md">← Toolkit Home</a> ·
  <a href="UPGRADE_GUIDE_V43_TO_V45.md">Upgrade Guide</a> ·
  <strong>Game &amp; System Fixes</strong> ·
  <a href="ALIENS_EXTERMINATION_WINE_FIX.md">Aliens Wine Fix</a> ·
  <a href="../recoil/README.md">Sinden Recoil</a>
</p>

# Per-Game & Per-System Lightgun Fixes (LGL Batocera v43–v45)

A collected reference of game-specific and system-wide fixes verified on an **LGL Batocera v45 (Butterfly)** build with dual Sinden Lightguns — covering *Aliens: Extermination*, Hypseus-Singe 4K borders, *The House of the Dead* series, *Point Blank X*, *Time Crisis: Crisis Zone*, *Super Mario Brutality*, Sega CD, SNES, Atari 800, and global `batocera.conf` baselines.

> [!WARNING]
> **Unofficial & Disclaimer — YMMV (Use at Your Own Risk!)**
>
> **This guide is completely unofficial and is NOT affiliated with, endorsed by, or supported by LGL (Light Gun Lunatics), RGS Team, Batocera.linux, TeknoParrot, or Sinden Lightgun in any way.**
>
> All fixes below live under `/userdata` (never `/boot/overlay`). Back up `/userdata/system/batocera.conf` and any `gamelist.xml` / `.cfg` files before making changes. No copyrighted ROMs, CHDs, BIOS files, or executables are included here.

## Quick Jump — Symptom to Fix

| System / Title | Issue Fixed | Jump To |
|---|---|---|
| **Global VR · *Aliens: Extermination*** | 4K `DxvkError`, ~20s HASP page fault, CRC32 check, `800×600` corner box | [Section 1](#1-aliens-extermination-globalvr--wine-crash-crc32--1080p-viewport) |
| **Hypseus-Singe (`singe`)** | Razor-thin Sinden borders on 4K TVs (`-sinden 7` at `3840×2160`) | [Section 2](#2-hypseus-singe-singe--thin-sinden-borders-on-4k-tvs) |
| ***The House of the Dead* 1 / 3 / SD / Remake** | Unity stall, Start/Coin keys, Xbox AppImage, Keisho core routing | [Section 3](#3-the-house-of-the-dead-series-arcadepc-segaalls-chihiro-model2) |
| ***Point Blank X*** (`namcoes3`) | Shared P1/P2 `KEY_5` coin, `dxvk`, edge trigger detection | [Section 4](#4-point-blank-x-namcoes3) |
| ***Time Crisis: Crisis Zone*** (`mame` / `ps2`) | Booting into Service Mode, dead trigger, slow speed, PS2 shield flicker | [Section 5](#5-time-crisis-crisis-zone-mame--ps2) |
| **Other Arcade / Console Overrides** | *Super Mario Brutality*, *Fruit Ninja FX2*, *Aliens Armageddon*, *TC5*, *Silent Scope* | [Section 6](#6-other-verified-wine--arcade--console-per-game-overrides) |
| **Sega CD (`segacd`)** | Pointer works but buttons/trigger dead (`common.rmp` & Port 2 Menacer/Justifiers) | [Section 7](#7-sega-cd-segacd--unresponsive-guns-port-2-menacer--justifiers) |
| **SNES & MAME `area51mx.zip`** | Unhiding 8 real lightgun ROMs, junk removal, SNES recoil corrections | [Section 8](#8-snes-snes--mame-area51mxzip--hidden-games-junk--recoil) |
| **Atari 800 (`atari800`)** | No XG-1 lightgun support in `libretro/atari800` (use `atari7800`) | [Section 9](#9-atari-800-atari800--no-xg-1-lightgun-support) |
| **RetroArch & Global Gun Baselines** | Explicit `lightgun_map=true`, `use_guns=1`, `Shift+F1` & Sinden menu combo | [Section 10](#10-system-wide-lightgun-baseline--retroarch-menu-shortcuts) |

---

## 1. *Aliens: Extermination* (`globalvr`) — Wine Crash, CRC32 & 1080p Viewport

- **Symptoms:** Immediate `dxvk::DxvkError` at 4K; ~20s crash after TeknoParrot's *"Have Fun!"* (`Unhandled page fault on read access to FFFFFFF1 at address 00456DF1`) on every Wine runner; *"Unsupported CRC"* after naive PE editing; tiny `800×600` bottom-left viewport once booted.
- **Full write-up:** [`docs/ALIENS_EXTERMINATION_WINE_FIX.md`](ALIENS_EXTERMINATION_WINE_FIX.md)
- **Automated patcher:** [`tools/fix_aliens_extermination_wine.py`](../tools/fix_aliens_extermination_wine.py)
- **Settings (`batocera.conf`):**
  ```ini
  globalvr["Aliens Extermination (demul).wsquashfs"].wine-runner=wine-9.22-amd64
  globalvr["Aliens Extermination (demul).wsquashfs"].dxvk=1
  globalvr["Aliens Extermination (demul).wsquashfs"].videomode=max-1920x1080
  ```
- Also sets `CustomResolution=1`, `ResolutionWidth=1920`, `ResolutionHeight=1080` in the writable overlay bottle's `UserProfiles/AliensExtermination.xml`.

---

## 2. Hypseus-Singe (`singe`) — Thin Sinden Borders on 4K TVs

<p align="center">
  <img src="../assets/singe-border-comparison.svg" alt="Hypseus-Singe 4K vs 1080p Sinden Border Comparison" width="100%" />
</p>

- **Symptom:** Sinden white borders are noticeably thinner in Singe laserdisc/HD gun games (*Drug Wars HD*, *Crime Patrol*, *Mad Dog McCree*, etc.) than in RetroArch, MAME, or Wine systems, causing poor border tracking on 4K displays.
- **Root cause (verified in Batocera v45 & Hypseus-Singe v3.0.2 source):**
  1. `singe` has no default `videomode` cap in `batocera.conf`, so on a 4K TV Batocera launches Hypseus-Singe at `3840×2160` (`-x 2880.0 -y 2160`).
  2. Unlike `gun_borders.py` (which sizes borders as `%` of screen width — `2%` = `38 px` at `1080p` for `medium`), Hypseus-Singe converts `-sinden N` into literal fixed pixels (`s = N << 2` in `src/game/singe.cpp`) and draws `s` unscaled pixels on the full SDL render target (`SDL_GetCurrentRenderOutputSize` in Batocera's `008-sinden-border-display.patch`).
  3. Batocera's `hypseus_singe.py` maps `medium` → `-sinden 7` (`28 px`) and `big` → `-sinden 9` (`36 px`). At `3840×2160`, `28 px` is just **`0.73%`** of screen width (`1.30%` of height) — nearly **3× thinner** than Batocera's standard `medium` border (`2.00%`).
- **Fix (`singe`-only in `/userdata/system/batocera.conf`):**
  ```ini
  singe.videomode=max-1920x1080
  singe.controllers.guns.borderssize=big
  ```
- **Why this works cleanly:** In Batocera v45 (`batocera_launch/config/config.py`), `singe.*` keys override global `controllers.*` inside the launcher `ChainMap`. Global `controllers.guns.borderssize=medium` and every other system remain untouched, while HD Singe `.m2v` video (`1440×1080`) scales `1:1` cleanly:

| Configuration | Output Mode | Hypseus Flag | Border Width | % of Screen Width |
|---|---|---|---:|---:|
| **Default (broken on 4K)** | `3840×2160` | `-sinden 7 w` (`medium`) | `28 px` | **`0.73%`** *(too thin)* |
| **1080p cap only** | `1920×1080` | `-sinden 7 w` (`medium`) | `28 px` | `1.46%` |
| **Verified fix (`singe`-only)** | `1920×1080` | `-sinden 9 w` (`big`) | **`36 px`** | **`1.88%`** *(~2.6× thicker, matches standard `2.00%`)* |

---

## 3. *The House of the Dead* Series (`arcadepc`, `segaalls`, `chihiro`, `model2`)

| Game | System | Issue | Fix |
|---|---|---|---|
| ***The House of the Dead: Remake*** | `arcadepc` | Stalls on a dark *"Play to Start"* screen under `wine-9.22-amd64` + v45 `ntsync` (Unity 2020.3 Media Foundation movie controller); Sinden Start/Coin mapping missing | Set `wine-proton-10.0-3-amd64` in `batocera.conf` and copy [`upgrade-toolkit/keys/The House of the Dead Remake.wsquashfs.keys`](../upgrade-toolkit/keys/The%20House%20of%20the%20Dead%20Remake.wsquashfs.keys) to `/userdata/roms/arcadepc/`. |
| ***The House of the Dead: Scarlet Dawn*** | `segaalls` | Resolution / scaling & recoil | Use `1280x720.59.94` + `gamescope=1` (`1280x720` stretch) and `machinegun-quiet`. |
| ***The House of the Dead 3*** | `chihiro` | Custom RGS Chihiro AppImage + Xbox lightgun | Ensure `apply_v45_patches.py` is active (patches `xemu.py` for `.squashfs` + `usb-xbox-lightgun`), plus `use_guns=1`, `xemu_aspect=16x9`, `xemu_render=2`. |
| ***The House of the Dead*** | `model2` | Legacy Wine `.wsquashfs` duplicate vs. native v45 core | Route `model2["hotd.zip"]` to Batocera v45's native `keisho` core (`emulator=keisho`, `core=keisho`). |

```ini
arcadepc["The House of the Dead Remake.wsquashfs"].wine-runner=wine-proton-10.0-3-amd64

segaalls["House of The Dead Scarlet Dawn (demul).wsquashfs"].videomode=1280x720.59.94
segaalls["House of The Dead Scarlet Dawn (demul).wsquashfs"].gamescope=1
segaalls["House of The Dead Scarlet Dawn (demul).wsquashfs"].gamescope_nested_resolution=1280x720
segaalls["House of The Dead Scarlet Dawn (demul).wsquashfs"].gamescope_scaler=stretch
segaalls["House of The Dead Scarlet Dawn (demul).wsquashfs"].sinden_recoil=machinegun-quiet

chihiro["House Of the Dead 3.squashfs"].use_guns=1
chihiro["House Of the Dead 3.squashfs"].xemu_aspect=16x9
chihiro["House Of the Dead 3.squashfs"].xemu_render=2

model2["hotd.zip"].emulator=keisho
model2["hotd.zip"].core=keisho
```

---

## 4. *Point Blank X* (`namcoes3`)

- **Issues:** Shared `COIN=53` (`KEY_5`) ignores Gun 2's default `KEY_6`; `dxvk` issues; older `batocera-wine-guns` sorted `/dev/input/event*` lexicographically and suppressed edge triggers.
- **Fix:** Copy [`upgrade-toolkit/keys/Point Blank X (demul).wsquashfs.keys`](../upgrade-toolkit/keys/Point%20Blank%20X%20%28demul%29.wsquashfs.keys) to `/userdata/roms/namcoes3/`, run `post_upgrade_check.py --fix` to patch `batocera-wine-guns`, and set:
  ```ini
  namcoes3["Point Blank X (demul).wsquashfs"].dxvk=0
  namcoes3["Point Blank X (demul).wsquashfs"].videomode=max-1920x1080
  namcoes3["Point Blank X (demul).wsquashfs"].wine-runner=wine-10.20-staging-tkg-lightgun-amd64
  ```

---

## 5. *Time Crisis: Crisis Zone* (`mame` & `ps2`)

### MAME (`crszone.zip`)
1. **Boots straight into Service Mode:** Remove the `:JVS_SYSTEM` DIP override (`mask="128"`, `value="128"`) from `/userdata/saves/mame/mame/cfg/crszone.cfg` (back it up first).
2. **Dead trigger (pedal still works):** MAME's `offscreenreload` plugin hijacks `P1_BUTTON1` to `GUNCODE_1_BUTTON2`. Rename/remove `/userdata/saves/mame/plugins/offscreenreload/crszone.cfg` and set:
   ```ini
   mame["crszone.zip"].offscreenreload=0
   ```
3. **Slow (~58% speed):** `max-1280x720` can fall back to `3840×2160` on some displays, and `mame_cpu_overclock=150` hurts CPU-bound Namco Super System 23. Set:
   ```ini
   mame["crszone.zip"].videomode=max-1920x1080
   mame["crszone.zip"].mame_cpu_overclock=default
   mame["crszone.zip"].powermode=highperformance
   ```
   And add `/userdata/system/configs/mame/ini/crszone.ini`:
   ```ini
   video opengl
   autoframeskip 1
   frameskip 0
   throttle 1
   waitvsync 0
   ```

### PS2 (`SLUS-20927`, `Time Crisis - Crisis Zone (USA).chd`)
- **Glitchy shield flickering:** Create `/userdata/system/configs/PCSX2/gamesettings/SLUS-20927_C600D73F.ini`:
  ```ini
  [EmuCore/GS]
  UserHacks = true
  UserHacks_align_sprite_X = true
  UserHacks_merge_pp_sprite = true
  ```
- **Note:** On some PCSX2 builds, pressing **`F9` twice** (Vulkan → Software → Vulkan) resets the GS rendering pipeline and clears remaining shield artifacts immediately — locking `Renderer = 13` (Software mode) alone does *not* prevent it.

---

## 6. Other Verified Wine / Arcade / Console Per-Game Overrides

| Game | System | Key `batocera.conf` Overrides |
|---|---|---|
| ***Super Mario Brutality*** | `windows` | `windows["mariobrutal.wsquashfs"].wine-runner=wine-proton-10.0-3-amd64` |
| ***Fruit Ninja FX2*** | `adrenaline` | `dxvk=0`, `wine-runner=wine-10.20-staging-tkg-lightgun-amd64` |
| ***Duck Hunting HD*** | `windows` | `wine-runner=wine-10.20-staging-tkg-lightgun-amd64` |
| ***Aliens Armageddon*** | `rawthrills` | `virtual_desktop=1` |
| ***America's Army*** | `globalvr` | `gamescope=1`, `gamescope_nested_resolution=640x480` |
| ***Target: Terror Gold*** | `rawthrills` | `videomode=640x480.59.94`, `gamescope=0`, `gamescope_output_resolution=640x480`, `gamescope_scaler=stretch` |
| ***Time Crisis 5*** | `namcoes3` | `videomode=1280x720.59.94` |
| ***Friction*** | `arcadepc` | `videomode=max-1920x1080`, `gamescope=1`, `gamescope_nested_resolution=1920x1080`, `gamescope_scaler=stretch`, `wine-runner=wine-9.22-amd64` |
| ***Haunted Museum 2*** | `typex2` | `videomode=max-1280x720`, `gamescope=1`, `gamescope_nested_resolution=1920x1080`, `wine-runner=wine-10.20-staging-tkg-lightgun-amd64` |
| ***Die Hard Trilogy*** | `psx` | `duckstation` + `Vulkan`, `pgxp=true`, `pgxp_depth=true`, `crosshair=1`, `resolution_scale=6` |
| ***Silent Scope Complete*** | `xbox` | `xemu` + `xemu_api=VULKAN`, `xemu_aspect=16x9`, `xemu_use_dsp=true`, `xemu_bootanim=true` |

---

## 7. Sega CD (`segacd`) — Unresponsive Guns (Port 2 Menacer / Justifiers)

- **Cause:** A poisoned `/userdata/system/configs/retroarch/config/remaps/common/common.rmp` forcing `input_libretro_device_p2 = "1"` (gamepad) overrides `batocera.conf`, leaving Port 2 without a lightgun and leaving `input_player1_mouse_index` / `gun_*_mbtn` blank.
- **Fix 1 — `batocera.conf`** (`RETRO_DEVICE_MENACER = 516`, `RETRO_DEVICE_JUSTIFIERS = 772` on Port 2):
  ```ini
  segacd.use_guns=1
  segacd.lightgun_map=true
  segacd.controller2_md=516
  segacd["Lethal Enforcers (USA).chd"].controller2_md=772
  segacd["Lethal Enforcers II - Gun Fighters (USA).chd"].controller2_md=772
  segacd["Snatcher (USA).chd"].controller2_md=772
  ```
- **Fix 2 — Remove `common.rmp`** (via `post_upgrade_check.py --fix`) or add per-game overrides under `Genesis Plus GX`:
  - **Remap** (`/userdata/system/configs/retroarch/config/remaps/Genesis Plus GX/<Game>.rmp`):
    ```ini
    input_libretro_device_p1 = "1"
    input_libretro_device_p2 = "516"
    input_remap_port_p1 = "0"
    input_remap_port_p2 = "1"
    ```
    *(Use `"772"` instead of `"516"` for **Lethal Enforcers**, **Lethal Enforcers II**, and **Snatcher**.)*
  - **Override** (`/userdata/system/configs/retroarch/config/Genesis Plus GX/<Game>.cfg`, adjust `mouse_index` to match your `udev` gun indices from `es_launch_stderr.log`):

<details>
<summary><strong>View full per-game Sega CD RetroArch override (<code>Genesis Plus GX/&lt;Game&gt;.cfg</code>)</strong></summary>

```ini
input_player1_mouse_index = "2"
input_player1_a_mbtn = "1"
input_player1_b_mbtn = "2"
input_player1_start_mbtn = "3"
input_player1_select_mbtn = "4"
input_player1_y_mbtn = "5"
input_player1_up_mbtn = "8"
input_player1_down_mbtn = "9"
input_player1_left_mbtn = "10"
input_player1_right_mbtn = "11"
input_player1_gun_trigger_mbtn = "1"
input_player1_gun_offscreen_shot_mbtn = "2"
input_player1_gun_start_mbtn = "3"
input_player1_gun_select_mbtn = "4"
input_player1_gun_aux_a_mbtn = "5"
input_player1_gun_aux_b_mbtn = "6"
input_player1_gun_aux_c_mbtn = "7"
input_player2_mouse_index = "2"
input_player2_a_mbtn = "1"
input_player2_b_mbtn = "2"
input_player2_start_mbtn = "3"
input_player2_select_mbtn = "4"
input_player2_y_mbtn = "5"
input_player2_up_mbtn = "8"
input_player2_down_mbtn = "9"
input_player2_left_mbtn = "10"
input_player2_right_mbtn = "11"
input_player2_gun_trigger_mbtn = "1"
input_player2_gun_offscreen_shot_mbtn = "2"
input_player2_gun_start_mbtn = "3"
input_player2_gun_select_mbtn = "4"
input_player2_gun_aux_a_mbtn = "5"
input_player2_gun_aux_b_mbtn = "6"
input_player2_gun_aux_c_mbtn = "7"
input_player3_mouse_index = "3"
input_player3_gun_trigger_mbtn = "1"
input_player3_gun_offscreen_shot_mbtn = "2"
input_player3_gun_start_mbtn = "3"
input_player3_gun_select_mbtn = "4"
input_player3_gun_aux_a_mbtn = "5"
```

</details>

---

## 8. SNES (`snes`) & MAME (`area51mx.zip`) — Hidden Games, Junk & Recoil

- **Hidden real lightgun games:** Some LGL `gamelist.xml` files ship with `<hidden>true</hidden>` on **8 real SNES lightgun titles** (*Super Scope 6*, *Tin Star*, *Operation Thunderbolt*, *T2 - The Arcade Game*, *Metal Combat - Falcon's Revenge*, *Bazooka Blitzkrieg*, *Lethal Enforcers*, *M.A.C.S. Basic Rifle Marksmanship*) and on **`mame/area51mx.zip`** (*Area 51 / Maximum Force Duo*). Removing `<hidden>true</hidden>` restores them cleanly (and these entries are now included in [`collections/`](../collections/)).
- **Non-lightgun SNES junk:** Remove `Lemmings 2 - The Tribes (USA).7z`, `Lamborghini American Challenge (USA).7z`, and `Hunt for Red October, The (USA).zip` (removed from `custom-movies-and-tv.cfg` as well).
- **SNES Sinden recoil correction:** *Yoshi's Safari*, *Battle Clash*, and *Metal Combat - Falcon's Revenge* are single-shot / hold-to-charge games — keep them on default **`gun`** (single shot), **not** `machinegun-quiet`. Already updated in [`recoil/sinden_recoil_lgl_overrides.conf`](../recoil/sinden_recoil_lgl_overrides.conf). Only *Bazooka Blitzkrieg*, *Operation Thunderbolt*, *T2 - The Arcade Game*, and *X Zone* stay on `machinegun-quiet`.

---

## 9. Atari 800 (`atari800`) — No XG-1 Lightgun Support

- **Cause:** Batocera only ships `libretro/atari800` for `atari800`, and that core does **not** implement Atari XG-1 lightgun emulation or crosshairs (Batocera's Light Gun wiki marks `atari800` unsupported).
- **Fix:** Hide the 4 `atari800` entries in `/userdata/roms/atari800/gamelist.xml` (`<hidden>true</hidden>` — keeps ROMs on disk) and remove `atari800` from `custom-shooting-galleries.cfg`. Play the working **`atari7800`** versions of *Barnyard Blaster* and *Crossbow* instead.

---

## 10. System-Wide Lightgun Baseline & RetroArch Menu Shortcuts

- **Explicit `lightgun_map=true` (RetroArch systems):**
  ```ini
  3do.lightgun_map=true
  amstradcpc.lightgun_map=true
  atari2600.lightgun_map=true
  atari7800.lightgun_map=true
  c64.lightgun_map=true
  fbneo.lightgun_map=true
  gx4000.lightgun_map=true
  mastersystem.lightgun_map=true
  megadrive.lightgun_map=true
  nes.lightgun_map=true
  saturn.lightgun_map=true
  segacd.lightgun_map=true
  snes.lightgun_map=true
  ```
- **Explicit `use_guns=1` across lightgun systems:** `3do`, `amstradcpc`, `atari2600`, `atari7800`, `atomiswave`, `c64`, `chihiro`, `dreamcast`, `fbneo`, `gx4000`, `lindbergh`, `mame`, `mastersystem`, `megadrive`, `naomi`, `nes`, `ps2`, `ps3`, `psx`, `saturn`, `segacd`, `singe`, `snes`, `wii` (plus custom LGL systems).
- **Amstrad CPC / GX4000:** `cap32_lightgun_input=enabled` and `cap32_lightgun_show=enabled`.
- **Sega Saturn:** `saturn.retroarch.input_player1_start_mbtn=3`, `saturn.retroarch.input_player2_start_mbtn=3`.
- **NES *Duck Hunt*:** `nes["Duck Hunt (World).zip"].core=fceumm` (avoids Mesen HD pack override).
- **Opening the RetroArch Quick Menu:**
  - **Keyboard:** `Shift + F1` *(because `input_enable_hotkey = "shift"` and `input_menu_toggle = "f1"` are both already set in `retroarchcustom.cfg`).*
  - **Sinden Lightgun (`hotkeys.keys`):** Hold **`1` (Rear-Right / Select) + `2` (Front-Right / Aux)** for **0.8s** (`KEY_MENU`).
