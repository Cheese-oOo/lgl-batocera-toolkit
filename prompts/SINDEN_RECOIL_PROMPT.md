# Per-Game Sinden Recoil Auto-Classification Prompt

> **Hardware note:** This setup is built and tested specifically for **Sinden Lightguns** (`LightgunMono` + `virtual-sindenlightgun-add`). It relies on Sinden's XML configuration keys, so it is unknown whether the same approach can be adapted for other recoil gun brands (GUN4IR, Retro Shooter, OpenFIRE, etc.).

Copy and paste this into **Antigravity** (or any AI coding agent) pointed at your Batocera `SHARE` partition to classify Single Shot vs. Machine Gun vs. Off across every game in your library:

```text
I want you to inspect my Batocera lightgun ROM collection (/userdata/roms or \\batocera\share\roms) and set up automatic per-game Sinden Lightgun recoil switching (Single Shot vs. Machine Gun vs. Off) cleanly inside /userdata/system/.

Note: This is for Sinden Lightguns (I don't know if it works with other gun brands).

What I want you to do:
1. Inspect read-only first:
   - Check `/userdata/system/batocera.conf`, `/userdata/system/scripts/`, and scan EVERY ROM folder under `/userdata/roms/` (including MAME, FBNeo, Model 2/3, Naomi, Atomiswave, Hikaru, Lindbergh, Chihiro, Singe, Wii, PS1, PS2, Saturn, Dreamcast, 3DO, NES, SNES, Genesis, Sega CD, Master System, Atari, C64, Amstrad CPC, MSX, Konami GV/573/GQ, Namco 10/12/2x6/3xx/ES3, Raw Thrills, Global VR, Arcade PC, Type X/X2, UNIS, Sega RingEdge/RingWide/Nu/ALLS/Europa-R, Windows).
2. Keep things upgrade-safe inside `/userdata/system/`:
   - NEVER run `batocera-save-overlay` or write custom scripts to `/boot/overlay`.
   - Use an EmulationStation `gameStart` / `gameStop` hook script in `/userdata/system/scripts/` that reads per-game `<system>["<exact_filename>"].sinden_recoil=<mode>` overrides from `/userdata/system/batocera.conf` (defaulting to global `controllers.guns.recoil=gun` on single-shot games and restoring default on game exit).
   - Mode values:
     * `gun` (default): True single shot at full strength (`100`, repeat off, `150ms` delay) — no override line needed for normal single-shot games.
     * `machinegun-quiet`: Full-auto rapid pulses at comfortable solenoid strength (`40`, repeat on, `1ms` delay) — use for full-auto machine-gun lightgun cabinets & console auto-fire shooters.
     * `off`: Disabled (`EnableRecoil=0`) — use for non-gun titles like Fruit Ninja FX2.
   - Note: Also check the stock `virtual-sindenlightgun-add` recoil case handling on Batocera v44/v45 (e.g. via a RAM patch at boot cleanly from `/userdata/system/`) so `machinegun-quiet`, `gun`, and `mixed` apply exact single-shot vs. repeat-pulse strength cleanly. (Full reference implementation lives in `sinden-extras/recoil/` of `https://github.com/Cheese-oOo/ps5-batocera-guide`.)
3. Classify my entire ROM set and show me a grouped review table BEFORE editing `batocera.conf`:
   - List every game you plan to mark `machinegun-quiet` or `off`, using the EXACT filename on disk (`system["exact_filename"].sinden_recoil=machinegun-quiet`).
   - Wait for my confirmation before writing `batocera.conf`.
4. After writing:
   - Back up `/userdata/system/batocera.conf` first (`cp -p`), keep LF line endings and permissions clean, and run an audit verifying 100% of `.sinden_recoil=` entries in `batocera.conf` match an actual ROM file on disk with zero typos or missing entries.
```
