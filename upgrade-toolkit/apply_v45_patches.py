#!/usr/bin/env python3
"""Apply idempotent, version-agnostic LGL TPN compatibility patches to Batocera (v45+)."""

from __future__ import annotations

import argparse
import ast
import configparser
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

MARKER = '# LGL_V45_PATCHED'
DEFAULT_LOG = Path('/userdata/system/logs/lgl_v45_patches.log')


@dataclass
class PatchResult:
    name: str
    status: str  # PATCHED, WOULD_PATCH, ALREADY_PATCHED, UPSTREAM_OK, SKIPPED, NEEDS_UPDATE
    detail: str
    path: str | None = None


def _log(msg: str, log_file: Path | None, quiet: bool = False) -> None:
    line = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {msg}'
    if not quiet:
        print(line)
    if log_file is not None:
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with log_file.open('a', encoding='utf-8', newline='\n') as f:
                f.write(line + '\n')
        except Exception:
            pass


def _py_version_key(site_packages: Path) -> tuple[int, ...]:
    m = re.search(r'python(\d+(?:\.\d+)*)$', site_packages.parent.name)
    if not m:
        return (0,)
    return tuple(int(part) for part in m.group(1).split('.'))


def _find_site_packages(root: Path) -> list[Path]:
    usr_lib = root / 'usr/lib'
    if not usr_lib.is_dir():
        return []
    candidates = [p for p in usr_lib.glob('python3.*/site-packages') if p.is_dir()]
    return sorted(candidates, key=_py_version_key, reverse=True)


def resolve_emulator_module(root: Path, emu_name: str, fallback_rel: str) -> Path | None:
    """Resolve an emulator module via dist-info entry_points.txt across python3.* trees."""
    site_dirs = _find_site_packages(root)
    for sp in site_dirs:
        for ep_file in sorted(sp.glob('*.dist-info/entry_points.txt')):
            cp = configparser.ConfigParser(interpolation=None)
            cp.optionxform = str  # preserve case
            try:
                cp.read(ep_file, encoding='utf-8')
            except Exception:
                continue
            if cp.has_option('batocera_launch.emulators', emu_name):
                spec = cp.get('batocera_launch.emulators', emu_name).strip()
                mod_name = spec.split(':', 1)[0].strip()
                if mod_name:
                    mod_parts = mod_name.split('.')
                    for cand in (
                        sp.joinpath(*mod_parts).with_suffix('.py'),
                        sp.joinpath(*mod_parts, '__init__.py'),
                    ):
                        if cand.is_file():
                            return cand

    for sp in site_dirs:
        fallback = sp / fallback_rel
        if fallback.is_file():
            return fallback

    return None


def _write_lf(path: Path, text: str, mode: int | None = None) -> None:
    data = text.replace('\r\n', '\n').encode('utf-8')
    with path.open('wb') as f:
        f.write(data)
    if mode is not None and os.name == 'posix':
        os.chmod(path, mode)


def ensure_emulatorlauncher_symlink(root: Path, check: bool) -> PatchResult:
    launcher = root / 'usr/bin/batocera-launch'
    legacy = root / 'usr/bin/emulatorlauncher'
    if not launcher.exists():
        return PatchResult('emulatorlauncher', 'SKIPPED', 'batocera-launch not present under root', str(legacy))
    if legacy.exists() or legacy.is_symlink():
        return PatchResult('emulatorlauncher', 'ALREADY_PATCHED', 'symlink/binary already exists', str(legacy))
    if check:
        return PatchResult('emulatorlauncher', 'WOULD_PATCH', 'would create symlink -> /usr/bin/batocera-launch', str(legacy))
    legacy.symlink_to('/usr/bin/batocera-launch')
    return PatchResult('emulatorlauncher', 'PATCHED', 'created symlink -> /usr/bin/batocera-launch', str(legacy))


