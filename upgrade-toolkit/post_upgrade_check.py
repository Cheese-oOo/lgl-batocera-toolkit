#!/usr/bin/env python3
"""Post-upgrade health doctor for Batocera v45+ with LGL TPN lightgun customizations."""

from __future__ import annotations

import argparse
import configparser
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

try:
    import sinden_recoil
except ImportError:
    sinden_recoil = None  # type: ignore[assignment]

IGNORE_MEDIA_DIRS = {
    'images', 'videos', 'manuals', 'downloaded_images', 'downloaded_videos',
    'bezels', 'marquee', 'wheel', 'box2dfront', 'miximages', 'saves', 'bios',
    '.git', '__pycache__',
}
IGNORE_NON_ROM_EXTS = {
    '.txt', '.xml', '.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg',
    '.mp4', '.mkv', '.avi', '.webm', '.pdf', '.md', '.srm', '.state', '.nv',
    '.cfg', '.log', '.ini', '.bak', '.tmp', '.db',
}
DANGEROUS_RGS_PATTERNS = (
    'batocera-save-overlay',
    'rgs/fix/wineGenerator.py',
    'rgs/fix/es_systems.cfg',
    'rgs/fix/virtual-sindenlightgun-add',
)
_CONF_EMU_CORE_RE = re.compile(
    r'^([A-Za-z0-9_.-]+)(?:\["[^"]+"\])?\.(emulator|core)\s*=\s*(.+)$'
)
_GAME_RECOIL_RE = re.compile(r'^([A-Za-z0-9_.-]+)\["([^"]+)"\]\.sinden_recoil\s*=\s*(.+)$')
_SYS_RECOIL_RE = re.compile(r'^([A-Za-z0-9_.-]+)\.sinden_recoil\s*=\s*(.+)$')


class DoctorReport:
    def __init__(self, backup_dir: Path, fix: bool) -> None:
        self.ok = 0
        self.warn = 0
        self.fail = 0
        self.backup_dir = backup_dir
        self.fix = fix
        self._backup_created = False

    def add(self, level: str, area: str, msg: str) -> None:
        if level == 'OK':
            self.ok += 1
        elif level == 'WARN':
            self.warn += 1
        elif level == 'FAIL':
            self.fail += 1
        print(f'  [{level:<4}] {area}: {msg}')

    def backup_file(self, src: Path, backup_name: str | None = None) -> Path:
        if not self._backup_created:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            self._backup_created = True
        name = backup_name or src.name
        dst = self.backup_dir / name
        idx = 1
        while dst.exists():
            dst = self.backup_dir / f'{name}.{idx}'
            idx += 1
        shutil.copy2(src, dst)
        return dst


def _py_version_key(site_packages: Path) -> tuple[int, ...]:
    m = re.search(r'python(\d+(?:\.\d+)*)$', site_packages.parent.name)
    if not m:
        return (0,)
    return tuple(int(part) for part in m.group(1).split('.'))


def _find_site_packages(root: Path) -> list[Path]:
    usr_lib = root / 'usr/lib'
    if not usr_lib.is_dir():
        return []
    cands = [p for p in usr_lib.glob('python3.*/site-packages') if p.is_dir()]
    return sorted(cands, key=_py_version_key, reverse=True)


def _discover_entry_points(root: Path) -> tuple[set[str], set[str]]:
    emulators: set[str] = set()
    libretro_cores: set[str] = set()
    for sp in _find_site_packages(root):
        for ep in sp.glob('*.dist-info/entry_points.txt'):
            cp = configparser.ConfigParser(interpolation=None)
            cp.optionxform = str
            try:
                cp.read(ep, encoding='utf-8')
            except Exception:
                continue
            if cp.has_section('batocera_launch.emulators'):
                emulators.update(cp.options('batocera_launch.emulators'))
            if cp.has_section('batocera_launch_libretro.cores'):
                libretro_cores.update(cp.options('batocera_launch_libretro.cores'))
    return emulators, libretro_cores


def _discover_libretro_sos(root: Path) -> set[str]:
    lr_dir = root / 'usr/lib/libretro'
    if not lr_dir.is_dir():
        return set()
    return {p.name[:-len('_libretro.so')] for p in lr_dir.glob('*_libretro.so')}


