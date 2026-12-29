# LGL Batocera Lightgun Toolkit

Lightgun franchise playlists, upgrade-safe EmulationStation gun tags (`gamesdb.xml`), a stock-demo cleaner, and copy-paste AI prompts for **LGL Batocera** builds (PC, mini-PC, or PS5 — Batocera v43 through v45 / Butterfly).

Everything installs directly under `/userdata/system/configs/emulationstation/` (`SHARE`), so **no `/boot/overlay` edits are required** and your lightgun tags and playlists survive Batocera OS updates cleanly.

> **Using Batocera on PS5?** See the companion PS5 guide & toolkit here: [Cheese-oOo/ps5-batocera-guide](https://github.com/Cheese-oOo/ps5-batocera-guide).

---

## What's Included

- **`collections/`** — **19 ready-to-use EmulationStation lightgun playlists** (`custom-*.cfg`) spanning MAME, FBNeo, Model 2/3, Naomi, Atomiswave, Chihiro, Lindbergh, Singe, Wii, PS1/PS2, Saturn, Dreamcast, 3DO, NES/SNES/MD/Sega CD, 8-bit home computers, ArcadeDuck, OpenRaven, and TeknoParrot/Wine `.wsquashfs` titles.
- **`resources/gamesdb.xml`** — Extended Batocera EmulationStation database adding lightgun tags (`<gun/>`) for **490 games across 51 system IDs** while keeping all upstream gun calibrations, wheels, trackballs, and spinners intact.
- **`tools/`** — Installers for Windows SMB (`install_windows_smb.ps1`) and Batocera SSH (`install.sh`), a portable Python playlist generator (`generate_playlists.py`) for customized ROM sets, and an optional Batocera stock demo remover (`remove_stock_demos.sh`).
- **`prompts/`** — Copy-paste prompts for Antigravity, Claude Code, Codex, or Cursor to regenerate playlists, fix gun tagging, auto-classify Sinden recoil profiles, or upgrade safely from LGL v43 to v45.

---

## Quick Install

Installing **never** modifies `es_settings.cfg` or overwrites any existing `custom-*.cfg` playlists you already had (like `custom-3players.cfg`, `custom-beatemup.cfg`, etc.).

### Option A: From Windows over SMB (`\\batocera\share`)

With your Batocera machine powered on and connected to the same network, clone or download this repo and run from PowerShell:

```powershell
cd lgl-batocera-toolkit\tools
powershell -ExecutionPolicy Bypass -File .\install_windows_smb.ps1
```

Optional switches:
- `-BatoceraHost <IP>` if `batocera` does not resolve by hostname on your LAN
- `-PlaylistsOnly` or `-TagsOnly` to install just one part
- `-RemoveStockDemos` to also delete Batocera's 28 bundled demo games

Or drag and drop manually over SMB:
- `resources\gamesdb.xml` → `\\batocera\share\system\configs\emulationstation\resources\gamesdb.xml`
- `collections\custom-*.cfg` → `\\batocera\share\system\configs\emulationstation\collections\`

### Option B: Directly on Batocera (SSH / Terminal)

```sh
git clone https://github.com/Cheese-oOo/lgl-batocera-toolkit.git
cd lgl-batocera-toolkit
bash tools/install.sh
```

Optional flags: `--playlists-only`, `--tags-only`, `--remove-stock-demos`, `--no-backup`.

---

## Enabling the Playlists in EmulationStation

1. Restart EmulationStation (**Start → Quit → Restart EmulationStation**) or reboot Batocera.
   *(Note: "Update Games Lists" alone does not reload `gamesdb.xml` or newly added `.cfg` files.)*
2. Press **Start → Game Collection Settings → Custom Game Collections** and check whichever playlists you want displayed.

---

## Included Lightgun Playlists (19)

| Collection File | Display Name | Games |
|---|---|---:|
| [`custom-time-crisis.cfg`](collections/custom-time-crisis.cfg) | Time Crisis | 13 |
| [`custom-house-of-the-dead.cfg`](collections/custom-house-of-the-dead.cfg) | House of the Dead | 17 |
| [`custom-virtua-cop.cfg`](collections/custom-virtua-cop.cfg) | Virtua Cop | 10 |
| [`custom-point-blank.cfg`](collections/custom-point-blank.cfg) | Point Blank | 12 |
| [`custom-lethal-enforcers.cfg`](collections/custom-lethal-enforcers.cfg) | Lethal Enforcers | 9 |
| [`custom-big-buck-hunting.cfg`](collections/custom-big-buck-hunting.cfg) | Big Buck & Hunting | 46 |
| [`custom-operation-wolf.cfg`](collections/custom-operation-wolf.cfg) | Operation Wolf | 12 |
| [`custom-resident-evil.cfg`](collections/custom-resident-evil.cfg) | Resident Evil | 4 |
| [`custom-area-51.cfg`](collections/custom-area-51.cfg) | Area 51 & Maximum Force | 7 |
| [`custom-ghost-squad.cfg`](collections/custom-ghost-squad.cfg) | Ghost Squad | 4 |
| [`custom-gunblade-la-machineguns.cfg`](collections/custom-gunblade-la-machineguns.cfg) | Gunblade NY & L.A. Machineguns | 5 |
| [`custom-jurassic-park.cfg`](collections/custom-jurassic-park.cfg) | Jurassic Park & Dinos | 7 |
| [`custom-aliens-terminator.cfg`](collections/custom-aliens-terminator.cfg) | Aliens & Terminator | 8 |
| [`custom-american-laser-games.cfg`](collections/custom-american-laser-games.cfg) | American Laser Games & FMV | 22 |
| [`custom-zombies-horror.cfg`](collections/custom-zombies-horror.cfg) | Zombies & Horror | 65 |
| [`custom-wild-west.cfg`](collections/custom-wild-west.cfg) | Wild West | 39 |
| [`custom-movies-and-tv.cfg`](collections/custom-movies-and-tv.cfg) | Movies, TV & Anime Tie-Ins | 41 |
| [`custom-shooting-galleries.cfg`](collections/custom-shooting-galleries.cfg) | Shooting Galleries & Mini-Games | 70 |
| [`custom-modern-hd-arcade.cfg`](collections/custom-modern-hd-arcade.cfg) | Modern HD Arcade & PC | 84 |

---

## Why `gamesdb.xml` Matters (and What It Fixes)

Batocera's EmulationStation ignores `gamelist.xml` `<genre>` tags for lightgun icons, the **Lightgun Games** auto-collection, and the `-lightgun` launch flag — all of that comes from `gamesdb.xml` (`MameNames::isLightgun()`). EmulationStation checks `/userdata/system/configs/emulationstation/resources/gamesdb.xml` before the read-only OS file at `/usr/share/emulationstation/resources/gamesdb.xml`.

[`resources/gamesdb.xml`](resources/gamesdb.xml) extends Batocera EmulationStation's upstream `gamesdb.xml` to add:
- **System aliases & upstream fixes:** `segacd` (missing `megacd` alias + *Snatcher*), `msx1` (`msx` alias), `gx4000` (fixes Batocera's `skeeshoot` typo for *Skeet Shoot*), and missing/misnamed `wii`, `psx`, `saturn`, `nes`, `snes`, `mame`, and `rawthrills` entries.
- **17 LGL custom arcade & PC systems:** `adrenaline`, `arcadepc`, `chihiro`, `globalvr`, `konamipc`, `model2` (`.wsquashfs`), `namco3xx`, `namcoes3`, `segaalls`, `segaer`, `seganu`, `segare`, `segarw`, `typex`, `typex2`, `unis`, and `windows`.
- Preserves all upstream Wii gun offsets (`vertical_offset`/`yaw`/`pitch`), `justifier`/`phaser`/`gunstick` types, `wheel`, `trackball`, `spinner`, and `controller` entries untouched.

---

## Regenerating Playlists or Removing Stock Demos

### Regenerate playlists for your own ROM paths

If your LGL build uses different filenames, folders, or extra ROMs, generate matching `.cfg` files directly from your drive:

```sh
# Preview first without writing files
python3 tools/generate_playlists.py --roms-dir /userdata/roms --dry-run

# Write custom-*.cfg files directly into EmulationStation collections
python3 tools/generate_playlists.py
```

On Windows over SMB:

```powershell
python tools\generate_playlists.py --roms-dir \\batocera\share\roms --out-dir \\batocera\share\system\configs\emulationstation\collections
```

### Remove Batocera's 28 bundled stock demos

[`tools/remove_stock_demos.sh`](tools/remove_stock_demos.sh) removes Batocera's default non-lightgun demo games (`colortvgame`, `gba/SpaceTwins`, `mrboom`, `pcengine`, `prboom`, `sdlpop`, `c64/fix_it_felix_64`, `megadrive/Old-Towers`, `nes/2048`, `snes/DonkeyKongClassic`, `pygame/retrotrivia`) while keeping `_info.txt` (so Batocera doesn't re-create them), `pygame/pygun`, `+rgs` config scripts, `odcommander`, and `steam`.

```sh
# Preview what would be removed
bash tools/remove_stock_demos.sh --dry-run

# Remove them
bash tools/remove_stock_demos.sh
```

---

## AI Prompts

All prompts in [`prompts/`](prompts/) work with Antigravity, Claude Code, Codex, or Cursor:

- [`prompts/CUSTOM_PLAYLISTS_PROMPT.md`](prompts/CUSTOM_PLAYLISTS_PROMPT.md) — Generate custom franchise & theme lightgun playlists
- [`prompts/LIGHTGUN_TAGGING_PROMPT.md`](prompts/LIGHTGUN_TAGGING_PROMPT.md) — Audit missing gun tags & build an upgrade-safe `gamesdb.xml` override
- [`prompts/SINDEN_RECOIL_PROMPT.md`](prompts/SINDEN_RECOIL_PROMPT.md) — Mass-classify a ROM set for Sinden single-shot vs. machine-gun recoil *(built and tested for Sinden Lightguns)*
- [`prompts/V43_TO_V45_UPGRADE_PROMPT.md`](prompts/V43_TO_V45_UPGRADE_PROMPT.md) — Upgrade an LGL v43 build to Batocera v45 / Butterfly without `/boot/overlay` breakages

---

## License

MIT — see [`LICENSE`](LICENSE). `resources/gamesdb.xml` extends Batocera EmulationStation's upstream `gamesdb.xml`.