def ensure_wine_guns_helper(root: Path, check: bool) -> PatchResult:
    if root != Path('/') or os.name != 'posix':
        return PatchResult('batocera-wine-guns', 'SKIPPED', 'only installed when running live on root=/')
    src = Path('/userdata/system/rgs/fix/batocera-wine-guns')
    dst = Path('/usr/bin/batocera-wine-guns')
    if not src.is_file():
        if dst.exists():
            return PatchResult('batocera-wine-guns', 'ALREADY_PATCHED', 'already present at /usr/bin/batocera-wine-guns', str(dst))
        return PatchResult('batocera-wine-guns', 'SKIPPED', 'source /userdata/system/rgs/fix/batocera-wine-guns missing', str(dst))
    if dst.exists() and dst.read_bytes() == src.read_bytes():
        return PatchResult('batocera-wine-guns', 'ALREADY_PATCHED', 'already up to date at /usr/bin/batocera-wine-guns', str(dst))
    if check:
        action = 'update' if dst.exists() else 'install'
        return PatchResult('batocera-wine-guns', 'WOULD_PATCH', f'would {action} /usr/bin/batocera-wine-guns', str(dst))
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    os.chmod(dst, 0o755)
    return PatchResult('batocera-wine-guns', 'PATCHED', 'synced /usr/bin/batocera-wine-guns from /userdata/system/rgs/fix', str(dst))


_WINE_HELPERS = f"""{MARKER}
import json as _lgl_json
import logging as _lgl_logging
import os as _lgl_os
import signal as _lgl_signal
import subprocess as _lgl_subprocess
import sys as _lgl_sys
from pathlib import Path as _lgl_Path
from typing import TYPE_CHECKING as _LGL_TYPE_CHECKING, Any as _LglAny

if _LGL_TYPE_CHECKING:
    from types import TracebackType as _LglTracebackType

_lgl_logger = _lgl_logging.getLogger(__name__)

_LGL_PLAYER_MAPPING = [
    {{'BTN_MIDDLE': 'KEY_1', 'BTN_1': 'KEY_5'}},
    {{'BTN_MIDDLE': 'KEY_2', 'BTN_1': 'KEY_6'}},
    {{'BTN_MIDDLE': 'KEY_3', 'BTN_1': 'KEY_7'}},
    {{'BTN_MIDDLE': 'KEY_4', 'BTN_1': 'KEY_8'}},
]

_LGL_SHARED_MAPPING: dict[str, str | None] = {{
    'BTN_2': None,
    'BTN_3': None,
    'BTN_4': None,
    'BTN_5': 'KEY_UP',
    'BTN_6': 'KEY_DOWN',
    'BTN_7': 'KEY_LEFT',
    'BTN_8': 'KEY_RIGHT',
}}

_LGL_GUN_CONFIG_PATH = '/var/run/wine-guns.json'
_LGL_GUN_PIDFILE = '/var/run/wine-guns.pid'
_lgl_gun_proc: _lgl_subprocess.Popen[bytes] | None = None


def _detect_demulshooter(rom_path: str) -> str | None:
    rom_name = _lgl_os.path.basename(rom_path).replace(' ', '').lower()
    if 'demul' not in rom_name:
        return None
    for needle, game_code in (
        ('mars', 'marss'),
        ('rabbid', 'rha'),
        ('pointblank', 'pbx'),
        ('nerf', 'pbx'),
        ('tombraider', 'tra'),
        ('wolf', 'owr'),
        ('meninblack', 'mib'),
        ('nighthunter', 'nha2'),
        ('wild', 'wws'),
        ('mission', 'mia'),
        ('plant', 'pvz'),
        ('drakon', 'drakon'),
        ('dcop', 'dcop'),
    ):
        if needle in rom_name:
            return game_code
    return 'demul'


def _build_player_mapping(player_index: int, metadata: dict[str, str] | None) -> dict[str, str]:
    mapping: dict[str, str | None] = dict(_LGL_SHARED_MAPPING)
    if player_index < len(_LGL_PLAYER_MAPPING):
        mapping.update(_LGL_PLAYER_MAPPING[player_index])
    else:
        mapping.update(_LGL_PLAYER_MAPPING[0])
    if metadata:
        for btn_name in list(mapping.keys()):
            player_key = f'gun_p{{player_index + 1}}_{{btn_name.lower()}}'
            override = metadata.get(player_key)
            if override is None:
                override = metadata.get('gun_' + btn_name.lower())
            if override is not None:
                if override == '' or override.lower() == 'none':
                    mapping[btn_name] = None
                else:
                    mapping[btn_name] = override.upper()
    return {{k: v for k, v in mapping.items() if v is not None}}


def _remove_file_quiet(path: str) -> None:
    try:
        _lgl_os.unlink(path)
    except FileNotFoundError:
        pass
    except Exception:
        pass


def _setup_lgl_guns(guns: _LglAny, metadata: dict[str, str] | None, rom_path: str, resolution: _LglAny) -> None:
    _remove_file_quiet(_LGL_GUN_CONFIG_PATH)
    ds_game = _detect_demulshooter(rom_path)
    if not ds_game:
        return
    num_guns = len(guns)
    gun_configs = [
        {{'player': i + 1, 'mapping': _build_player_mapping(i, metadata)}}
        for i in range(num_guns)
    ]
    width = int(getattr(resolution, 'width', 1920)) if resolution else 1920
    height = int(getattr(resolution, 'height', 1080)) if resolution else 1080
    config = {{
        'guns': gun_configs,
        'ds_bridge': {{'game': ds_game, 'width': width, 'height': height}},
    }}
    try:
        with open(_LGL_GUN_CONFIG_PATH, 'w', encoding='utf-8') as f:
            _lgl_json.dump(config, f, indent=2)
        _lgl_logger.info('Wine gun: config written to %s (game=%s %dx%d)', _LGL_GUN_CONFIG_PATH, ds_game, width, height)
    except Exception as exc:
        _lgl_logger.error('Wine gun: failed to write config: %s', exc)


def _start_lgl_guns() -> None:
    global _lgl_gun_proc
    _stop_lgl_guns(remove_config=False)
    if not _lgl_os.path.exists(_LGL_GUN_CONFIG_PATH):
        return
    script = next(
        (p for p in ('/usr/bin/batocera-wine-guns', '/userdata/system/rgs/fix/batocera-wine-guns') if _lgl_os.path.isfile(p)),
        None,
    )
    if script is None:
        _lgl_logger.warning('Wine gun: batocera-wine-guns helper not found')
        return
    try:
        _lgl_gun_proc = _lgl_subprocess.Popen([_lgl_sys.executable, script, _LGL_GUN_CONFIG_PATH])
    except Exception as exc:
        _lgl_logger.error('Wine gun: failed to launch batocera-wine-guns: %s', exc)


def _stop_lgl_guns(remove_config: bool = True) -> None:
    global _lgl_gun_proc
    if _lgl_gun_proc is not None:
        proc = _lgl_gun_proc
        _lgl_gun_proc = None
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
    if _lgl_os.path.isfile(_LGL_GUN_PIDFILE):
        try:
            pid_str = _lgl_Path(_LGL_GUN_PIDFILE).read_text(encoding='utf-8').strip()
            if pid_str.isdigit():
                _lgl_os.kill(int(pid_str), _lgl_signal.SIGTERM)
        except ProcessLookupError:
            pass
        except Exception:
            pass
    _remove_file_quiet(_LGL_GUN_PIDFILE)
    if remove_config:
        _remove_file_quiet(_LGL_GUN_CONFIG_PATH)


"""