def _parse_es_systems(cfg_path: Path) -> tuple[set[str], list[tuple[str, str, list[str]]], list[str], str | None]:
    """Return (system_names, [(system, emu, [cores])], commands, error_str)."""
    try:
        tree = ET.parse(cfg_path)
    except Exception as exc:
        return set(), [], [], str(exc)

    sys_names: set[str] = set()
    emu_cores: list[tuple[str, str, list[str]]] = []
    commands: list[str] = []

    root_el = tree.getroot()
    for sys_el in root_el.findall('system'):
        name_el = sys_el.find('name')
        sys_name = (name_el.text or '').strip() if name_el is not None else ''
        if sys_name:
            sys_names.add(sys_name)
        cmd_el = sys_el.find('command')
        if cmd_el is not None and cmd_el.text:
            commands.append(cmd_el.text.strip())
        emus_el = sys_el.find('emulators')
        if emus_el is None:
            continue
        for emu_el in emus_el.findall('emulator'):
            emu_name = (emu_el.get('name') or '').strip()
            cores: list[str] = []
            cores_el = emu_el.find('cores')
            if cores_el is not None:
                for core_el in cores_el.findall('core'):
                    if core_el.text and core_el.text.strip():
                        cores.append(core_el.text.strip())
            if emu_name:
                emu_cores.append((sys_name, emu_name, cores))
    return sys_names, emu_cores, commands, None


def _template_path(script_dir: Path, name: str) -> Path | None:
    for rel in (Path('templates') / name, Path('services') / name, Path('scripts') / name):
        cand = script_dir / rel
        if cand.is_file():
            return cand
    return None


def _write_lf(path: Path, data: bytes, mode: int | None = None) -> None:
    clean = data.replace(b'\r\n', b'\n')
    with path.open('wb') as f:
        f.write(clean)
    if mode is not None and os.name == 'posix':
        os.chmod(path, mode)


def _remount_boot_rw(boot_dir: Path, rw: bool) -> bool:
    if os.name != 'posix':
        return False
    flag = 'remount,rw' if rw else 'remount,ro'
    res = subprocess.run(['mount', '-o', flag, str(boot_dir)], capture_output=True)
    return res.returncode == 0


def check_overlay(boot_dir: Path, report: DoctorReport) -> None:
    candidates: list[Path] = []
    for p in (boot_dir / 'boot/overlay', boot_dir / 'overlay'):
        if p.exists() or p.is_symlink():
            if not any(p.resolve() == c.resolve() for c in candidates if c.exists()):
                candidates.append(p)

    if not candidates:
        report.add('OK', 'overlay', f'No active /boot/overlay found under {boot_dir}')
        return

    for ov in candidates:
        if not report.fix:
            report.add('FAIL', 'overlay', f'Stale overlay present at {ov} (shadows squashfs; run --fix to back up and remove)')
            continue

        remounted = False
        try:
            bak = report.backup_file(ov, 'overlay.bak')
            try:
                ov.unlink()
            except PermissionError:
                remounted = _remount_boot_rw(boot_dir, True)
                ov.unlink()
            report.add('OK', 'overlay', f'Backed up {ov} -> {bak} and removed stale overlay')
        except Exception as exc:
            report.add('FAIL', 'overlay', f'Failed to remove {ov}: {exc}')
        finally:
            if remounted:
                _remount_boot_rw(boot_dir, False)


def check_services(share_dir: Path, script_dir: Path, report: DoctorReport) -> None:
    services_dir = share_dir / 'system/services'

    # 1. rgs_config
    rgs_path = services_dir / 'rgs_config'
    rgs_ok = True
    rgs_reasons: list[str] = []
    if not rgs_path.is_file():
        rgs_ok = False
        rgs_reasons.append('missing')
    else:
        raw = rgs_path.read_bytes()
        if b'\r' in raw:
            rgs_ok = False
            rgs_reasons.append('CRLF line endings')
        text = raw.decode('utf-8', errors='replace')
        for bad in DANGEROUS_RGS_PATTERNS:
            if bad in text:
                rgs_ok = False
                rgs_reasons.append(f'contains legacy pattern `{bad}`')
        if os.name == 'posix' and not os.access(rgs_path, os.X_OK):
            rgs_ok = False
            rgs_reasons.append('not executable (needs chmod +x)')

    if rgs_ok:
        report.add('OK', 'rgs_config', f'{rgs_path} is v45-safe and executable')
    else:
        tpl = _template_path(script_dir, 'rgs_config')
        if report.fix and tpl is not None:
            if rgs_path.is_file():
                report.backup_file(rgs_path, 'rgs_config.pre_fix.bak')
            services_dir.mkdir(parents=True, exist_ok=True)
            _write_lf(rgs_path, tpl.read_bytes(), mode=0o755)
            report.add('OK', 'rgs_config', f'Restored safe rgs_config from {tpl} (was: {", ".join(rgs_reasons)})')
        else:
            report.add('FAIL', 'rgs_config', f'{rgs_path}: {", ".join(rgs_reasons)}')

    # 2. custom_service
    cs_path = services_dir / 'custom_service'
    cs_ok = True
    cs_reasons: list[str] = []
    if not cs_path.is_file():
        cs_ok = False
        cs_reasons.append('missing')
    else:
        raw = cs_path.read_bytes()
        if b'\r' in raw:
            cs_ok = False
            cs_reasons.append('CRLF line endings')
        text = raw.decode('utf-8', errors='replace')
        if 'apply_v45_patches.py' not in text:
            cs_ok = False
            cs_reasons.append('does not invoke apply_v45_patches.py')
        if 'stop)' not in text:
            cs_ok = False
            cs_reasons.append('missing stop guard (`case "$1" in ... stop)`)')
        if os.name == 'posix' and not os.access(cs_path, os.X_OK):
            cs_ok = False
            cs_reasons.append('not executable (needs chmod +x)')

    if cs_ok:
        report.add('OK', 'custom_service', f'{cs_path} invokes apply_v45_patches.py cleanly')
    else:
        tpl = _template_path(script_dir, 'custom_service')
        if report.fix and tpl is not None:
            if cs_path.is_file():
                report.backup_file(cs_path, 'custom_service.pre_fix.bak')
            services_dir.mkdir(parents=True, exist_ok=True)
            _write_lf(cs_path, tpl.read_bytes(), mode=0o755)
            report.add('OK', 'custom_service', f'Restored safe custom_service from {tpl} (was: {", ".join(cs_reasons)})')
        else:
            report.add('FAIL', 'custom_service', f'{cs_path}: {", ".join(cs_reasons)}')


