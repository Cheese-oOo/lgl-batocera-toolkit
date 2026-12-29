#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

PLAYLISTS_ONLY=0
TAGS_ONLY=0
REMOVE_DEMOS=0
WITH_RECOIL=0
WITH_RECOIL_OVERRIDES=0
NO_BACKUP=0
USERDATA_DIR="/userdata"

usage() {
  cat <<'EOF'
Usage: install.sh [OPTIONS]

Installs LGL Batocera lightgun tags (gamesdb.xml override) and 19 franchise
playlists into /userdata/system/configs/emulationstation/ safely without
touching /boot/overlay, es_settings.cfg, or pre-existing custom collections.

Options:
  --playlists-only         Only install the 19 custom-*.cfg playlist files
  --tags-only              Only install resources/gamesdb.xml lightgun tags
  --with-recoil            Also install Sinden per-game recoil switcher (Sinden guns only)
  --with-recoil-overrides  Also merge 147 LGL Sinden recoil presets into batocera.conf
  --remove-stock-demos     Also remove Batocera's 28 bundled stock demos
  --no-backup              Do not create .bak files before overwriting
  --userdata-dir <path>    Target userdata directory (default: /userdata)
  -h, --help               Show this help message
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --playlists-only)
      PLAYLISTS_ONLY=1
      shift
      ;;
    --tags-only)
      TAGS_ONLY=1
      shift
      ;;
    --with-recoil)
      WITH_RECOIL=1
      shift
      ;;
    --with-recoil-overrides)
      WITH_RECOIL=1
      WITH_RECOIL_OVERRIDES=1
      shift
      ;;
    --remove-stock-demos)
      REMOVE_DEMOS=1
      shift
      ;;
    --no-backup)
      NO_BACKUP=1
      shift
      ;;
    --userdata-dir)
      [ "$#" -ge 2 ] || { echo "ERROR: --userdata-dir requires a value" >&2; exit 1; }
      USERDATA_DIR="$2"
      shift 2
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

if [ "$PLAYLISTS_ONLY" -eq 1 ] && [ "$TAGS_ONLY" -eq 1 ]; then
  echo "ERROR: --playlists-only and --tags-only cannot be used together." >&2
  exit 1
fi

ES_CFG_DIR="${USERDATA_DIR}/system/configs/emulationstation"
if [ ! -d "$ES_CFG_DIR" ]; then
  echo "ERROR: EmulationStation config directory not found: $ES_CFG_DIR" >&2
  exit 1
fi

if [ "$PLAYLISTS_ONLY" -eq 0 ]; then
  SRC_GDB="${REPO_ROOT}/resources/gamesdb.xml"
  DST_RES_DIR="${ES_CFG_DIR}/resources"
  DST_GDB="${DST_RES_DIR}/gamesdb.xml"
  [ -f "$SRC_GDB" ] || { echo "ERROR: Missing $SRC_GDB" >&2; exit 1; }
  mkdir -p "$DST_RES_DIR"
  if [ -f "$DST_GDB" ] && [ "$NO_BACKUP" -eq 0 ]; then
    cp -p "$DST_GDB" "${DST_GDB}.bak"
    echo "Backed up existing gamesdb.xml -> ${DST_GDB}.bak"
  fi
  cp "$SRC_GDB" "$DST_GDB"
  echo "Installed lightgun tags -> $DST_GDB"
fi

if [ "$TAGS_ONLY" -eq 0 ]; then
  DST_COLL_DIR="${ES_CFG_DIR}/collections"
  mkdir -p "$DST_COLL_DIR"
  count=0
  for src_cfg in "${REPO_ROOT}/collections"/custom-*.cfg; do
    [ -f "$src_cfg" ] || continue
    cp "$src_cfg" "${DST_COLL_DIR}/$(basename "$src_cfg")"
    count=$((count + 1))
  done
  echo "Installed $count custom lightgun playlist(s) -> $DST_COLL_DIR"
fi

if [ "$REMOVE_DEMOS" -eq 1 ]; then
  bash "${SCRIPT_DIR}/remove_stock_demos.sh" --userdata-dir "$USERDATA_DIR"
fi

if [ "$WITH_RECOIL" -eq 1 ]; then
  recoil_args=(--userdata-dir "$USERDATA_DIR")
  [ "$WITH_RECOIL_OVERRIDES" -eq 1 ] && recoil_args+=(--merge-overrides)
  [ "$NO_BACKUP" -eq 1 ] && recoil_args+=(--no-backup)
  bash "${REPO_ROOT}/recoil/install_sinden_recoil.sh" "${recoil_args[@]}"
fi

cat <<'EOF'

Next steps on Batocera:
  1. Restart EmulationStation (Start -> Quit -> Restart EmulationStation) or reboot.
     ("Update Games Lists" alone does not reload gamesdb.xml or new collection files.)
  2. To show the playlists on your main menu, open:
     Start -> Game Collection Settings -> Custom Game Collections
     and toggle the collections you want enabled.
EOF