def _insert_into_class_end(src: str, class_name: str, methods_text: str) -> str:
    """Append methods at the end of `class <class_name>` before any trailing top-level code."""
    hdr = re.search(rf'^class\s+{re.escape(class_name)}\b[^\n]*:\s*$', src, re.MULTILINE)
    if not hdr:
        raise RuntimeError(f'Class definition `class {class_name}` not found')
    lines = src.splitlines(keepends=True)
    # Locate the line index of the class header
    pos = 0
    hdr_idx = -1
    for i, ln in enumerate(lines):
        if pos <= hdr.start() < pos + len(ln):
            hdr_idx = i
            break
        pos += len(ln)
    if hdr_idx < 0:
        raise RuntimeError(f'Failed to index `class {class_name}`')

    # Find end of class body: first non-empty, non-comment line after hdr_idx at column 0
    insert_idx = len(lines)
    for i in range(hdr_idx + 1, len(lines)):
        ln = lines[i]
        stripped = ln.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if not ln[0].isspace():
            insert_idx = i
            break

    # Trim trailing blank lines inside class before inserting so formatting stays clean
    while insert_idx > hdr_idx + 1 and lines[insert_idx - 1].strip() == '':
        insert_idx -= 1

    before = ''.join(lines[:insert_idx])
    if not before.endswith('\n'):
        before += '\n'
    after = ''.join(lines[insert_idx:])
    if after and not methods_text.endswith('\n\n'):
        methods_text = methods_text.rstrip('\n') + '\n\n\n'
    return before + methods_text + after


