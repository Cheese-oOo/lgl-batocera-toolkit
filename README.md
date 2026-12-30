<p align="center">
  <img src="assets/banner.svg" alt="LGL Batocera Lightgun Toolkit - Unofficial Mods" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Batocera-v43–v45_Butterfly-0070D1?style=for-the-badge" alt="Batocera v43-v45 Butterfly" />
  <a href="docs/UPGRADE_GUIDE_V43_TO_V45.md"><img src="https://img.shields.io/badge/Upgrade_Guide-v43_to_v45-1E293B?style=for-the-badge&amp;logo=linux&amp;logoColor=white" alt="Upgrade Guide v43 to v45" /></a>
  <a href="docs/GAME_AND_SYSTEM_FIXES.md"><img src="https://img.shields.io/badge/Game_%26_Border_Fixes-Singe_%C2%B7_Aliens_%C2%B7_HOTD-EF4444?style=for-the-badge" alt="Game and Border Fixes" /></a>
  <img src="https://img.shields.io/badge/Lightgun_Tags-490_Games-16A34A?style=for-the-badge" alt="490 Tagged Lightgun Games" />
  <img src="https://img.shields.io/badge/Playlists-19_Franchises-7C3AED?style=for-the-badge" alt="19 Franchise Playlists" />
  <a href="recoil/README.md"><img src="https://img.shields.io/badge/Sinden_Recoil-144_Presets-F59E0B?style=for-the-badge" alt="Sinden Recoil 144 Presets" /></a>
  <a href="https://github.com/Cheese-oOo/ps5-batocera-guide"><img src="https://img.shields.io/badge/Companion-PS5_Batocera_Guide-0EA5E9?style=for-the-badge" alt="Companion PS5 Guide" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="docs/UPGRADE_GUIDE_V43_TO_V45.md">Upgrade Guide</a> ·
  <a href="docs/GAME_AND_SYSTEM_FIXES.md">Game &amp; Border Fixes</a> ·
  <a href="docs/ALIENS_EXTERMINATION_WINE_FIX.md">Aliens Wine Fix</a> ·
  <a href="#quick-install">Quick Install</a> ·
  <a href="#included-lightgun-playlists-19">19 Playlists</a> ·
  <a href="#-per-game-sinden-single-shot--machine-gun-recoil-optional">Sinden Recoil</a> ·
  <a href="#ai-prompts-prompts">AI Prompts</a>
</p>

An **unofficial** community toolkit of **19 lightgun franchise playlists**, **upgrade-safe EmulationStation gun tags (`gamesdb.xml`)**, **LGL v43 → Batocera v45 (Butterfly) boot compatibility fixes**, **per-game & 4K Sinden border fixes**, **automatic per-game Sinden Single-Shot / Machine-Gun recoil switching**, a **stock demo cleaner**, and **5 copy-paste AI agent prompts** for **LGL Batocera** builds (x86_64 PC, mini-PC, or PS5).

> [!WARNING]
> **Unofficial & Disclaimer — YMMV (Use at Your Own Risk!)**
>
> **This repository is completely unofficial and is NOT affiliated with, endorsed by, or supported by LGL (Light Gun Lunatics), RGS Team, Batocera.linux, or Sinden Lightgun in any way — it simply builds on their work.**
>
> Everything here was built and tested on my own LGL Batocera v45 build, ROM filenames, and Sinden Lightguns — **Your Mileage May Vary (YMMV)**. Different LGL packs, custom ROM renames, other lightgun brands, themes, and future bleeding-edge Batocera Butterfly dev builds can behave differently.
>
> Many scripts here edit configs (`batocera.conf`, `gamesdb.xml`), patch boot/system launch files in RAM, or delete bundled demo ROMs (`remove_stock_demos.sh`). **Always back up anything important and run `--dry-run` / `--check` before modifying your drive — if you delete the wrong folder or cock it up, that's on you, not me!** See the full [Credits & Disclaimer](#credits--disclaimer) below.

---

