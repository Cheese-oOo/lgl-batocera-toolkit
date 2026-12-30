<p align="center">
  <a href="../README.md">← Toolkit Home</a> ·
  <a href="UPGRADE_GUIDE_V43_TO_V45.md">Upgrade Guide</a> ·
  <a href="GAME_AND_SYSTEM_FIXES.md">Game &amp; System Fixes</a> ·
  <strong>Aliens Wine Fix</strong> ·
  <a href="../recoil/README.md">Sinden Recoil</a>
</p>

# Aliens: Extermination (`globalvr`) — Wine PE Truncation, CRC32 & 1080p Fix

> [!WARNING]
> **Unofficial & Disclaimer — YMMV (No Copyrighted Files Included)**
>
> **This guide and script are unofficial and are NOT affiliated with, endorsed by, or supported by LGL (Light Gun Lunatics), RGS Team, Batocera.linux, TeknoParrot, or Sinden Lightgun in any way.**
>
> No game executables, ROMs, CHDs, or `.wsquashfs` archives are hosted here. [`tools/fix_aliens_extermination_wine.py`](../tools/fix_aliens_extermination_wine.py) never modifies your read-only `.wsquashfs` — it only writes reversible overlay files inside `/userdata/system/wine-bottles/`. Back up first and run `--dry-run` before writing.

---

## Symptoms

Running the LGL `Aliens Extermination (demul).wsquashfs` build under Wine on Batocera (`v43–v45` / x86_64 PC or PS5) hits **three separate failures** in sequence:

1. **Immediate 4K launch crash** *(~4s, before TeknoParrot starts)*:
   ```text
   terminate called after throwing an instance of 'dxvk::DxvkError'
   ```
2. **Crash ~20s after TeknoParrot's *"Have Fun!"*** *(every Wine runner: `ge-custom`, `wine-proton-10.0-3-amd64`, `wine-9.22-amd64`)*:
   ```text
   wine: Unhandled page fault on read access to FFFFFFF1 at address 00456DF1 (thread 0214)
   ```
   *(If you naively patch the PE `.text` section header to fix this, TeknoParrot immediately rejects the exe with: **`Unsupported CRC — please use a supported version of the game`**.)*
3. **Tiny `800×600` bottom-left viewport** once it boots on a 1080p/4K TV (white Sinden border surrounding a small corner window).

---

## Root Cause (All 3 Bugs)

<p align="center">
  <img src="../assets/aliens-pe-diagram.svg" alt="Aliens: Extermination Wine PE Truncation and GF(2) CRC32 Fix Diagram" width="100%" />
</p>

### 1. Wine 512-byte vs. Windows 4 KB PE `.text` rounding
Inside `drive_c/game/Aliens Extermination/DATA/aliens dehasped.exe` (`89,698,304` bytes, `MD5 9ed286aafe474a16c07f7d62b5c06ecb`, `CRC32 0x562a7a18`):

- The HASP dongle emulator shellcode and EEPROM block (`"ALIENS1.0CTRYUS CAB1..."`) are appended at file offsets **`0x56DB6–0x56FFF`** (VMA **`0x00456DB6–0x00456FFF`**).
- `OptionalHeader.SizeOfCode` (`0x114`) is already `0x56000` and `CheckSum` (`0x150`) is `0x0`, **but** the `.text` section header (`0x1F0`) still says:
  - `VirtualSize` (`0x1F8`) = `0x55DB6`
  - `SizeOfRawData` (`0x200`) = `0x55DB6`
- **Windows** rounds `SizeOfRawData` up to `FileAlignment` (`0x1000` → **`0x56000`**), so the entire HASP emulator loads into memory.
- **Wine** (`dlls/ntdll/unix/virtual.c`) rounds `SizeOfRawData` only to 512-byte sectors (`0x55E00`), leaving **505 non-zero bytes** at `0x00456E00–0x00456FFF` zeroed out — crashing in the HASP handler at `0x00456DF1` ~20s into boot regardless of Wine runner.

### 2. TeknoParrot `GetCRC32` rejection & GF(2) CRC32 compensation
Updating `.text` `VirtualSize` (`0x1F8`) and `SizeOfRawData` (`0x200`) from `0x55DB6` → `0x56000` fixes the Wine crash, but TeknoParrot validates the executable's IEEE 802.3 CRC32 and stops with *"Unsupported CRC"*.