def patch_wine_py(root: Path, check: bool) -> PatchResult:
    wine_path = resolve_emulator_module(root, 'wine', 'batocera_launch/emulators/wine.py')
    if wine_path is None:
        return PatchResult('wine.py', 'NEEDS_UPDATE', 'Could not locate Wine emulator module under usr/lib/python3.*/site-packages')

    src = wine_path.read_text(encoding='utf-8').replace('\r\n', '\n')
    if MARKER in src:
        return PatchResult('wine.py', 'ALREADY_PATCHED', 'already patched', str(wine_path))

    # 1. Inject LGL helpers immediately before class Wine (and its decorators)
    cls_pat = re.compile(r'^(?=(?:@[A-Za-z_][^\n]*\n)*class\s+Wine\s*(?:\(|:))', re.MULTILINE)
    if not cls_pat.search(src):
        return PatchResult('wine.py', 'NEEDS_UPDATE', 'Anchor `class Wine` not found', str(wine_path))
    patched = cls_pat.sub(_WINE_HELPERS, src, count=1)

    # 2. Hotkey exit: parameterize self.system if still hardcoded to windows
    hk_pat = re.compile(r"""(['"])/usr/bin/batocera-wine\s+windows\s+stop\1""")
    if hk_pat.search(patched):
        patched = hk_pat.sub("f'/usr/bin/batocera-wine {self.system} stop'", patched, count=1)
    elif 'batocera-wine {self.system} stop' not in patched:
        return PatchResult('wine.py', 'NEEDS_UPDATE', 'Hotkey exit anchor not found in Wine', str(wine_path))

    # 3. Allow custom Wine systems (strip strict `if self.system != 'windows': raise ...` check if present)
    sys_guard_pat = re.compile(
        r"""^[ \t]*if\s+self\.system\s*!=\s*['"]windows['"]\s*:\s*\n[ \t]+raise\s+(?:[^\n(]+|\([^)]*\))[^\n]*\n+""",
        re.MULTILINE,
    )
    patched = sys_guard_pat.sub('', patched, count=1)

    # 4. Play command + rawinput env + DemulShooter config setup
    play_pat = re.compile(
        r"""^([ \t]*)return\s+Command\(\s*\[\s*(['"])batocera-wine\2\s*,\s*(?:(['"])windows\3|self\.system)\s*,\s*(['"])play\4\s*,\s*self\.rom\s*,?\s*\]\s*,\s*env\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\s*,?\s*\)""",
        re.MULTILINE,
    )
    m_play = play_pat.search(patched)
    if not m_play:
        return PatchResult('wine.py', 'NEEDS_UPDATE', 'Play `return Command([\'batocera-wine\', ..., \'play\', self.rom], env=...)` anchor not found', str(wine_path))

    ind, env_var = m_play.group(1), m_play.group(5)
    play_replacement = (
        f'{ind}if self.config.use_guns:\n'
        f'{ind}    _setup_lgl_guns(self.guns, self.metadata, str(self.config.rom), self.resolution)\n'
        f"{ind}    {env_var}['WINE_FORCE_RAWINPUT'] = '1'\n"
        f"{ind}    {env_var}['WINE_RAWMOUSE_COUNT'] = str(len(self.guns))\n"
        f'{ind}else:\n'
        f'{ind}    _remove_file_quiet(_LGL_GUN_CONFIG_PATH)\n\n'
        f"{ind}return Command(['batocera-wine', self.system, 'play', self.rom], env={env_var})"
    )
    patched = patched[:m_play.start()] + play_replacement + patched[m_play.end():]

    # 5. Lifecycle hooks on Wine class (detect conflict if upstream adds before_run/__aexit__)
    if re.search(r'^\s+async\s+def\s+(?:before_run|__aexit__)\b', patched, re.MULTILINE):
        return PatchResult('wine.py', 'NEEDS_UPDATE', 'Upstream Wine class now defines before_run or __aexit__; manual merge required', str(wine_path))

    wine_hooks = (
        '\n'
        '    async def before_run(self, command: Command, /) -> None:\n'
        '        await super().before_run(command)\n'
        '        _start_lgl_guns()\n\n'
        '    async def __aexit__(\n'
        '        self,\n'
        '        exc_type: type[BaseException] | None,\n'
        '        exc_value: BaseException | None,\n'
        '        traceback: _LglTracebackType | None,\n'
        '        /,\n'
        '    ) -> bool | None:\n'
        '        try:\n'
        '            return await super().__aexit__(exc_type, exc_value, traceback)\n'
        '        finally:\n'
        '            _stop_lgl_guns()\n'
    )
    patched = _insert_into_class_end(patched, 'Wine', wine_hooks)

    try:
        ast.parse(patched)
    except SyntaxError as exc:
        return PatchResult('wine.py', 'NEEDS_UPDATE', f'Generated syntax error: {exc}', str(wine_path))

    if check:
        return PatchResult('wine.py', 'WOULD_PATCH', 'valid anchors; ready to patch', str(wine_path))

    _write_lf(wine_path, patched)
    py_compile.compile(str(wine_path), doraise=True)
    return PatchResult('wine.py', 'PATCHED', 'patched and compiled', str(wine_path))