def check_boot_patches(root_dir: Path, script_dir: Path, report: DoctorReport) -> None:
    patcher = script_dir / 'apply_v45_patches.py'
    if not patcher.is_file():
        report.add('FAIL', 'boot_patches', f'Missing sibling patcher {patcher}')
        return

    cmd = [sys.executable, str(patcher), '--root', str(root_dir), '--check', '--json']
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode not in (0, 1):
        report.add('FAIL', 'boot_patches', f'Patcher check crashed: {res.stderr.strip()}')
        return

    try:
        payload = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        report.add('FAIL', 'boot_patches', f'Invalid JSON from patcher --check: {exc}')
        return

    results = payload.get('results', [])
    failed = [r for r in results if r.get('status') == 'NEEDS_UPDATE']
    would_patch = [r for r in results if r.get('status') == 'WOULD_PATCH']

    if report.fix and would_patch and root_dir == Path('/') and os.name == 'posix':
        subprocess.run([sys.executable, str(patcher), '--root', '/'], capture_output=True, text=True)
        res2 = subprocess.run(cmd, capture_output=True, text=True)
        if res2.returncode == 0:
            payload = json.loads(res2.stdout)
            results = payload.get('results', [])
            failed = [r for r in results if r.get('status') == 'NEEDS_UPDATE']
            would_patch = [r for r in results if r.get('status') == 'WOULD_PATCH']

    for r in results:
        name = r.get('name', '?')
        st = r.get('status', '?')
        det = r.get('detail', '')
        if st == 'NEEDS_UPDATE':
            report.add('FAIL', f'patch:{name}', det)
        elif st == 'WOULD_PATCH' and root_dir == Path('/') and os.name == 'posix':
            report.add('WARN', f'patch:{name}', f'Not yet applied live on /: {det}')
        else:
            report.add('OK', f'patch:{name}', f'{st} ({det})')


