#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USERDATA_DIR="/userdata"
MERGE_OVERRIDES=0
NO_BACKUP=0

usage() {
  cat <<'EOF'
Usage: install_sinden_recoil.sh [OPTIONS]

Installs the upgrade-safe per-game Sinden Lightgun recoil switcher under
/userdata/system/ (scripts survive Batocera OS upgrades with zero /boot edits).

Built and tested specifically for Sinden Lightguns (LightgunMono).

Options:
  --merge-overrides      Set controllers.guns.recoil=gun and merge all missing
                         LGL machinegun-quiet / off overrides into batocera.conf
  --userdata-dir <path>  Target userdata directory (default: /userdata)
  --no-backup            Do not create batocera.conf.bak.recoil before merging
  -h, --help             Show this help message
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --merge-overrides)
      MERGE_OVERRIDES=1
      shift
      ;;
    --userdata-dir)
      [ "$#" -ge 2 ] || { echo "ERROR: --userdata-dir requires a value" >&2; exit 1; }
      USERDATA_DIR="$2"
      shift 2
      ;;
    --no-backup)
      NO_BACKUP=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

SYS_DIR="${USERDATA_DIR}/system"
DEST_DIR="${SYS_DIR}/sinden_recoil"
HOOK_DIR="${SYS_DIR}/scripts"

[ -d "$SYS_DIR" ] || { echo "ERROR: System directory not found: $SYS_DIR" >&2; exit 1; }

mkdir -p "$DEST_DIR" "$HOOK_DIR"
cp "${SCRIPT_DIR}/sinden_recoil.py" "${DEST_DIR}/sinden_recoil.py"
chmod 0755 "${DEST_DIR}/sinden_recoil.py"

cp "${SCRIPT_DIR}/sinden_recoil.sh" "${HOOK_DIR}/sinden_recoil.sh"
chmod 0755 "${HOOK_DIR}/sinden_recoil.sh"

if [ -f "${SCRIPT_DIR}/sinden_recoil_lgl_overrides.conf" ]; then
  cp "${SCRIPT_DIR}/sinden_recoil_lgl_overrides.conf" "${DEST_DIR}/sinden_recoil_lgl_overrides.conf"
  chmod 0644 "${DEST_DIR}/sinden_recoil_lgl_overrides.conf"
fi

echo "Installed per-game Sinden recoil switcher:"
echo "  Script : ${DEST_DIR}/sinden_recoil.py"
echo "  Hook   : ${HOOK_DIR}/sinden_recoil.sh"

if [ "$MERGE_OVERRIDES" -eq 1 ]; then
  OVR_FILE="${SCRIPT_DIR}/sinden_recoil_lgl_overrides.conf"
  CONF_FILE="${SYS_DIR}/batocera.conf"
  [ -f "$OVR_FILE" ] || { echo "ERROR: Missing overrides file: $OVR_FILE" >&2; exit 1; }
  if [ -f "$CONF_FILE" ] && [ "$NO_BACKUP" -eq 0 ]; then
    cp -p "$CONF_FILE" "${CONF_FILE}.bak.recoil"
    echo "Backed up batocera.conf -> ${CONF_FILE}.bak.recoil"
  fi
  python3 - "$CONF_FILE" "$OVR_FILE" <<'PYEOF'
import sys
from pathlib import Path

conf_path = Path(sys.argv[1])
ovr_path = Path(sys.argv[2])

existing_lines = []
if conf_path.is_file():
    existing_lines = conf_path.read_text(encoding='utf-8', errors='replace').splitlines()

existing_keys = set()
saw_global_recoil = False
new_lines = []
for ln in existing_lines:
    stripped = ln.strip()
    if stripped and not stripped.startswith('#') and '=' in stripped:
        key = stripped.split('=', 1)[0].strip()
        if key == 'controllers.guns.recoil':
            new_lines.append('controllers.guns.recoil=gun')
            saw_global_recoil = True
            existing_keys.add(key)
            continue
        existing_keys.add(key)
    new_lines.append(ln)

ovr_entries = []
for ln in ovr_path.read_text(encoding='utf-8').splitlines():
    s = ln.strip()
    if not s or s.startswith('#') or '=' not in s:
        continue
    k = s.split('=', 1)[0].strip()
    if k == 'controllers.guns.recoil':
        continue
    if k not in existing_keys:
        ovr_entries.append(s)
        existing_keys.add(k)

if not saw_global_recoil:
    if new_lines and new_lines[-1] != '':
        new_lines.append('')
    new_lines.append('controllers.guns.recoil=gun')

if ovr_entries:
    if '# --- Per-game Sinden recoil overrides ---' not in [l.strip() for l in new_lines]:
        if new_lines and new_lines[-1] != '':
            new_lines.append('')
        new_lines.append('# --- Per-game Sinden recoil overrides ---')
    new_lines.extend(ovr_entries)

mode = conf_path.stat().st_mode if conf_path.exists() else 0o600
conf_path.write_text('\n'.join(new_lines) + '\n', encoding='utf-8')
try:
    conf_path.chmod(mode & 0o777)
except OSError:
    pass

print(f"Merged {len(ovr_entries)} new Sinden recoil override(s) into {conf_path} (global controllers.guns.recoil=gun).")
PYEOF
fi

echo ""
echo "Note: On Batocera v44/v45, also ensure /usr/bin/virtual-sindenlightgun-add uses"
echo "single-shot strength 100 / machinegun-quiet auto 40 if you rely on Batocera's UI"
echo "global preset. Per-game switching via sinden_recoil.sh writes LightgunMono directly."