_XEMU_CONSTS = f"""{MARKER}
_XEMU_CHIHIRO_BIN = Path('/userdata/system/rgs/emulators/chihiro/xemu.AppImage')
_XEMU_LIGHTGUN_BIN = Path('/userdata/system/rgs/emulators/xemu/xemu.AppImage')
_XEMU_CHIHIRO_SAVES = (SAVES / 'chihiro') if 'SAVES' in globals() else Path('/userdata/saves/chihiro')


"""


def patch_xemu_py(root: Path, check: bool) -> PatchResult:
    xemu_path = resolve_emulator_module(root, 'xemu', 'batocera_launch/emulators/xemu.py')
    if xemu_path is None:
        return PatchResult('xemu.py', 'NEEDS_UPDATE', 'Could not locate Xemu emulator module under usr/lib/python3.*/site-packages')

    src = xemu_path.read_text(encoding='utf-8').replace('\r\n', '\n')
    if MARKER in src:
        return PatchResult('xemu.py', 'ALREADY_PATCHED', 'already patched', str(xemu_path))

    # 1. Inject LGL constants immediately before class Xemu
    cls_pat = re.compile(r'^(?=(?:@[A-Za-z_][^\n]*\n)*class\s+Xemu\s*(?:\(|:))', re.MULTILINE)
    if not cls_pat.search(src):
        return PatchResult('xemu.py', 'NEEDS_UPDATE', 'Anchor `class Xemu` not found', str(xemu_path))
    patched = cls_pat.sub(_XEMU_CONSTS, src, count=1)

    # 2. Ensure input.lightgun INI section
    if "'input.lightgun'" not in patched and '"input.lightgun"' not in patched:
        sec_pat = re.compile(r"""^([ \t]*)(['"]input\.bindings['"],\s*\n)""", re.MULTILINE)
        m_sec = sec_pat.search(patched)
        if not m_sec:
            return PatchResult('xemu.py', 'NEEDS_UPDATE', "Anchor `'input.bindings',` section not found", str(xemu_path))
        sec_ind = m_sec.group(1)
        patched = patched[:m_sec.end()] + f"{sec_ind}'input.lightgun',\n" + patched[m_sec.end():]

    # 3. Append Chihiro sys/sys.files overrides right after eeprom_path (leaves upstream Xbox values intact)
    eep_pat = re.compile(r"""^([ \t]*ini_config\.set\(\s*['"]sys\.files['"]\s*,\s*['"]eeprom_path['"][^\n]*\n)""", re.MULTILINE)
    m_eep = eep_pat.search(patched)
    if not m_eep:
        return PatchResult('xemu.py', 'NEEDS_UPDATE', "Anchor `ini_config.set('sys.files', 'eeprom_path', ...)` not found", str(xemu_path))
    eep_ind = re.match(r'^([ \t]*)', m_eep.group(1)).group(1)
    chihiro_block = (
        f"{eep_ind}is_chihiro = self.system == 'chihiro'\n"
        f"{eep_ind}is_chihiro_squash = is_chihiro and self.rom.suffix != '.iso'\n"
        f'{eep_ind}effective_saves_dir = _XEMU_CHIHIRO_SAVES if is_chihiro_squash else self.saves_dir\n'
        f'{eep_ind}if is_chihiro:\n'
        f"{eep_ind}    ini_config.set('sys', 'mem_limit', '\"128\"')\n"
        f'{eep_ind}    if is_chihiro_squash:\n'
        f"{eep_ind}        ini_config.set('sys.files', 'flashrom_path', '\"/userdata/bios/chihiro/chihiro_xbox_bios.bin\"')\n"
        f"{eep_ind}        ini_config.set('sys.files', 'hdd_path', '\"/userdata/saves/chihiro/xbox_hdd.qcow2\"')\n"
        f"{eep_ind}        ini_config.set('sys.files', 'eeprom_path', '\"/userdata/saves/chihiro/xemu_eeprom.bin\"')\n"
        f'{eep_ind}    else:\n'
        f"{eep_ind}        ini_config.set('sys.files', 'flashrom_path', '\"/userdata/bios/cerbios.bin\"')\n"
    )
    patched = patched[:m_eep.end()] + chihiro_block + patched[m_eep.end():]

    # 4. Append lightgun input.bindings block right after the stock controller binding for-loop
    bind_pat = re.compile(
        r"""^([ \t]*)(for\s+[^\n]*\n[ \t]+ini_config\.set\(\s*['"]input\.bindings['"]\s*,\s*f?['"]port[^\n]*\n)""",
        re.MULTILINE,
    )
    m_bind = bind_pat.search(patched)
    if not m_bind:
        return PatchResult('xemu.py', 'NEEDS_UPDATE', "Anchor `input.bindings` controller loop not found", str(xemu_path))
    b_ind = m_bind.group(1)
    lg_bind_block = (
        f'{b_ind}for i in range(1, 5):\n'
        f"{b_ind}    ini_config.remove_option('input.bindings', f'port{{i}}_driver')\n"
        f'{b_ind}if self.config.use_guns:\n'
        f'{b_ind}    for i in range(1, 5):\n'
        f"{b_ind}        ini_config.remove_option('input.bindings', f'port{{i}}')\n"
        f"{b_ind}        ini_config.set('input.bindings', f'port{{i}}_driver', '\"usb-xbox-lightgun\"')\n"
    )
    patched = patched[:m_bind.end()] + lg_bind_block + patched[m_bind.end():]

    # 5. Pre-Command Chihiro HDD creation + AppImage selection
    cmd_pat = re.compile(
        r"""^([ \t]*)return\s+Command\((?:[ \t]*\n([ \t]*)|[ \t]*)\[\s*([^,\]]+?)\s*(,\s*['"]-config_path['"])""",
        re.MULTILINE,
    )
    m_cmd = cmd_pat.search(patched)
    if not m_cmd:
        return PatchResult('xemu.py', 'NEEDS_UPDATE', 'Anchor `return Command([..., \'-config_path\'` not found', str(xemu_path))
    c_ind, arg_ind, orig_bin, rest = m_cmd.group(1), m_cmd.group(2), m_cmd.group(3), m_cmd.group(4)
    pre_cmd = (
        f"{c_ind}if is_chihiro_squash and not (effective_saves_dir / 'xbox_hdd.qcow2').exists():\n"
        f'{c_ind}    effective_saves_dir.mkdir(parents=True, exist_ok=True)\n'
        f"{c_ind}    if Path('/usr/share/xemu/data/xbox_hdd.qcow2').is_file():\n"
        f"{c_ind}        shutil.copyfile('/usr/share/xemu/data/xbox_hdd.qcow2', effective_saves_dir / 'xbox_hdd.qcow2')\n\n"
        f'{c_ind}if is_chihiro_squash and _XEMU_CHIHIRO_BIN.exists():\n'
        f'{c_ind}    _lgl_xemu_bin = _XEMU_CHIHIRO_BIN\n'
        f'{c_ind}elif self.config.use_guns and _XEMU_LIGHTGUN_BIN.exists():\n'
        f'{c_ind}    _lgl_xemu_bin = _XEMU_LIGHTGUN_BIN\n'
        f'{c_ind}else:\n'
        f'{c_ind}    _lgl_xemu_bin = {orig_bin}\n\n'
        + (
            f'{c_ind}return Command(\n{arg_ind}[_lgl_xemu_bin{rest}'
            if arg_ind is not None
            else f'{c_ind}return Command([_lgl_xemu_bin{rest}'
        )
    )
    patched = patched[:m_cmd.start()] + pre_cmd + patched[m_cmd.end():]

    try:
        ast.parse(patched)
    except SyntaxError as exc:
        return PatchResult('xemu.py', 'NEEDS_UPDATE', f'Generated syntax error: {exc}', str(xemu_path))

    if check:
        return PatchResult('xemu.py', 'WOULD_PATCH', 'valid anchors; ready to patch', str(xemu_path))

    _write_lf(xemu_path, patched)
    py_compile.compile(str(xemu_path), doraise=True)
    return PatchResult('xemu.py', 'PATCHED', 'patched and compiled', str(xemu_path))