def check_emulationstation(
    root_dir: Path,
    share_dir: Path,
    reg_emus: set[str],
    reg_lr_cores: set[str],
    report: DoctorReport,
) -> tuple[set[str], set[str]]:
    es_dir = share_dir / 'system/configs/emulationstation'
    upstream_es = root_dir / 'usr/share/emulationstation/es_systems.cfg'

    upstream_sys: set[str] = set()
    declared_es_cores: set[str] = set()
    if upstream_es.is_file():
        u_sys, u_ec, _, u_err = _parse_es_systems(upstream_es)
        if u_err:
            report.add('WARN', 'es_upstream', f'Could not parse {upstream_es}: {u_err}')
        else:
            upstream_sys = u_sys
            for _, _, cores in u_ec:
                declared_es_cores.update(cores)

    # Full es_systems.cfg in userdata shadows every new upstream system!
    full_user_es = es_dir / 'es_systems.cfg'
    if full_user_es.is_file():
        if report.fix:
            bak = report.backup_file(full_user_es, 'es_systems.cfg.pre_fix.bak')
            full_user_es.unlink()
            report.add('OK', 'es_systems', f'Backed up stale {full_user_es} -> {bak} and removed it')
        else:
            report.add('FAIL', 'es_systems', f'Stale full override {full_user_es} shadows all upstream v45+ systems (run --fix to back up and remove)')
    else:
        report.add('OK', 'es_systems', 'No shadowing full user es_systems.cfg present')

    custom_sys: set[str] = set()
    if not es_dir.is_dir():
        report.add('OK', 'es_overrides', f'{es_dir} does not exist (using pure upstream systems)')
        return upstream_sys, declared_es_cores

    override_file = es_dir / 'es_systems_override.cfg'
    cfg_files = sorted(p for p in es_dir.glob('es_systems_*.cfg') if p.name != 'es_systems_override.cfg')

    lr_sos = _discover_libretro_sos(root_dir)
    for cfg in cfg_files:
        c_sys, c_ec, cmds, err = _parse_es_systems(cfg)
        if err:
            report.add('FAIL', f'es:{cfg.name}', f'Invalid XML: {err}')
            continue
        custom_sys.update(c_sys)
        for _, _, cores in c_ec:
            declared_es_cores.update(cores)

        bad_items: list[str] = []
        for s_name, emu_name, cores in c_ec:
            if reg_emus and emu_name not in reg_emus:
                bad_items.append(f'{s_name}: unknown emulator `{emu_name}`')
            if emu_name == 'libretro' and reg_lr_cores:
                for c in cores:
                    if c not in reg_lr_cores:
                        bad_items.append(f'{s_name}: unknown libretro core `{c}`')
                    elif lr_sos and c not in lr_sos and f'{c}_libretro.so' not in {p.name for p in (root_dir / 'usr/lib/libretro').glob('*.so')}:
                        # Note: libretro core name `mame` maps to mame_libretro.so, etc.; check if base .so missing only when lr_sos populated
                        if c == 'mess' and 'mame' in lr_sos:
                            bad_items.append(f'{s_name}: legacy core `{c}` missing {c}_libretro.so')

        legacy_cmds = [c for c in cmds if 'emulatorlauncher' in c and 'batocera-launch' not in c]
        if bad_items:
            report.add('FAIL', f'es:{cfg.name}', '; '.join(bad_items))
        elif legacy_cmds:
            report.add('WARN', f'es:{cfg.name}', 'Uses legacy `emulatorlauncher` command instead of `batocera-launch`')
        else:
            report.add('OK', f'es:{cfg.name}', f'Valid XML and emulators ({len(c_sys)} system(s))')

    known_systems = upstream_sys | custom_sys
    if override_file.is_file():
        o_sys, _, _, o_err = _parse_es_systems(override_file)
        if o_err:
            report.add('FAIL', 'es:es_systems_override.cfg', f'Invalid XML: {o_err}')
        elif upstream_sys:
            orphans = sorted(s for s in o_sys if s not in known_systems)
            if orphans:
                report.add('WARN', 'es:es_systems_override.cfg', f'Orphaned system stubs not in upstream/custom ES configs: {", ".join(orphans)}')
            else:
                report.add('OK', 'es:es_systems_override.cfg', f'All {len(o_sys)} system override(s) resolve to known systems')
        else:
            report.add('OK', 'es:es_systems_override.cfg', f'Valid XML ({len(o_sys)} entries; upstream es_systems.cfg not available to cross-check)')

    return known_systems, declared_es_cores


def _collect_rom_names(sys_dir: Path) -> set[str]:
    if not sys_dir.is_dir():
        return set()
    names: set[str] = set()
    for root, dirs, files in os.walk(sys_dir):
        rel = Path(root).relative_to(sys_dir).parts
        depth = len(rel)
        dirs[:] = [d for d in dirs if d not in IGNORE_MEDIA_DIRS and not d.startswith('.')]
        if depth == 0:
            names.update(dirs)
        for f in files:
            names.add(f)
        if depth >= 2:
            dirs[:] = []
    return names


def _collect_playable_roms(sys_dir: Path) -> list[str]:
    """List primary ROM entries inside a single system directory for --scan-new."""
    if not sys_dir.is_dir():
        return []
    items: list[str] = []
    for entry in sorted(sys_dir.iterdir(), key=lambda p: p.name.lower()):
        if entry.name.startswith('.') or entry.name in IGNORE_MEDIA_DIRS:
            continue
        if entry.is_dir():
            # Check for nested .game/.pc/.sh or treat `[TP]` / folder game as entry
            nested_games = sorted(
                p.name for p in entry.rglob('*')
                if p.is_file() and p.suffix.lower() in {'.game', '.pc', '.sh', '.exe', '.elf'}
                and len(p.relative_to(entry).parts) <= 2
            )
            if nested_games:
                items.extend(nested_games)
            else:
                items.append(entry.name)
        elif entry.is_file():
            if entry.suffix.lower() in IGNORE_NON_ROM_EXTS:
                continue
            items.append(entry.name)
    return items


