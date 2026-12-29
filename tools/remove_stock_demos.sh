#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
USERDATA_DIR="/userdata"

usage() {
  cat <<'EOF'
Usage: remove_stock_demos.sh [--dry-run] [--userdata-dir /userdata]

Removes Batocera's 28 bundled non-lightgun demo games while keeping:
  - Empty system folders + _info.txt (so Batocera does not recreate demos)
  - All real lightgun games (including pygame/pygun)
  - +rgs scripts, odcommander, and steam
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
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

ROMS_DIR="${USERDATA_DIR}/roms"
if [ ! -d "$ROMS_DIR" ]; then
  echo "ERROR: ROMs directory not found: $ROMS_DIR" >&2
  exit 1
fi

remove_path() {
  local target="$1"
  if [ -e "$target" ] || [ -L "$target" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "[DRY-RUN] Would remove: $target"
    else
      rm -rf -- "$target"
      echo "Removed: $target"
    fi
  fi
}

# 1. Single bundled demos inside lightgun systems (leave all lightgun ROMs & gamelists intact)
SINGLE_DEMOS=(
  "c64/fix_it_felix_64.d64"
  "megadrive/Old-Towers.bin"
  "nes/2048 (tsone).nes"
  "snes/DonkeyKongClassic (Shiru).smc"
  "pygame/retrotrivia"
)

for rel in "${SINGLE_DEMOS[@]}"; do
  remove_path "${ROMS_DIR}/${rel}"
done

# 2. Clear demo-only systems while keeping folder + _info.txt
DEMO_SYSTEMS=(
  "colortvgame"
  "gba"
  "mrboom"
  "pcengine"
  "prboom"
  "sdlpop"
)

for sys in "${DEMO_SYSTEMS[@]}"; do
  sys_dir="${ROMS_DIR}/${sys}"
  [ -d "$sys_dir" ] || continue
  while IFS= read -r -d '' entry; do
    base="$(basename "$entry")"
    [ "$base" = "_info.txt" ] && continue
    remove_path "$entry"
  done < <(find "$sys_dir" -mindepth 1 -maxdepth 1 -print0)
done

if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry-run complete. No files were deleted."
else
  echo "Done removing bundled Batocera stock demos."
  echo "Restart EmulationStation (Start -> Quit -> Restart EmulationStation) to refresh your systems list."
fi
