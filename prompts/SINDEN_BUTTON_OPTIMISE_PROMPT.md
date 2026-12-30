# Prompt: Optimise Sinden Button Mappings for Every Game

Paste everything below the line into an AI coding agent (Antigravity / Claude Code / Codex) that can reach your Batocera share (`\\batocera\share` or SSH).

> [!WARNING]
> Unofficial, YMMV. Back up first. The agent must never touch `/boot/overlay`, never run `batocera-save-overlay`, and must only write under `/userdata`.

---

## ROLE
You are tuning Sinden lightgun button mappings on Batocera v45 (LGL build) for **every lightgun game**, so Trigger, Pump/Front-Left, Rear-Left, Rear-Right, Front-Right and D-Pad all do something useful per game. Work in phases. Report a table at the end of each phase. Do not guess: verify every claim from files on disk.

## KNOWN FACTS (verified)
- Sinden appears as a virtual mouse. Codes: Trigger=`BTN_LEFT` (off-screen = `BTN_RIGHT`), Pump/Front-Left=`BTN_RIGHT`, Rear-Left=`BTN_MIDDLE` (Start), Rear-Right=`BTN_1` (Coin/Select), Front-Right=`BTN_2` (Aux), D-Pad=`BTN_5..BTN_8`.
- `BTN_1`..`BTN_8` are invisible to X11/Wine/Windows mouse APIs. They only work where something translates them: `batocera-wine-guns` (Wine/TeknoParrot), `evmapy` `.keys` files, or RetroArch `mbtn` bindings.
- `batocera-wine-guns` maps `BTN_2` to `None` by default, so Front-Right is dead in Wine games unless a per-game `.keys` maps `"2"`.
- Wine games with a shared coin key (e.g. Point Blank X `COIN=KEY_5`) need Gun 2 `"1"` -> `KEY_5` in the per-game `.keys`.
- Per-game keys files: `/userdata/roms/<system>/<exact rom filename>.keys`. System-wide: `/userdata/system/configs/evmapy/<system>.keys`. Shared chords: `/userdata/system/configs/hotkeys.keys`.
- Never remove existing exit chords (`left+right+middle` hold 2s, `1+middle` hold 1.5s). Keep P1/P2 save-state chords P1-only.
- Do NOT add `force_mouse=1`. Do NOT touch `common.rmp` (must not exist), `border.py` (single synchronous remap), or the `es-theme-carbon-lgl` theme.
- Keep all files LF, UTF-8 no BOM, valid JSON.

## PHASE 0 - SAFETY
1. Create `/userdata/system/backups/sinden_buttons_<timestamp>/` and copy: `batocera.conf`, `configs/hotkeys.keys`, `configs/evmapy/`, and every existing `roms/**/*.keys`.
2. Run `python3 /userdata/system/lgl_v45_patches/post_upgrade_check.py` and confirm `retroarch_common_rmp`, `sinden_border`, `wine_guns` are OK. Stop and report if not.

## PHASE 1 - INVENTORY
1. Build the list of lightgun games from `/userdata/system/configs/emulationstation/resources/gamesdb.xml` (490 tagged) intersected with ROMs that actually exist on disk.
2. For each game record: system, exact filename, emulator + core (from `batocera.conf` overrides, else the `es_systems*.cfg` default), players (1/2/4), and category:
   - **A. Wine/TeknoParrot/DemulShooter** (`arcadepc`, `namcoes3`, `rawthrills`, `globalvr`, `typex`, `typex2`, `segarw`, `segare`, `segaalls`, `nesicax`, `konamipc`, `unis`, ...)
   - **B. RetroArch/lr-mame/FBNeo/PSX/Saturn/Dreamcast cores**
   - **C. Standalone** (Flycast, Dolphin/Wii, PCSX2/PS2, RPCS3, Xemu/Chihiro, Model 2/Keisho, Lindbergh, ArcadeDuck, Hypseus/Singe)