def check_batocera_conf(
    root_dir: Path,
    share_dir: Path,
    reg_emus: set[str],
    reg_lr_cores: set[str],
    declared_es_cores: set[str],
    known_systems: set[str],
    is_batocera_root: bool,
    report: DoctorReport,
    scan_new: bool,
) -> None:
    conf_path = share_dir / 'system/batocera.conf'
    if not conf_path.is_file():
        report.add('FAIL', 'batocera.conf', f'Missing {conf_path}')
        return

    raw = conf_path.read_bytes()
    has_crlf = b'\r' in raw
    lines = raw.decode('utf-8', errors='replace').replace('\r\n', '\n').splitlines()

    valid_cores = reg_lr_cores | declared_es_cores | reg_emus | {'auto', 'default', ''}
    mess_fix_count = 0
    services_fixed = False
    new_lines: list[str] = []

    dead_emu_overrides: list[str] = []
    dead_core_overrides: list[str] = []
    inactive_emu_presets: list[str] = []
    inactive_core_presets: list[str] = []
    recoil_bad_modes: list[str] = []
    recoil_missing_roms: list[str] = []
    recoil_entries_by_sys: dict[str, set[str]] = {}
    recoil_default = None
    services_val: str | None = None

    roms_dir = share_dir / 'roms'
    rom_cache: dict[str, set[str]] = {}
    check_roms = roms_dir.is_dir()

    for line_no, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith('#') or '=' not in s:
            new_lines.append(line)
            continue

        k, v = s.split('=', 1)
        key = k.strip()
        val = v.strip()

        if key == 'system.services':
            services_val = val
            if report.fix:
                parts = val.split()
                changed = False
                if 'custom_service_handler' in parts:
                    parts = [p for p in parts if p != 'custom_service_handler']
                    changed = True
                if 'custom_service' not in parts:
                    parts.insert(0, 'custom_service')
                    changed = True
                if changed:
                    services_fixed = True
                    services_val = ' '.join(parts)
                    new_lines.append(f'system.services={services_val}')
                    continue

        if key == 'controllers.guns.recoil':
            recoil_default = val

        m_ec = _CONF_EMU_CORE_RE.match(s)
        if m_ec:
            sys_name, kind, ec_val = m_ec.group(1), m_ec.group(2), m_ec.group(3).strip()
            if kind == 'core' and ec_val == 'mess':
                if report.fix:
                    mess_fix_count += 1
                    new_lines.append(f'{key}=mame')
                    continue
                dead_core_overrides.append(f'L{line_no}: {key}=mess (deprecated; should be mame)')
            elif is_batocera_root:
                is_active_sys = (sys_name == 'global') or (not known_systems) or (sys_name in known_systems)
                if kind == 'emulator' and reg_emus and ec_val not in reg_emus | {'auto', 'default', ''}:
                    if is_active_sys:
                        dead_emu_overrides.append(f'L{line_no}: {key}={ec_val}')
                    else:
                        inactive_emu_presets.append(f'{sys_name}={ec_val}')
                elif kind == 'core' and (reg_lr_cores or declared_es_cores) and ec_val not in valid_cores:
                    if is_active_sys:
                        dead_core_overrides.append(f'L{line_no}: {key}={ec_val}')
                    else:
                        inactive_core_presets.append(f'{sys_name}={ec_val}')

        m_gr = _GAME_RECOIL_RE.match(s)
        if m_gr:
            sys_name, rom_name, raw_mode = m_gr.group(1), m_gr.group(2), m_gr.group(3).strip()
            recoil_entries_by_sys.setdefault(sys_name, set()).add(rom_name)
            if sinden_recoil is not None and sinden_recoil.canonical_mode(raw_mode) is None:
                recoil_bad_modes.append(f'L{line_no}: {key}={raw_mode}')
            if check_roms:
                if sys_name not in rom_cache:
                    rom_cache[sys_name] = _collect_rom_names(roms_dir / sys_name)
                if rom_name not in rom_cache[sys_name]:
                    recoil_missing_roms.append(f'L{line_no}: {sys_name}["{rom_name}"]')

        m_sr = _SYS_RECOIL_RE.match(s)
        if m_sr and not m_gr:
            raw_mode = m_sr.group(2).strip()
            if sinden_recoil is not None and sinden_recoil.canonical_mode(raw_mode) is None:
                recoil_bad_modes.append(f'L{line_no}: {key}={raw_mode}')

        new_lines.append(line)

    if report.fix and (mess_fix_count > 0 or services_fixed or has_crlf):
        report.backup_file(conf_path, 'batocera.conf.pre_fix.bak')
        _write_lf(conf_path, ('\n'.join(new_lines) + '\n').encode('utf-8'))
        has_crlf = False

    if has_crlf:
        report.add('WARN', 'batocera.conf:crlf', 'Contains CRLF line endings')

    if services_val is None:
        report.add('FAIL', 'system.services', 'system.services= is missing in batocera.conf')
    else:
        svcs = services_val.split()
        if 'custom_service_handler' in svcs or 'custom_service' not in svcs:
            report.add('FAIL', 'system.services', f'Unexpected services list: `{services_val}` (run --fix)')
        else:
            report.add('OK', 'system.services', f'`{services_val}`')

    if mess_fix_count:
        report.add('OK', 'batocera.conf:mess', f'Converted {mess_fix_count} legacy `.core=mess` override(s) -> `mame`')

    if not is_batocera_root:
        report.add('OK', 'batocera.conf:emulators', 'Skipped live emulator registry check in offline SHARE-only mode')
    elif dead_emu_overrides:
        report.add('FAIL', 'batocera.conf:emulators', f'{len(dead_emu_overrides)} unknown emulator override(s): {", ".join(dead_emu_overrides[:5])}')
    else:
        note = f' ({len(inactive_emu_presets)} uninstalled-system preset(s) ignored)' if inactive_emu_presets else ''
        report.add('OK', 'batocera.conf:emulators', f'All active `.emulator=` overrides match live emulators{note}')

    if not is_batocera_root and not dead_core_overrides:
        report.add('OK', 'batocera.conf:cores', 'No legacy `.core=mess` overrides found (full core registry check skipped in SHARE-only mode)')
    elif dead_core_overrides:
        report.add('FAIL', 'batocera.conf:cores', f'{len(dead_core_overrides)} unknown/deprecated `.core=` override(s): {", ".join(dead_core_overrides[:5])}')
    else:
        note = f' ({len(inactive_core_presets)} uninstalled-system preset(s) ignored)' if inactive_core_presets else ''
        report.add('OK', 'batocera.conf:cores', f'All active `.core=` overrides match valid cores{note}')

    total_recoil = sum(len(v) for v in recoil_entries_by_sys.values())
    if recoil_default != 'gun':
        report.add('WARN', 'sinden:default', f'controllers.guns.recoil={recoil_default!r} (expected `gun`)')
    else:
        report.add('OK', 'sinden:default', 'controllers.guns.recoil=gun (true single shot @ 100)')

    if recoil_bad_modes or recoil_missing_roms:
        msgs = recoil_bad_modes[:3] + recoil_missing_roms[:5]
        report.add('FAIL', 'sinden:overrides', f'{len(recoil_bad_modes)} invalid mode(s), {len(recoil_missing_roms)} missing ROM(s): {", ".join(msgs)}')
    else:
        report.add('OK', 'sinden:overrides', f'{total_recoil} per-game `.sinden_recoil` override(s) validated against {roms_dir}')

    if scan_new and check_roms:
        print('\n--- Uncategorized ROMs (--scan-new) ---')
        for sys_name in sorted(recoil_entries_by_sys):
            known_set = recoil_entries_by_sys[sys_name]
            playable = _collect_playable_roms(roms_dir / sys_name)
            uncat = [r for r in playable if r not in known_set]
            if uncat:
                print(f'  {sys_name} ({len(uncat)} defaulting to `gun` single shot): {", ".join(uncat[:10])}' + (f' ... (+{len(uncat)-10} more)' if len(uncat) > 10 else ''))


