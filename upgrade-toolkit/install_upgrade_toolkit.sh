#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SHARE="/userdata"
RUN_CHECK=1
WITH_ES_FIXES=0

usage() {
  cat <<'EOF'
Usage: install_upgrade_toolkit.sh [OPTIONS]

Installs the LGL v43 -> v45/Butterfly upgrade-safe boot compatibility toolkit
to /userdata/system/lgl_v45_patches/ and /userdata/system/services/ (zero
/boot/overlay edits).

Options:
  --share <path>     Target SHARE/userdata path (default: /userdata)
  --with-es-fixes    Also install hybrid v45 es_systems_*.cfg fixes
                     (chihiro, hikaru, model2, rawthrills)
  --no-check         Skip running apply_v45_patches.py / post_upgrade_check.py
  -h, --help         Show this help message
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --share)
      SHARE="${2:?Missing path for --share}"
      shift 2
      ;;
    --with-es-fixes)
      WITH_ES_FIXES=1
      shift
      ;;
    --no-check)
      RUN_CHECK=0
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [ ! -d "${SHARE}/system" ]; then
  echo "ERROR: ${SHARE}/system does not exist. Check --share mount path." >&2
  exit 1
fi

TS="$(date +%Y%m%d_%H%M%S)"
BACKUP_DIR="${SHARE}/system/backups/upgrade_toolkit_${TS}"
PATCH_DIR="${SHARE}/system/lgl_v45_patches"
TPL_DIR="${PATCH_DIR}/templates"
SCRIPTS_DIR="${SHARE}/system/scripts"
SERVICES_DIR="${SHARE}/system/services"
ES_DIR="${SHARE}/system/configs/emulationstation"

mkdir -p "${BACKUP_DIR}" "${PATCH_DIR}" "${TPL_DIR}" "${SCRIPTS_DIR}" "${SERVICES_DIR}"

backup_if_exists() {
  local f="$1"
  if [ -f "${f}" ]; then
    cp -p "${f}" "${BACKUP_DIR}/$(basename "${f}").bak"
  fi
}

install_lf() {
  local src="$1"
  local dst="$2"
  local mode="${3:-0755}"
  if [ ! -f "${src}" ]; then
    echo "ERROR: Missing source file: ${src}" >&2
    exit 1
  fi
  tr -d '\r' < "${src}" > "${dst}.tmp"
  chmod "${mode}" "${dst}.tmp"
  mv -f "${dst}.tmp" "${dst}"
}

echo "=== Installing LGL v45 Upgrade Toolkit -> ${SHARE} ==="
echo "Backups (if replacing existing files): ${BACKUP_DIR}"

for existing in \
  "${PATCH_DIR}/apply_v45_patches.py" \
  "${PATCH_DIR}/sinden_recoil.py" \
  "${PATCH_DIR}/post_upgrade_check.py" \
  "${SCRIPTS_DIR}/sinden_recoil.sh" \
  "${SERVICES_DIR}/rgs_config" \
  "${SERVICES_DIR}/custom_service"
do
  backup_if_exists "${existing}"
done

install_lf "${SCRIPT_DIR}/apply_v45_patches.py" "${PATCH_DIR}/apply_v45_patches.py" 0755
install_lf "${SCRIPT_DIR}/post_upgrade_check.py" "${PATCH_DIR}/post_upgrade_check.py" 0755
install_lf "${SCRIPT_DIR}/install_upgrade_toolkit.sh" "${PATCH_DIR}/install_upgrade_toolkit.sh" 0755

if [ -f "${REPO_ROOT}/recoil/sinden_recoil.py" ] && [ -f "${REPO_ROOT}/recoil/sinden_recoil.sh" ]; then
  install_lf "${REPO_ROOT}/recoil/sinden_recoil.py" "${PATCH_DIR}/sinden_recoil.py" 0755
  install_lf "${REPO_ROOT}/recoil/sinden_recoil.sh" "${TPL_DIR}/sinden_recoil.sh" 0755
  install_lf "${TPL_DIR}/sinden_recoil.sh" "${SCRIPTS_DIR}/sinden_recoil.sh" 0755
fi

install_lf "${SCRIPT_DIR}/services/rgs_config" "${TPL_DIR}/rgs_config" 0755
install_lf "${SCRIPT_DIR}/services/custom_service" "${TPL_DIR}/custom_service" 0755
install_lf "${TPL_DIR}/rgs_config" "${SERVICES_DIR}/rgs_config" 0755
install_lf "${TPL_DIR}/custom_service" "${SERVICES_DIR}/custom_service" 0755

if [ "${WITH_ES_FIXES}" -eq 1 ]; then
  mkdir -p "${ES_DIR}"
  for cfg in "${SCRIPT_DIR}/es_systems_fixes"/es_systems_*.cfg; do
    [ -f "${cfg}" ] || continue
    dst_cfg="${ES_DIR}/$(basename "${cfg}")"
    backup_if_exists "${dst_cfg}"
    install_lf "${cfg}" "${dst_cfg}" 0644
    echo "Installed ES fix -> ${dst_cfg}"
  done
fi

echo "Validating syntax..."
python3 -m py_compile \
  "${PATCH_DIR}/apply_v45_patches.py" \
  "${PATCH_DIR}/post_upgrade_check.py"
[ -f "${PATCH_DIR}/sinden_recoil.py" ] && python3 -m py_compile "${PATCH_DIR}/sinden_recoil.py"

bash -n \
  "${PATCH_DIR}/install_upgrade_toolkit.sh" \
  "${SERVICES_DIR}/rgs_config" \
  "${SERVICES_DIR}/custom_service"
[ -f "${SCRIPTS_DIR}/sinden_recoil.sh" ] && bash -n "${SCRIPTS_DIR}/sinden_recoil.sh"

rmdir "${BACKUP_DIR}" 2>/dev/null || true

if [ "${SHARE}" = "/userdata" ] && [ "${RUN_CHECK}" -eq 1 ]; then
  echo "Applying boot compatibility patches live on / ..."
  python3 "${PATCH_DIR}/apply_v45_patches.py" --root /
  echo ""
  python3 "${PATCH_DIR}/post_upgrade_check.py"
elif [ "${SHARE}" != "/userdata" ]; then
  echo "Installed cleanly into offline SHARE=${SHARE}."
  echo "Remember to run 'sync' before unmounting the SSD."
fi