def _sinden_override_block(ind: str) -> str:
    return (
        f'{ind}{MARKER} post-case recoil override (true single shot 100 / auto 40)\n'
        f'{ind}RECOIL_MODE=$(batocera-settings-get controllers.guns.recoil)\n'
        f'{ind}case "${{RECOIL_MODE}}" in\n'
        f'{ind}    "machinegun")\n'
        f'{ind}\tRECOIL_ENABLED=1\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=1\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=100\n'
        f'{ind}\tRECOIL_STRENGTH=100\n'
        f'{ind}\tRECOIL_STARTDELAY=1\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}    "machinegun-quiet")\n'
        f'{ind}\tRECOIL_ENABLED=1\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=1\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=100\n'
        f'{ind}\tRECOIL_STRENGTH=40\n'
        f'{ind}\tRECOIL_STARTDELAY=1\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}    "mixed")\n'
        f'{ind}\tRECOIL_ENABLED=1\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=1\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=100\n'
        f'{ind}\tRECOIL_STRENGTH=40\n'
        f'{ind}\tRECOIL_STARTDELAY=25\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}    "gun"|"single")\n'
        f'{ind}\tRECOIL_ENABLED=1\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=0\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=100\n'
        f'{ind}\tRECOIL_STRENGTH=40\n'
        f'{ind}\tRECOIL_STARTDELAY=150\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}    "gun-quiet"|"single-quiet")\n'
        f'{ind}\tRECOIL_ENABLED=1\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=0\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=40\n'
        f'{ind}\tRECOIL_STRENGTH=40\n'
        f'{ind}\tRECOIL_STARTDELAY=150\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}    *)\n'
        f'{ind}\tRECOIL_ENABLED=0\n'
        f'{ind}\tRECOIL_NORMALORREPEAT=0\n'
        f'{ind}\tRECOIL_SINGLE_STRENGTH=100\n'
        f'{ind}\tRECOIL_STRENGTH=40\n'
        f'{ind}\tRECOIL_STARTDELAY=150\n'
        f'{ind}\tRECOIL_PULSEDELAY=10\n'
        f'{ind}    ;;\n'
        f'{ind}esac\n'
    )