def check_recoil_runtime(
    root_dir: Path,
    share_dir: Path,
    script_dir: Path,
    report: DoctorReport,
    is_batocera_root: bool = True,
) -> None:
    hook = share_dir / 'system/scripts/sinden_recoil.sh'
    recoil_py = next(
        (p for p in (script_dir / 'sinden_recoil.py', share_dir / 'system/sinden_recoil/sinden_recoil.py') if p.is_file()),
        None,
    )

    if recoil_py is None:
        report.add('FAIL', 'recoil_py', f'Missing {script_dir / "sinden_recoil.py"}')
    else:
        try:
            py_compile.compile(str(recoil_py), doraise=True)
            report.add('OK', 'recoil_py', f'{recoil_py} compiles cleanly')
        except Exception as exc:
            report.add('FAIL', 'recoil_py', f'Compile error: {exc}')

    if not hook.is_file():
        tpl = _template_path(script_dir, 'sinden_recoil.sh')
        if report.fix and tpl is not None:
            hook.parent.mkdir(parents=True, exist_ok=True)
            _write_lf(hook, tpl.read_bytes(), mode=0o755)
            report.add('OK', 'recoil_hook', f'Restored {hook}')
        else:
            report.add('FAIL', 'recoil_hook', f'Missing {hook}')
    else:
        raw = hook.read_bytes()
        reasons: list[str] = []
        if b'\r' in raw:
            reasons.append('CRLF line endings')
        if os.name == 'posix':
            if not os.access(hook, os.X_OK):
                reasons.append('not executable')
            if shutil.which('bash'):
                r = subprocess.run(['bash', '-n', str(hook)], capture_output=True, text=True)
                if r.returncode != 0:
                    reasons.append(f'bash -n error: {r.stderr.strip()}')
        if reasons:
            if report.fix:
                _write_lf(hook, raw, mode=0o755)
                report.add('OK', 'recoil_hook', f'Fixed {hook} (was: {", ".join(reasons)})')
            else:
                report.add('FAIL', 'recoil_hook', f'{hook}: {", ".join(reasons)}')
        else:
            report.add('OK', 'recoil_hook', f'{hook} valid and executable')

    if is_batocera_root and root_dir == Path('/') and os.name == 'posix':
        sinden_dir = Path('/var/run/sinden')
        if sinden_dir.is_dir():
            guns = sorted(p for p in sinden_dir.glob('p*') if p.is_dir())
            report.add('OK', 'sinden_live', f'{len(guns)} active Sinden gun dir(s) under /var/run/sinden')
        else:
            report.add('WARN', 'sinden_live', '/var/run/sinden not present (no Sinden gun plugged in right now)')


