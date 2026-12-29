# EmulationStation Lightgun Tagging Prompt (`gamesdb.xml`)

Copy and paste this into **Antigravity** (or any AI coding agent) pointed at your Batocera build when custom LGL systems or renamed `.wsquashfs` / `.squashfs` / console ROMs are missing their gun icon or missing from the automatic **Lightgun Games** collection:

```text
Audit all lightgun ROMs across my Batocera installation (/userdata/roms or \\batocera\share\roms) and fix any missing EmulationStation lightgun tags cleanly and upgrade-safely on /userdata.

Important facts about how Batocera EmulationStation actually checks lightgun games:
- Batocera EmulationStation does NOT use gamelist.xml <genre> for gun icons, the LIGHTGUN filter, the automatic "lightgun" collection, or passing `-lightgun` to batocera-launch.
- Instead, FileData::isLightGunGame() calls MameNames::isLightgun(stem, systemName, isArcade), which loads :/arcaderoms.xml and :/gamesdb.xml via ResourceManager.
- ResourceManager resolves :/gamesdb.xml from `/userdata/system/configs/emulationstation/resources/gamesdb.xml` BEFORE `/usr/share/emulationstation/resources/gamesdb.xml`, so placing our extended database in `/userdata` is 100% upgrade-safe and requires zero changes to `/boot/overlay`!
- Matching rules in MameNames.cpp:
  1. Never add a second `<system id="foo">` if `foo` already exists in `gamesdb.xml` (each `<system>` block overwrites the earlier map entry). Edit inside the existing `<system>` block or add aliases like `<system id="megacd,segacd">`.
  2. When a system has `arcade` in its `<platform>` tag in `es_systems*.cfg` (such as custom LGL systems like `segarw`, `segare`, `arcadepc`, `globalvr`, `rawthrills`, `konamipc`, `typex`, `typex2`, `namco3xx`, `namcoes3`, `chihiro`, `adrenaline`, `unis`, `segaalls`, `segaer`, `seganu`, `model2`, etc.), ES checks exact filename stem in `mArcadeRoms` first (`<system id="arcade">`), and ONLY falls back to `mNonArcadeGunGames[systemName]` when that stem is not in `arcaderoms.xml` / `<system id="arcade">`.
  3. For non-arcade lookups (`matchesGameType`), `getIndexedName(stem)` strips parenthesized `(...)` and bracketed `[...]` tags and keeps only lowercase alphanumeric `[a-z0-9]`. It does an exact lookup if the system's ID exists in `allGames`, or a substring match otherwise. `<game id="default">` is ignored by MameNames.cpp.

What I want you to do:
1. Inspect read-only first:
   - Read stock `/usr/share/emulationstation/resources/gamesdb.xml` and `es_systems*.cfg` (under `/userdata/system/configs/emulationstation/` and `/usr/share/emulationstation/es_systems.cfg`).
   - Scan every non-hidden ROM across `/userdata/roms/` (skipping non-lightgun utility/demo folders and BIOS/device zips) and report which games are currently recognized vs. missing.
2. Wait for my approval (or apply if I confirmed) and write `/userdata/system/configs/emulationstation/resources/gamesdb.xml`:
   - Start from the complete stock `gamesdb.xml` so every existing `<gun ...>` calibration (Wii yaw/pitch/offset, Justifier, Phaser, Gunstick), `<wheel>`, `<trackball>`, `<spinner>`, and `<controller>` entry is 100% preserved.
   - Add missing aliases (`segacd`, `msx1`), fix upstream typos (e.g. `gx4000` `skeetshoot`), add missing `<game id="..."><gun/></game>` entries under `arcade`/`nes`/`snes`/`psx`/`saturn`/`wii`/`rawthrills`, and add `<system>` blocks for all custom LGL arcade & PC systems.
   - Write UTF-8 (no BOM), LF line endings, and verify with strict XML parsing + a dry-run check of every visible lightgun ROM against the exact `MameNames::isLightgun()` logic.
3. Do NOT run `batocera-save-overlay` or write to `/boot/overlay`. Remind me to restart EmulationStation (Start -> Quit -> Restart EmulationStation) so the new gun icons and Lightgun collection load.
```