def patch_sinden_add(root: Path, check: bool) -> PatchResult:
    sinden_add = root / 'usr/bin/virtual-sindenlightgun-add'
    if not sinden_add.is_file():
        return PatchResult('virtual-sindenlightgun-add', 'NEEDS_UPDATE', f'Missing {sinden_add}', str(sinden_add))

    src = sinden_add.read_text(encoding='utf-8').replace('\r\n', '\n')
    if MARKER in src:
        return PatchResult('virtual-sindenlightgun-add', 'ALREADY_PATCHED', 'already patched', str(sinden_add))

    sed_pat = re.compile(r'^([ \t]*)(sed\b[^\n]*key="EnableRecoil"[^\n]*)$', re.MULTILINE)
    matches = list(sed_pat.finditer(src))
    if len(matches) != 1:
        return PatchResult(
            'virtual-sindenlightgun-add',
            'NEEDS_UPDATE',
            f'Expected 1 `sed ... key="EnableRecoil"` line, found {len(matches)}',
            str(sinden_add),
        )

    m = matches[0]
    ind, sed_line = m.group(1), m.group(2)
    override_block = _sinden_override_block(ind)
    extra_sed = ''
    if 'key="RecoilStrength"' not in src:
        extra_sed = (
            f"\n{ind}sed -i -e s+'\\(key=\"RecoilStrength\"[ ]*value=\"\\)[^\"]*\"'+'\\1'${{RECOIL_SINGLE_STRENGTH}}'\"'+ \"${{CONFIGFILE}}\" # no exit for that"
        )

    patched = src[:m.start()] + override_block + f'{ind}{sed_line}{extra_sed}' + src[m.end():]

    if os.name == 'posix' and shutil.which('bash'):
        res = subprocess.run(['bash', '-n'], input=patched, text=True, capture_output=True)
        if res.returncode != 0:
            return PatchResult('virtual-sindenlightgun-add', 'NEEDS_UPDATE', f'bash -n failed: {res.stderr.strip()}', str(sinden_add))

    if check:
        return PatchResult('virtual-sindenlightgun-add', 'WOULD_PATCH', 'valid anchor; ready to patch', str(sinden_add))

    _write_lf(sinden_add, patched, mode=0o755)
    return PatchResult('virtual-sindenlightgun-add', 'PATCHED', 'patched and syntax-checked', str(sinden_add))