def check_sinden_two_player_and_theme(share_dir: Path, report: DoctorReport) -> None:
    """Audit and optionally repair 2-player Sinden bugs and shadowed custom Carbon theme folders."""
    # 1. Poisoned RetroArch global common.rmp disabling P1/P2 gun device types
    common_rmp = share_dir / 'system/configs/retroarch/config/remaps/common/common.rmp'
    if common_rmp.is_file():
        rmp_text = common_rmp.read_text(encoding='utf-8', errors='replace')
        if re.search(r'^\s*input_libretro_device_p[12]\s*=\s*"?0"?\s*$', rmp_text, re.MULTILINE):
            if report.fix:
                bak = report.backup_file(common_rmp, 'common.rmp.disabled')
                common_rmp.unlink()
                report.add(
                    'OK',
                    'retroarch_common_rmp',
                    f'Removed poisoned {common_rmp} (backed up to {bak}; fixed dead P2 lightgun in lr-mame/RetroArch)',
                )
            else:
                report.add(
                    'FAIL',
                    'retroarch_common_rmp',
                    f'{common_rmp} sets RETRO_DEVICE_NONE (0), disabling P2 Sinden in lr-mame/RetroArch (run --fix to back up & remove)',
                )
        else:
            report.add('OK', 'retroarch_common_rmp', f'{common_rmp} does not disable lightgun device types')
    else:
        report.add('OK', 'retroarch_common_rmp', 'No poisoned common.rmp disabling RetroArch lightgun ports')

    # 2. Dual-gun gameStop remap race in system/sinden/border.py
    border_py = share_dir / 'system/sinden/border.py'
    if not border_py.is_file():
        report.add('OK', 'sinden_border', 'No custom system/sinden/border.py override present')
    else:
        border_text = border_py.read_text(encoding='utf-8', errors='replace')
        racy_re = re.compile(
            r"""^([ \t]*)subprocess\.Popen\(\s*['"]/usr/bin/virtual-sindenlightgun-remap['"]\s*,\s*shell\s*=\s*True\s*\)[ \t]*$""",
            re.MULTILINE,
        )
        if racy_re.search(border_text) and "subprocess.run(['/usr/bin/virtual-sindenlightgun-remap']" not in border_text:
            if report.fix:
                bak = report.backup_file(border_py, 'border.py.pre_fix.bak')
                new_text = racy_re.sub(
                    lambda m: (
                        f"{m.group(1)}# Run remap once (synchronously) instead of once per gun in parallel, which races on 2-gun setups\n"
                        f"{m.group(1)}subprocess.run(['/usr/bin/virtual-sindenlightgun-remap'], check=False)\n"
                        f"{m.group(1)}break"
                    ),
                    border_text,
                )
                _write_lf(border_py, new_text.encode('utf-8'), mode=0o755)
                report.add('OK', 'sinden_border', f'Patched dual-gun gameStop remap race in {border_py} (backup: {bak})')
            else:
                report.add(
                    'FAIL',
                    'sinden_border',
                    f'{border_py} spawns parallel Popen remaps per gun on gameStop (run --fix to patch synchronous single remap)',
                )
        else:
            report.add('OK', 'sinden_border', f'{border_py} uses safe gameStop remap handling')

    # 3. Numeric event* sorting and reload-aware offscreen guard in batocera-wine-guns
    wine_guns = share_dir / 'system/rgs/fix/batocera-wine-guns'
    if not wine_guns.is_file():
        report.add('OK', 'wine_guns', 'system/rgs/fix/batocera-wine-guns not present')
    else:
        wg_text = wine_guns.read_text(encoding='utf-8', errors='replace')
        old_guns = 'return sorted(guns)[:4]'
        old_mice = 'return sorted(mice)'
        old_off = '    offscreen_shot = [s.is_offscreen() and bool(s.trigger) for s in states]'
        needs_off = old_off in wg_text and 'has_reload =' not in wg_text
        if old_guns in wg_text or old_mice in wg_text or needs_off:
            if report.fix:
                bak = report.backup_file(wine_guns, 'batocera-wine-guns.pre_fix.bak')
                new_wg = wg_text.replace(
                    old_guns,
                    "return sorted(guns, key=lambda p: int(p.rsplit('event', 1)[-1]) if 'event' in p and p.rsplit('event', 1)[-1].isdigit() else 9999)[:4]",
                ).replace(
                    old_mice,
                    "return sorted(mice, key=lambda p: int(p.rsplit('event', 1)[-1]) if 'event' in p and p.rsplit('event', 1)[-1].isdigit() else 9999)",
                )
                if needs_off:
                    new_wg = new_wg.replace(
                        old_off,
                        "    has_reload = game in ('wws', 'tra', 'owr', 'mia', 'nha2', 'marss', 'demul')\n"
                        '    offscreen_shot = [has_reload and s.is_offscreen() and bool(s.trigger) for s in states]',
                    )
                _write_lf(wine_guns, new_wg.encode('utf-8'), mode=0o755)
                report.add('OK', 'wine_guns', f'Patched event sort / offscreen reload guard in {wine_guns} (backup: {bak})')
            else:
                report.add(
                    'FAIL',
                    'wine_guns',
                    f'{wine_guns} has lexicographical event* sort or unconditional offscreen suppression (run --fix to patch)',
                )
        else:
            report.add('OK', 'wine_guns', f'{wine_guns} has numeric event* sorting & reload-aware offscreen guard')

    # 4. Shadowed custom /userdata/themes/es-theme-carbon directory
    shadow_carbon = share_dir / 'themes/es-theme-carbon'
    if shadow_carbon.is_dir():
        report.add(
            'WARN',
            'theme_shadow',
            f'{shadow_carbon} is shadowed by /usr/share/emulationstation/themes/es-theme-carbon (ThemeData::getThemeSets scans /usr/share last); rename folder (e.g. es-theme-carbon-lgl)',
        )
    else:
        report.add('OK', 'theme_shadow', 'No shadowed themes/es-theme-carbon directory')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Post-upgrade health doctor for Batocera v45+')
    parser.add_argument('--root', default='/', help='Target OS root filesystem (default: /)')
    parser.add_argument('--share', default='/userdata', help='Target SHARE/userdata path (default: /userdata)')
    parser.add_argument('--boot', default=None, help='Target BATOCERA boot mount path (default: /boot on Batocera)')
    parser.add_argument('--fix', action='store_true', help='Safely back up and auto-fix repairable issues')
    parser.add_argument('--scan-new', action='store_true', help='List ROMs without explicit per-game recoil overrides')
    args = parser.parse_args(argv)

    root_dir = Path(args.root)
    share_dir = Path(args.share)
    boot_explicit = args.boot is not None
    boot_dir = Path(args.boot) if boot_explicit else Path('/boot')
    script_dir = Path(__file__).resolve().parent

    is_batocera_root = (
        (root_dir / 'usr/share/batocera/batocera.version').is_file()
        or (root_dir / 'usr/bin/batocera-launch').is_file()
        or (root_dir / 'usr/bin/virtual-sindenlightgun-add').is_file()
    )

    ver_file = root_dir / 'usr/share/batocera/batocera.version'
    bato_ver = ver_file.read_text(encoding='utf-8', errors='replace').strip() if ver_file.is_file() else ('offline-share-only' if not is_batocera_root else 'unknown')
    py_dirs = [p.parent.name for p in _find_site_packages(root_dir)] if is_batocera_root else []

    print('=== Batocera LGL Post-Upgrade Doctor ===')
    print(f'Batocera version : {bato_ver}')
    print(f'Python site trees: {", ".join(py_dirs) if py_dirs else ("skipped (offline SHARE-only)" if not is_batocera_root else "none found")}')
    print(f'Paths            : root={root_dir}  share={share_dir}  boot={boot_dir}')
    print(f'Mode             : {"FIX (auto-backup enabled)" if args.fix else "AUDIT (read-only)"}')
    print()

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = share_dir / 'system/backups' / f'doctor_fix_{ts}'
    report = DoctorReport(backup_dir=backup_dir, fix=args.fix)

    reg_emus, reg_lr_cores = _discover_entry_points(root_dir) if is_batocera_root else (set(), set())

    if is_batocera_root or boot_explicit:
        check_overlay(boot_dir, report)
    else:
        report.add('OK', 'overlay', 'Skipped in offline SHARE-only mode (pass --boot to audit BATOCERA partition)')

    check_services(share_dir, script_dir, report)

    if is_batocera_root:
        check_boot_patches(root_dir, script_dir, report)
    else:
        report.add('OK', 'boot_patches', 'Skipped in offline SHARE-only mode (run on Batocera or pass --root)')

    known_systems, declared_es_cores = check_emulationstation(root_dir, share_dir, reg_emus, reg_lr_cores, report)
    check_batocera_conf(
        root_dir,
        share_dir,
        reg_emus,
        reg_lr_cores,
        declared_es_cores,
        known_systems,
        is_batocera_root,
        report,
        scan_new=args.scan_new,
    )
    check_recoil_runtime(root_dir, share_dir, script_dir, report, is_batocera_root=is_batocera_root)
    check_sinden_two_player_and_theme(share_dir, report)

    print()
    print(f'Summary: {report.ok} OK, {report.warn} WARN, {report.fail} FAIL')
    if report._backup_created:
        print(f'Backups saved to: {backup_dir}')
    return 1 if report.fail > 0 else 0


if __name__ == '__main__':
    raise SystemExit(main())