## Choose Your Starting Point

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🔄 <a href="docs/UPGRADE_GUIDE_V43_TO_V45.md">v43 → v45 Butterfly Upgrade</a></h3>
      Migrate an older LGL v43 image onto Batocera v45 / Butterfly cleanly using RAM boot patches under <code>/userdata/system/</code> (Python <code>3.14+</code>, Wine, Chihiro, Keisho, OpenRaven, 2P Sinden stability) with zero <code>/boot/overlay</code> edits.
    </td>
    <td width="50%" valign="top">
      <h3>🧩 <a href="docs/GAME_AND_SYSTEM_FIXES.md">Game &amp; 4K Border Fixes</a></h3>
      Per-game and per-system reference covering <strong>Hypseus-Singe thin 4K Sinden borders</strong>, <em>Aliens: Extermination</em>, <em>HOTD</em> 1/3/SD/Remake, <em>Point Blank X</em>, <em>Crisis Zone</em>, Sega CD, SNES, Atari 800, and gun baselines.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🏷️ <a href="resources/gamesdb.xml">490 Gun Tags (<code>gamesdb.xml</code>)</a></h3>
      Upgrade-safe EmulationStation metadata extension fixing <code>MameNames::isLightgun()</code> across <code>51</code> system IDs (17 custom LGL arcade/PC systems + Sega CD, MSX, GX4000, MAME, console fixes).
    </td>
    <td width="50%" valign="top">
      <h3>📁 <a href="#included-lightgun-playlists-19">19 Franchise Playlists</a></h3>
      Curated EmulationStation <code>custom-*.cfg</code> collections (<code>480</code> entries / <code>356</code> unique ROMs) spanning arcade, console, FMV, and TeknoParrot/Wine titles — plus a portable generator for custom ROM names.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🎯 <a href="recoil/README.md">Per-Game Sinden Recoil (144)</a></h3>
      Automatic EmulationStation <code>gameStart</code> / <code>gameStop</code> switcher toggling Single Shot vs. Machine Gun (<code>machinegun-quiet</code>) vs. Off across <code>144</code> verified LGL presets. <em>(Sinden Lightguns only.)</em>
    </td>
    <td width="50%" valign="top">
      <h3>🤖 <a href="#ai-prompts-prompts">5 AI Agent Prompts</a></h3>
      Ready-to-paste workflows for Antigravity, Claude Code, Codex, or Cursor: playlist builder, <code>gamesdb.xml</code> tagger, per-game recoil classifier, v43→v45 upgrade helper, and full Sinden button optimizer.
    </td>
  </tr>
</table>

