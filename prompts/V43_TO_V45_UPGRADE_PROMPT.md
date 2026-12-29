# LGL v43 to Batocera v45 (Butterfly) Clean Upgrade Prompt

Copy and paste this into **Antigravity** (or any AI coding agent) when upgrading an older LGL Batocera build (such as LGL TPN v43) to Batocera v45 / Butterfly without `/boot/overlay` conflicts breaking system updates:

```text
Inspect my Batocera build (/userdata and /boot) and help me migrate cleanly from the legacy LGL v43 setup to Batocera v45 / Butterfly without breaking upgrades via /boot/overlay.

CRITICAL RULES:
- Inspect read-only BEFORE changing any files.
- NEVER run `batocera-save-overlay` and do NOT leave legacy v43 overlay blobs in `/boot/boot/overlay` or `/boot/overlay` before running an upgrade (back them up and remove them so the new Batocera OS image isn't shadowed by stale v43 system files!).
- Keep all custom fixes cleanly inside `/userdata/system/` so every future Batocera upgrade (v45 -> v46 -> ...) leaves `/userdata` intact.

What to check and keep working across the upgrade:
1. Check for legacy v43 upgrade traps:
   - Check `/boot/overlay`, `/boot/boot/overlay`, and `/userdata/system/services/rgs_config`. Older LGL v43 `rgs_config` scripts call `batocera-save-overlay` on boot and copy stale v43 scripts over `/usr/bin/`. Back those up and replace with an upgrade-safe `/userdata/system/services/` boot hook.
2. Dynamic RAM-patching on boot (no hardcoded Python version like `python3.11`/`3.14`):
   - Resolve `batocera_launch` emulator modules dynamically via `dist-info/entry_points.txt` under `/usr/lib/python3.*/site-packages`.
   - Ensure legacy `emulatorlauncher` symlink -> `/usr/bin/batocera-launch` exists if custom `es_systems_*.cfg` files still invoke `emulatorlauncher`.
   - Patch `wine.py` cleanly at boot (rawinput mouse env vars + `batocera-wine-guns` / DemulShooter hook + custom Wine systems like `segarw`, `segare`, `arcadepc`, `typex`, `typex2`, `globalvr`, `konamipc`, `namcoes3`, `segaalls`, `segaer`, `seganu`, `unis`, `adrenaline`).
   - Patch `xemu.py` cleanly at boot so `chihiro` (`.squashfs` AppImage + 128MB/EEPROM/HDD) and `xbox` `usb-xbox-lightgun` continue to work on v45+.
   - Ensure `virtual-sindenlightgun-add` recoil case override applies cleanly at boot if using `machinegun-quiet` / `gun` / `mixed` Sinden recoil presets.
   - Isolate each patch in its own try/except so if a future Batocera version changes one upstream file, it logs `NEEDS_UPDATE` cleanly without crashing other emulators or boot.
3. Audit `es_systems_*.cfg` and `batocera.conf`:
   - Cross-check all custom emulator/core entries (`arcadeduck`, `openraven`, `keisho`, `pcsx2x6`, `wine-tkg`, `xemu-chihiro`, etc.) against the new Batocera build's installed emulators and cores, and report any missing runners, broken symlinks, or deprecated `.core=` overrides before applying fixes.
4. Keep lightgun tags & custom playlists working across upgrades under `/userdata/system/configs/emulationstation/resources/gamesdb.xml` and `/userdata/system/configs/emulationstation/collections/`.
```