3. Output `/userdata/system/logs/sinden_inventory.csv` and summarise counts per category.

## PHASE 2 - DECIDE THE BEST MAP PER GAME
For each game read its config/INI/manual evidence (e.g. DemulShooter plugin `.ini`, MAME `cfg` / `-listxml` input ports, Flycast/Dolphin gun bindings, RetroArch core options) and decide what each physical button should do. Defaults when the game has no such function:

| Button | Default role | Notes |
|---|---|---|
| Trigger | Fire | untouched |
| Pump / Front-Left | Reload / secondary / grenade | `BTN_RIGHT` is shared with off-screen trigger, so only change if the game has a real reload-by-offscreen path |
| Rear-Left | P Start | `KEY_1`..`KEY_4` by player |
| Rear-Right | Coin | player coin key; use the game's REAL coin key (shared vs per-player) |
| Front-Right | Aux: weapon switch / grenade / service / test, whichever the game has | must be mapped explicitly in Wine |
| D-Pad | Menu navigation / weapon select if the game uses arrows; else leave as arrows | do not use Left/Up holds (>=3s) - firmware calibration/recoil cycle |

Rules:
- Games with no reload field (`pbx`, `rha`, `mib`, `pvz`) must keep the trigger at screen edges (already patched in `batocera-wine-guns`).
- Games with a single shared coin key: map P2 coin button to the same key.
- Never map two buttons to the same function unless intentional; never map anything that breaks the exit chords.
- If a game genuinely has nothing for a button, leave it unmapped and say so.

## PHASE 3 - IMPLEMENT
- **A (Wine):** create/update `roms/<system>/<exact filename>.keys` with `actions_player1/2` (gamepad exit via `batocera-wine windows stop`) and `actions_gun1/gun2` (`"middle"`->Start, `"1"`->Coin, `"2"`->Aux, D-Pad `"5".."8"` if needed, exit chord). Follow the format of `upgrade-toolkit/keys/*.keys`. Prefer per-system `evmapy/<system>.keys` only for behaviour truly shared by the whole system.
- **B (RetroArch):** use per-core/per-game remaps (`/userdata/system/configs/retroarch/config/remaps/<core>/...`) or `batocera.conf` `<system>["rom"].retroarch.*`. Set `input_playerN_gun_*_mbtn` where needed (Trigger 1, offscreen 2, start 3, select 4, aux_a 5). Never create a global `common.rmp`.
- **C (Standalone):** use each emulator's own gun config via `batocera.conf` keys or its config file; verify against the generator code in `/usr/lib/python3*/site-packages/batocera_launch*/`.
- Write ONE game at a time, re-validate JSON (`python -m json.tool`), and log each change to `/userdata/system/logs/sinden_button_changes.csv` (game, file, old, new, reason).

## PHASE 4 - VERIFY
1. Re-run `post_upgrade_check.py` (all four Sinden checks `[OK]`).
2. Lint every changed `.keys`: valid JSON, LF only, only known `KEY_*` names, no duplicate triggers, exit chord present.
3. Sample test with `evtest` / `batocera-guns`: confirm every button on both guns emits the expected event on at least one game per category.
4. Produce a final report: games changed, games left untouched (and why), games needing manual in-game testing (list them for me).

## PHASE 5 - DOCUMENT & SHIP (only if I say so)
- Copy generated `.keys` templates into `lgl-batocera-toolkit/upgrade-toolkit/keys/`.
- Update `docs/UPGRADE_GUIDE_V43_TO_V45.md` and `ps5-batocera-guide` troubleshooting.
- Do NOT commit or push without my confirmation.

## HARD LIMITS
- Only write under `/userdata`. Back up before every edit. No deleting ROMs. No changes to `ps5-linux-image` or `ps5-batocera-butterfly-sinden`.
- If a game's behaviour is unknown, mark it "needs manual test" instead of guessing.
- Stop and ask if any step fails twice.