> [!NOTE]
> **Tested & Verified Reference Build:** Batocera `45-dev / Butterfly` with an LGL lightgun library (`490` visible lightgun ROMs tagged across `51` system IDs in `gamesdb.xml`, `19` custom playlists totaling `480` entries across `356` unique ROMs, `144` verified per-game Sinden recoil presets, *Aliens: Extermination* Wine PE/CRC32 + `1080p` fix, Hypseus-Singe 4K border scaling fix, zero `/boot/overlay` edits, and `es_settings.cfg` + pre-existing non-lightgun collections left untouched). Running on a PlayStation 5? See the companion guide [`Cheese-oOo/ps5-batocera-guide`](https://github.com/Cheese-oOo/ps5-batocera-guide).

---

## Latest Spotlight: Game, Border & System Fixes

Full configurations and verification notes live in [**`docs/GAME_AND_SYSTEM_FIXES.md`**](docs/GAME_AND_SYSTEM_FIXES.md) and [**`docs/ALIENS_EXTERMINATION_WINE_FIX.md`**](docs/ALIENS_EXTERMINATION_WINE_FIX.md):

| Title / System | Issue Fixed | Summary of Fix | Guide Link |
|---|---|---|---|
| **Hypseus-Singe (`singe`)** | Razor-thin Sinden borders on 4K TVs (`28 px` = `0.73%` width) | Cap `singe.videomode=max-1920x1080` + `singe.controllers.guns.borderssize=big` (`-sinden 9` = `36 px` / `1.88%` width, ~2.6× thicker; global `medium` untouched) | [Singe 4K Border Fix](docs/GAME_AND_SYSTEM_FIXES.md#2-hypseus-singe-singe--thin-sinden-borders-on-4k-tvs) |
| ***Aliens: Extermination*** (`globalvr`) | 4K `DxvkError`, ~20s HASP page fault (`0x00456DF1`), TeknoParrot *"Unsupported CRC"*, `800×600` corner box | Automated overlay patcher expands `.text` to `0x56000` with `4` GF(2) CRC32 compensation bytes (`0x562a7a18` preserved) + `1920×1080` profile (`wine-9.22-amd64` + `dxvk=1`) | [Wine PE & CRC32 Deep-Dive](docs/ALIENS_EXTERMINATION_WINE_FIX.md) · [`fix_aliens_extermination_wine.py`](tools/fix_aliens_extermination_wine.py) |
| ***The House of the Dead* Series** | Unity dark *"Play to Start"* stall (*Remake*), scaling (*Scarlet Dawn*), Chihiro `.squashfs`, Model 2 core | `wine-proton-10.0-3-amd64` + Start/Coin `.keys`, `1280×720` `gamescope` + `machinegun-quiet`, `xemu.py` AppImage patch, `keisho` core for `hotd.zip` | [HOTD Series Fixes](docs/GAME_AND_SYSTEM_FIXES.md#3-the-house-of-the-dead-series-arcadepc-segaalls-chihiro-model2) |
| ***Point Blank X*** (`namcoes3`) | Shared `KEY_5` coin ignores Gun 2; `dxvk` & edge triggers | Shared `KEY_5` `.keys` map + `post_upgrade_check.py --fix` `batocera-wine-guns` patch + `dxvk=0` (`wine-10.20-staging-tkg-lightgun-amd64`) | [Point Blank X Fix](docs/GAME_AND_SYSTEM_FIXES.md#4-point-blank-x-namcoes3) |
| ***Time Crisis: Crisis Zone*** | MAME Service Mode loop, dead trigger, slow speed; PS2 shield flicker | Clear `:JVS_SYSTEM` DIP, disable `offscreenreload`, set `max-1920x1080` + `autoframeskip 1`; PCSX2 `UserHacks` (`F9` twice resets GS pipeline) | [Crisis Zone Fixes](docs/GAME_AND_SYSTEM_FIXES.md#5-time-crisis-crisis-zone-mame--ps2) |
| **Sega CD (`segacd`)** | Pointer moves, trigger & buttons completely dead | Remove poisoned `common.rmp`, set Port 2 `controller2_md=516` / `772`, add per-game `Genesis Plus GX` `.rmp` + `.cfg` `mbtn` maps | [Sega CD Fix](docs/GAME_AND_SYSTEM_FIXES.md#7-sega-cd-segacd--unresponsive-guns-port-2-menacer--justifiers) |
| **SNES & Atari 800** | Hidden real SNES gun games; junk ROMs; wrong SNES recoil; broken `atari800` guns | Unhide 8 real SNES gun games + `mame/area51mx.zip`; fix *Yoshi's Safari*/*Battle Clash*/*Metal Combat* back to single-shot (`gun`); hide `atari800` (use `atari7800`) | [SNES & Atari 800](docs/GAME_AND_SYSTEM_FIXES.md#8-snes-snes--mame-area51mxzip--hidden-games-junk--recoil) |

---

## Three Golden Rules

> [!IMPORTANT]
> 1. **Upgrade-Safe `/userdata` Only — Never Run `batocera-save-overlay`:** Leaving old v43 `/boot/overlay` snapshots behind breaks Batocera v44/v45/v46 upgrades. Every tool here lives inside `/userdata/system/` — upgrade compatibility runs in RAM cleanly on boot (`custom_service` + `apply_v45_patches.py`), and `resources/gamesdb.xml` overrides stock ES metadata automatically from `/userdata`.
> 2. **Restart EmulationStation to See Tags & Playlists:** Running *"Update Games Lists"* alone does **not** reload `gamesdb.xml` or newly added collection `.cfg` files. Restart ES (**Start → Quit → Restart EmulationStation**) or reboot.
> 3. **Do Not Edit `es_settings.cfg` While ES Is Running:** EmulationStation overwrites `es_settings.cfg` on exit, so the installers never touch it and never overwrite pre-existing `custom-*.cfg` collections (`custom-3players.cfg`, `custom-beatemup.cfg`, etc.). Toggle new playlists inside the ES menu after restarting.

---

## Architecture at a Glance

```mermaid
flowchart TD
    classDef data fill:#1E293B,stroke:#60A5FA,color:#F8FAFC,stroke-width:1.5px;
    classDef es fill:#172554,stroke:#38BDF8,color:#F8FAFC,stroke-width:1.5px;
    classDef recoil fill:#2E1065,stroke:#F59E0B,color:#FEF3C7,stroke-width:1.5px;
    classDef upgrade fill:#0F172A,stroke:#34D399,color:#F8FAFC,stroke-width:1.5px;

    subgraph SHARE["/userdata (Persists Cleanly Across All Batocera Upgrades)"]
        ROMS["/userdata/roms/*<br/>(LGL Arcade, Console, PC &amp; SquashFS ROMs)"]:::data
        GDB["/userdata/system/configs/emulationstation/resources/gamesdb.xml<br/>(490 Lightgun Tags across 51 System IDs)"]:::es
        COLL["/userdata/system/configs/emulationstation/collections/custom-*.cfg<br/>(19 Franchise &amp; Theme Playlists)"]:::es
        RECOIL["/userdata/system/scripts/sinden_recoil.sh<br/>(144 Per-Game Single / Machine-Gun Presets)"]:::recoil
        PATCH["/userdata/system/lgl_v45_patches/apply_v45_patches.py<br/>(Python 3.14+ RAM Patcher via custom_service)"]:::upgrade
    end

    ROMS -->|"Matched by MameNames::isLightgun()"| GDB
    GDB -->|"Gun Icons · Auto Lightgun Collection · -lightgun"| COLL
    ROMS -->|"gameStart / gameStop hook"| RECOIL
    PATCH -.->|"Fixes wine.py · xemu.py · emulatorlauncher · sinden recoil at boot"| RECOIL
```

---

## LGL v43 → v45 (Butterfly) Upgrade Guide & Fixes

Batocera v44/v45 changed to Python `3.14`, replaced `emulatorlauncher` with `batocera-launch`, rewrote `wine.py` and `xemu.py`, and added **OpenRaven**, **Keisho**, **ArcadeDuck**, and **xemu-chihiro**. Installing an old LGL v43 overlay on top crashes boot or breaks Wine `.wsquashfs` and Chihiro lightgun support.

Everything needed to migrate cleanly is documented in [**`docs/UPGRADE_GUIDE_V43_TO_V45.md`**](docs/UPGRADE_GUIDE_V43_TO_V45.md) and automated in [`upgrade-toolkit/`](upgrade-toolkit/):

| Fix Component | File | What It Repairs Without `/boot/overlay` |
|---|---|---|
| **RAM Boot Patcher** | [`upgrade-toolkit/apply_v45_patches.py`](upgrade-toolkit/apply_v45_patches.py) | Resolves `python3.*` dynamically via `entry_points.txt`; patches `wine.py` (rawinput + `batocera-wine-guns`/DemulShooter), `xemu.py` (Chihiro `.squashfs` + `usb-xbox-lightgun`), `/usr/bin/emulatorlauncher` symlink, `virtual-sindenlightgun-add` recoil case handling, and `/usr/bin/batocera-wine-guns` sync in RAM on every boot. |
| **Post-Upgrade Doctor** | [`upgrade-toolkit/post_upgrade_check.py`](upgrade-toolkit/post_upgrade_check.py) | Audits `/boot/overlay`, `rgs_config`, `custom_service`, `es_systems*.cfg`, deprecated `.core=mess` overrides, `batocera.conf` cores/emulators, `.sinden_recoil` ROM filenames, 2P Sinden stability (`common.rmp`, `border.py` remap race, `batocera-wine-guns`), and shadowed `es-theme-carbon` (`--fix` auto-backs up & repairs; `--scan-new` finds uncategorized ROMs). |
| **Game Pad2Key Fixes** | [`upgrade-toolkit/keys/`](upgrade-toolkit/keys/) | Drop-in `.keys` configs for *Point Blank X* (Gun 2 shared `KEY_5` coin) and *The House of the Dead: Remake* (P1/P2 Start & Coin — pair with `wine-proton-10.0-3-amd64`). |
| **Safe Services** | [`upgrade-toolkit/services/`](upgrade-toolkit/services/) | Replaces v43's `batocera-save-overlay`-calling `rgs_config` cleanly and hooks `apply_v45_patches.py` into `custom_service`. |
| **Hybrid v45 ES Configs** | [`upgrade-toolkit/es_systems_fixes/`](upgrade-toolkit/es_systems_fixes/) | Keeps **OpenRaven** (`rawthrills`), **Keisho** (`model2`), **xemu-chihiro** (`chihiro`), and `hikaru` working alongside LGL `.wsquashfs`/`.squashfs` games. |
| **One-Command Installer** | [`upgrade-toolkit/install_upgrade_toolkit.sh`](upgrade-toolkit/install_upgrade_toolkit.sh) | Installs everything under `/userdata/system/lgl_v45_patches/`, validates syntax, applies boot patches live, and runs the doctor (`--with-es-fixes` optional). |

---

## Quick Install

Installing **never** modifies `es_settings.cfg` or overwrites any existing `custom-*.cfg` collections you already had.

### Option A: From Windows over SMB (`\\batocera\share`)

With Batocera powered on and reachable on your network, clone or download this repository and run from PowerShell:

```powershell
cd lgl-batocera-toolkit\tools
powershell -ExecutionPolicy Bypass -File .\install_windows_smb.ps1
```

Optional switches:
- `-BatoceraHost <IP>` — if `batocera` does not resolve by hostname on your LAN
- `-PlaylistsOnly` or `-TagsOnly` — install only playlists or only `gamesdb.xml`
- `-WithRecoil` — also install per-game Sinden recoil scripts *(Sinden Lightguns only; run `chmod +x` over SSH if SMB omits execute bits)*
- `-MergeRecoilOverrides` — implies `-WithRecoil` + sets `controllers.guns.recoil=gun` and merges all `144` LGL presets into `batocera.conf` (creates `.bak.recoil`)
- `-RemoveStockDemos` — also deletes Batocera's `28` bundled stock demo games

Or copy manually over SMB:
- `resources\gamesdb.xml` → `\\batocera\share\system\configs\emulationstation\resources\gamesdb.xml`
- `collections\custom-*.cfg` → `\\batocera\share\system\configs\emulationstation\collections\`

### Option B: Directly on Batocera (SSH / Terminal)

```sh
git clone https://github.com/Cheese-oOo/lgl-batocera-toolkit.git
cd lgl-batocera-toolkit

# Install gamesdb.xml tags + all 19 playlists:
bash tools/install.sh
```

Useful flags:
- `--with-recoil` / `--with-recoil-overrides` — install Sinden per-game recoil switcher (+ optionally merge the `144` LGL presets into `batocera.conf`)
- `--remove-stock-demos` — remove Batocera's `28` bundled stock demos
- `--playlists-only`, `--tags-only`, `--no-backup`

### Enabling the Playlists in EmulationStation

1. Restart EmulationStation (**Start → Quit → Restart EmulationStation**) or reboot.
2. Press **Start → Game Collection Settings → Custom Game Collections** and enable whichever playlists you want displayed on the main menu.

---

## Included Lightgun Playlists (19)

All paths use Batocera's `./roms/<system>/<file>` format across MAME, FBNeo, Model 2/3, Naomi, Atomiswave, Chihiro, Lindbergh, Singe, Wii, PS1/PS2, Saturn, Dreamcast, 3DO, NES/SNES/MD/Sega CD, 8-bit computers, ArcadeDuck, OpenRaven, and TeknoParrot/Wine `.wsquashfs` games — covering **Time Crisis**, **House of the Dead**, **Virtua Cop**, **Point Blank**, **Lethal Enforcers**, **Big Buck & Hunting**, **American Laser Games**, **Resident Evil**, **Modern HD Arcade**, and themed collections.

<details>
<summary><strong>Browse all 19 included playlists (480 entries across 356 unique ROMs)</strong></summary>

| Collection File | Playlist Name | Games |
|---|---|---:|
| [`collections/custom-time-crisis.cfg`](collections/custom-time-crisis.cfg) | Time Crisis | 13 |
| [`collections/custom-house-of-the-dead.cfg`](collections/custom-house-of-the-dead.cfg) | House of the Dead | 17 |
| [`collections/custom-virtua-cop.cfg`](collections/custom-virtua-cop.cfg) | Virtua Cop | 10 |
| [`collections/custom-point-blank.cfg`](collections/custom-point-blank.cfg) | Point Blank | 12 |
| [`collections/custom-lethal-enforcers.cfg`](collections/custom-lethal-enforcers.cfg) | Lethal Enforcers | 10 |
| [`collections/custom-big-buck-hunting.cfg`](collections/custom-big-buck-hunting.cfg) | Big Buck & Hunting | 46 |
| [`collections/custom-operation-wolf.cfg`](collections/custom-operation-wolf.cfg) | Operation Wolf | 13 |
| [`collections/custom-resident-evil.cfg`](collections/custom-resident-evil.cfg) | Resident Evil | 4 |
| [`collections/custom-area-51.cfg`](collections/custom-area-51.cfg) | Area 51 & Maximum Force | 8 |
| [`collections/custom-ghost-squad.cfg`](collections/custom-ghost-squad.cfg) | Ghost Squad | 4 |
| [`collections/custom-gunblade-la-machineguns.cfg`](collections/custom-gunblade-la-machineguns.cfg) | Gunblade NY & L.A. Machineguns | 5 |
| [`collections/custom-jurassic-park.cfg`](collections/custom-jurassic-park.cfg) | Jurassic Park & Dinos | 6 |
| [`collections/custom-aliens-terminator.cfg`](collections/custom-aliens-terminator.cfg) | Aliens & Terminator | 9 |
| [`collections/custom-american-laser-games.cfg`](collections/custom-american-laser-games.cfg) | American Laser Games & FMV | 22 |
| [`collections/custom-zombies-horror.cfg`](collections/custom-zombies-horror.cfg) | Zombies & Horror | 65 |
| [`collections/custom-wild-west.cfg`](collections/custom-wild-west.cfg) | Wild West | 40 |
| [`collections/custom-movies-and-tv.cfg`](collections/custom-movies-and-tv.cfg) | Movies, TV & Anime Tie-Ins | 40 |
| [`collections/custom-shooting-galleries.cfg`](collections/custom-shooting-galleries.cfg) | Shooting Galleries & Mini-Games | 72 |
| [`collections/custom-modern-hd-arcade.cfg`](collections/custom-modern-hd-arcade.cfg) | Modern HD Arcade & PC | 84 |

</details>

---

## Why `gamesdb.xml` Matters (and What It Fixes)

Batocera's EmulationStation ignores `gamelist.xml` `<genre>` tags for gun icons, the **Lightgun Games** auto-collection, and passing `-lightgun` to `batocera-launch` — all of it comes from `MameNames::isLightgun()` backed by `gamesdb.xml`. EmulationStation automatically loads `/userdata/system/configs/emulationstation/resources/gamesdb.xml` ahead of `/usr/share/emulationstation/resources/gamesdb.xml`.

[`resources/gamesdb.xml`](resources/gamesdb.xml) extends Batocera EmulationStation's upstream database to fix:
- **LGL system aliases & upstream typos:** `segacd` (`megacd` alias + *Snatcher*), `msx1` (`msx` alias), `gx4000` (fixes Batocera's `skeeshoot` typo for *Skeet Shoot*), plus missing/misnamed entries in `mame`, `nes`, `snes`, `psx`, `saturn`, `wii`, and `rawthrills`.
- **17 custom LGL arcade & PC systems:** `adrenaline`, `arcadepc`, `chihiro`, `globalvr`, `konamipc`, `model2` (`.wsquashfs`), `namco3xx`, `namcoes3`, `segaalls`, `segaer`, `seganu`, `segare`, `segarw`, `typex`, `typex2`, `unis`, and `windows`.
- Preserves all upstream Wii gun calibrations (`vertical_offset`/`yaw`/`pitch`), `justifier`/`phaser`/`gunstick` types, `wheel`, `trackball`, `spinner`, and `controller` definitions intact.

---

## 🎯 Per-Game Sinden Single-Shot / Machine-Gun Recoil (Optional)

> [!TIP]
> **Built & Tested for Sinden Lightguns Only:** [`recoil/`](recoil/) automates Batocera's EmulationStation `gameStart` / `gameStop` hook via `LightgunMono` XML configs so single-shot shooters kick once at full strength (`100`) while full-auto machine-gun cabinets pulse cleanly (`40`, `1ms` delay) — no holding D-Pad Up between every game! Unknown if adaptable to other gun brands (GUN4IR, Retro Shooter, OpenFIRE, etc.). See [**`recoil/README.md`**](recoil/README.md) for full details.

| Mode Key | Recoil Behavior | Ideal For |
|---|---|---|
| `gun` *(global default)* | True single shot (`100` strength, `TriggerRecoilNormalOrRepeat=0`) | *Time Crisis*, *Point Blank*, *Duck Hunt*, *HOTD 1–3*, *Virtua Cop*, *Yoshi's Safari*, *Battle Clash* |
| `machinegun-quiet` | Rapid full-auto pulses (`100` first kick / `40` auto, `1ms` start delay) | *Operation Wolf*, *Alien 3*, *Terminator 2*, *Ghost Squad*, *HOTD 4*, *Let's Go Jungle*, *Aliens Armageddon* |
| `mixed` | Hard single (`100`) on tap, quiet auto (`40`) if held after `25ms` | Hybrid tap/hold shooters |
| `gun-quiet` / `machinegun` / `off` | Quiet single (`40`) / Max full-auto (`100`) / Disabled (`0`) | Quiet play / Heavy auto / Non-gun titles (*Fruit Ninja FX2*) |

- Includes [`recoil/sinden_recoil_lgl_overrides.conf`](recoil/sinden_recoil_lgl_overrides.conf) with **144 pre-classified LGL overrides** (`batocera.conf` syntax) and [`recoil/install_sinden_recoil.sh`](recoil/install_sinden_recoil.sh) (`--merge-overrides` safely backs up `batocera.conf` and appends only missing keys).

---

## Customizing & Stock Demo Cleanup

### Regenerate playlists for customized ROM paths

```sh
# Preview without writing files
python3 tools/generate_playlists.py --roms-dir /userdata/roms --dry-run

# Write matching custom-*.cfg files directly into EmulationStation
python3 tools/generate_playlists.py
```

### Remove Batocera's 28 bundled stock demos

> [!TIP]
> Always run `--dry-run` first so you can review exact file paths before deleting anything.

[`tools/remove_stock_demos.sh`](tools/remove_stock_demos.sh) removes Batocera's bundled non-lightgun demos (`colortvgame`, `gba/SpaceTwins`, `mrboom`, `pcengine`, `prboom`, `sdlpop`, `c64/fix_it_felix_64`, `megadrive/Old-Towers`, `nes/2048`, `snes/DonkeyKongClassic`, `pygame/retrotrivia`) while keeping empty system `_info.txt` files (so Batocera doesn't re-create them), `pygame/pygun`, `+rgs` scripts, `odcommander`, and `steam`.

```sh
bash tools/remove_stock_demos.sh --dry-run
bash tools/remove_stock_demos.sh
```

---

## AI Prompts (`prompts/`)

Copy-paste ready prompts for **Antigravity**, **Claude Code**, **Codex**, or **Cursor**:

| Prompt | What It Does |
|---|---|
| [`prompts/CUSTOM_PLAYLISTS_PROMPT.md`](prompts/CUSTOM_PLAYLISTS_PROMPT.md) | Scans your ROMs + `gamelist.xml` across all systems and builds custom franchise/theme `.cfg` playlists with a preview step first. |
| [`prompts/LIGHTGUN_TAGGING_PROMPT.md`](prompts/LIGHTGUN_TAGGING_PROMPT.md) | Audits untagged lightgun games using Batocera EmulationStation's exact C++ `MameNames::isLightgun()` rules and generates `/userdata/.../resources/gamesdb.xml`. |
| [`prompts/SINDEN_RECOIL_PROMPT.md`](prompts/SINDEN_RECOIL_PROMPT.md) | Scans your entire ROM set to classify Single Shot vs. Machine Gun vs. Off per-game Sinden recoil overrides *(built for Sinden Lightguns)*. |
| [`prompts/SINDEN_BUTTON_OPTIMISE_PROMPT.md`](prompts/SINDEN_BUTTON_OPTIMISE_PROMPT.md) | Audits and optimizes Trigger, Pump, Start, Coin, Aux (`BTN_2`), and D-Pad button mappings per game across Wine/DemulShooter, RetroArch, and standalone emulators. |
| [`prompts/V43_TO_V45_UPGRADE_PROMPT.md`](prompts/V43_TO_V45_UPGRADE_PROMPT.md) | Guides an AI agent through upgrading an LGL v43 build to Batocera v45 / Butterfly using `/userdata` RAM boot patches without `/boot/overlay`. |

---

## Repository Layout

| Path | Purpose |
|---|---|
| [`assets/`](assets/) | Custom hero banner (`banner.svg`), section banners (`fixes-banner.svg`, `upgrade-banner.svg`, `recoil-banner.svg`), and technical SVG diagrams (`singe-border-comparison.svg`, `aliens-pe-diagram.svg`) |
| [`collections/`](collections/) | `19` curated EmulationStation `custom-*.cfg` lightgun playlists (`480` entries / `356` unique ROMs) |
| [`resources/gamesdb.xml`](resources/gamesdb.xml) | Extended EmulationStation metadata database (`490` lightgun tags across `51` system IDs) |
| [`upgrade-toolkit/`](upgrade-toolkit/) | LGL v43 → v45/Butterfly RAM boot patcher, post-upgrade doctor, safe services & hybrid ES configs |
| [`docs/UPGRADE_GUIDE_V43_TO_V45.md`](docs/UPGRADE_GUIDE_V43_TO_V45.md) | Step-by-step upgrade runbook and breakdown of all v43 → v45 fixes |
| [`docs/GAME_AND_SYSTEM_FIXES.md`](docs/GAME_AND_SYSTEM_FIXES.md) | Per-game & per-system fix reference (Hypseus-Singe 4K borders, *HOTD* series, *Aliens*, *Crisis Zone*, *Point Blank X*, Sega CD, SNES, Atari 800) |
| [`docs/ALIENS_EXTERMINATION_WINE_FIX.md`](docs/ALIENS_EXTERMINATION_WINE_FIX.md) | Deep-dive write-up for *Aliens: Extermination* Wine PE truncation, GF(2) CRC32 compensation & 1080p fix |
| [`recoil/`](recoil/) | Per-game Sinden Single-Shot / Machine-Gun recoil switcher (`144` LGL presets + CLI + installer) |
| [`tools/`](tools/) | SMB & SSH installers, portable Python playlist generator (`generate_playlists.py`), `fix_aliens_extermination_wine.py`, demo cleaner |
| [`prompts/`](prompts/) | `5` copy-paste prompts for AI coding agents |

---

## Credits & Disclaimer

- **Underlying Community Builds & Upstream Software:** Full credit goes to **LGL (Light Gun Lunatics)** and **RGS Team** for the original curated lightgun builds and scripts, [**Batocera.linux**](https://batocera.org/) for the OS, EmulationStation, and upstream `gamesdb.xml`, and [**Sinden Lightgun**](https://sindenlightgun.com/) for `LightgunMono`.
- **Companion PS5 Project:** Running Batocera Butterfly (v45) on PlayStation 5? See [`Cheese-oOo/ps5-batocera-guide`](https://github.com/Cheese-oOo/ps5-batocera-guide).

> [!WARNING]
> **Full Disclaimer (Unofficial / YMMV / No Warranty):**
> - **Unofficial & Not Affiliated:** This project is **unofficial** and is **not affiliated with, endorsed by, or connected to LGL (Light Gun Lunatics), RGS Team, Batocera.linux, or Sinden Lightgun in any way** — it simply builds on top of their work for personal convenience and sharing with the community.
> - **No Copyrighted Content:** This repository contains **documentation, configuration files, XML metadata overrides, playlist text lists, shell/Python/PowerShell scripts, and AI prompts only** — no copyrighted ROMs, CHDs, BIOS files, console keys, game dumps, or Batocera disk images are hosted here.
> - **Destructive / Config-Modifying Tools:** `remove_stock_demos.sh` / `-RemoveStockDemos` **permanently delete** the targeted bundled demo ROMs and media directories, and `post_upgrade_check.py --fix` / `--merge-overrides` modify `/userdata` configs (and remove stale `/boot/overlay` blobs after backing them up). Always back up your drive and run `--dry-run` / `--check` first.
> - **Sinden Recoil Hardware Scope:** The recoil switcher and overrides in `recoil/` and `prompts/SINDEN_RECOIL_PROMPT.md` were built and tested exclusively for **Sinden Lightguns** — I do not know if they work or can be adapted for other lightgun brands.
> - Provided strictly **"AS IS"**, without warranty of any kind. **Your Mileage May Vary (YMMV)** across different LGL packs, ROM naming conventions, themes, and future Batocera builds — if something breaks or you delete the wrong file, you take full responsibility. Licensed under the [MIT License](LICENSE).