The last PE section header (`.mackt`) ends at `0x2B7`, and `0x2B8–0xFFF` is unused zero header padding ignored by both Windows and Wine. Solving 4 compensation bytes over GF(2) and writing them at **`0x2B8–0x2BB`** restores the **exact original CRC32 state** for every range ending at or past `0x2BC`:

| Field / Check | Original (`aliens dehasped.exe`) | Patched Overlay |
|---|---|---|
| `.text VirtualSize` (`0x1F8`) | `0x00055DB6` | `0x00056000` |
| `.text SizeOfRawData` (`0x200`) | `0x00055DB6` | `0x00056000` |
| Padding bytes (`0x2B8–0x2BB`) | `00 00 00 00` | `35 52 64 62` (`0x62645235` LE) |
| `CRC32[0..0x2BC]` | `0x1bcaf3b7` | `0x1bcaf3b7` |
| `CRC32[0..0x400]` | `0x1f45b596` | `0x1f45b596` |
| `CRC32[0..0x1000]` | `0x3c710ad9` | `0x3c710ad9` |
| `CRC32[full file]` | `0x562a7a18` | `0x562a7a18` |

*(If your copy of `aliens dehasped.exe` has a different header layout or checksum, [`tools/fix_aliens_extermination_wine.py`](../tools/fix_aliens_extermination_wine.py) computes the exact compensation bytes dynamically for your file.)*

### 3. 4K `DxvkError` & `800×600` corner viewport
- `globalvr` had no `videomode` cap in `batocera.conf`, so it launched at `3840×2160` and tripped `dxvk::DxvkError`. Capping `videomode=max-1920x1080` with `dxvk=1` and `wine-runner=wine-9.22-amd64` resolves it cleanly.
- The bundled `UserProfiles/AliensExtermination.xml` defaults to `CustomResolution=0` (`800×600`). Enabling `CustomResolution=1` at `1920×1080` in the writable bottle overlay scales the game properly to fill the screen.

---

## Automated Fix (Recommended)

[`tools/fix_aliens_extermination_wine.py`](../tools/fix_aliens_extermination_wine.py) uses only the Python 3 standard library (`unsquashfs` on Linux or `7z` on Windows). It extracts the two files from the `.wsquashfs` read-only, applies all patches, verifies every CRC32 slice + EOF, and writes cleanly into the writable `.wine` bottle overlay.

### Option A: Directly on Batocera (SSH / Terminal)

```sh
# 1. Dry run first (no files written)
python3 tools/fix_aliens_extermination_wine.py --share /userdata --update-batocera-conf --dry-run

# 2. Apply overlay patch + batocera.conf settings
python3 tools/fix_aliens_extermination_wine.py --share /userdata --update-batocera-conf
```

*(Requires `unsquashfs` from `squashfs-tools` or `7z` on `PATH`.)*

### Option B: From Windows over SMB (`\\batocera\share`, requires 7-Zip)

```powershell
# 1. Dry run first
python tools\fix_aliens_extermination_wine.py --share \\batocera\share --update-batocera-conf --dry-run

# 2. Apply overlay patch + batocera.conf settings
python tools\fix_aliens_extermination_wine.py --share \\batocera\share --update-batocera-conf
```

### Option C: Patch a standalone `aliens dehasped.exe`

```sh
python3 tools/fix_aliens_extermination_wine.py --exe "path/to/aliens dehasped.exe" --dry-run
python3 tools/fix_aliens_extermination_wine.py --exe "path/to/aliens dehasped.exe"
```

---

## Overlay Paths & Easy Rollback

The script only creates/updates these files (your `roms/globalvr/Aliens Extermination (demul).wsquashfs` is never touched):

- `<share>/system/wine-bottles/globalvr/wine-9.22-amd64/Aliens Extermination (demul).wsquashfs.wine/drive_c/game/Aliens Extermination/DATA/aliens dehasped.exe`
- `<share>/system/wine-bottles/globalvr/wine-9.22-amd64/Aliens Extermination (demul).wsquashfs.wine/drive_c/teknoparrot/UserProfiles/AliensExtermination.xml`
- `<share>/system/batocera.conf` *(only with `--update-batocera-conf`; backup saved as `batocera.conf.bak.aliens_fix`)*

```ini
globalvr["Aliens Extermination (demul).wsquashfs"].wine-runner=wine-9.22-amd64
globalvr["Aliens Extermination (demul).wsquashfs"].dxvk=1
globalvr["Aliens Extermination (demul).wsquashfs"].videomode=max-1920x1080
```

To roll back completely, delete those two files inside the `.wine` bottle folder (and restore `batocera.conf.bak.aliens_fix` if desired).