def _run_safe(name: str, fn, *args) -> PatchResult:
    try:
        return fn(*args)
    except Exception as exc:
        return PatchResult(name, 'NEEDS_UPDATE', f'{type(exc).__name__}: {exc}')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Idempotent LGL compatibility patcher for Batocera v45+')
    parser.add_argument('--root', default='/', help='Target root filesystem (default: /)')
    parser.add_argument('--check', action='store_true', help='Dry-run check only; do not modify files')
    parser.add_argument('--strict', action='store_true', help='Exit 1 if any patch reports NEEDS_UPDATE')
    parser.add_argument('--json', action='store_true', help='Print machine-readable JSON summary to stdout')
    args = parser.parse_args(argv)

    root = Path(args.root)
    log_file = DEFAULT_LOG if (root == Path('/') and not args.check and os.name == 'posix') else None
    quiet = args.json

    _log(f'{"Checking" if args.check else "Applying"} LGL Batocera patches under root={root}', log_file, quiet=quiet)

    results = [
        _run_safe('emulatorlauncher', ensure_emulatorlauncher_symlink, root, args.check),
        _run_safe('batocera-wine-guns', ensure_wine_guns_helper, root, args.check),
        _run_safe('wine.py', patch_wine_py, root, args.check),
        _run_safe('xemu.py', patch_xemu_py, root, args.check),
        _run_safe('virtual-sindenlightgun-add', patch_sinden_add, root, args.check),
    ]

    for r in results:
        loc = f' ({r.path})' if r.path else ''
        _log(f'  [{r.status}] {r.name}: {r.detail}{loc}', log_file, quiet=quiet)

    warnings: list[str] = []
    if root == Path('/') and os.name == 'posix':
        for ov in (Path('/boot/boot/overlay'), Path('/boot/overlay')):
            if ov.exists():
                w = f'WARNING: {ov} exists and may shadow Batocera system files — run post_upgrade_check.py --fix'
                warnings.append(w)
                _log(w, log_file, quiet=quiet)
        rgs_cfg = Path('/userdata/system/services/rgs_config')
        if rgs_cfg.is_file():
            try:
                if 'batocera-save-overlay' in rgs_cfg.read_text(encoding='utf-8', errors='replace'):
                    w = f'WARNING: {rgs_cfg} contains batocera-save-overlay (v43 regression!) — run post_upgrade_check.py --fix'
                    warnings.append(w)
                    _log(w, log_file, quiet=quiet)
            except Exception:
                pass
        if not args.check:
            sinden_recoil_py = next(
                (p for p in (Path('/userdata/system/lgl_v45_patches/sinden_recoil.py'), Path('/userdata/system/sinden_recoil/sinden_recoil.py')) if p.is_file()),
                None,
            )
            if sinden_recoil_py is not None:
                try:
                    subprocess.run([sys.executable, str(sinden_recoil_py), 'apply-default'], check=False)
                except Exception as exc:
                    w = f'WARNING: sinden_recoil.py apply-default failed: {exc}'
                    warnings.append(w)
                    _log(w, log_file, quiet=quiet)

    needs_update = any(r.status == 'NEEDS_UPDATE' for r in results)

    if args.json:
        print(json.dumps({'results': [asdict(r) for r in results], 'warnings': warnings}, indent=2))
    else:
        _log('Patch pass complete' + (' (some patches NEED UPDATE)' if needs_update else ' cleanly'), log_file, quiet=quiet)

    return 1 if (args.strict and needs_update) else 0


if __name__ == '__main__':
    raise SystemExit(main())
