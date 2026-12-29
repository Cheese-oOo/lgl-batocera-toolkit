#!/usr/bin/env python3
"""Generate EmulationStation custom lightgun franchise/theme playlists (.cfg).

Works directly on Batocera (/userdata/roms) or over SMB/WSL against a Batocera
SHARE folder. Uses both filenames and gamelist.xml titles so MAME, console,
Wine/.wsquashfs, and SquashFS ports are grouped together across systems.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

# Utility/demo folders never treated as lightgun game collections
EXCLUDED_SYSTEMS = {
    "+rgs",
    "rgs",
    "colortvgame",
    "gba",
    "mrboom",
    "odcommander",
    "pcengine",
    "prboom",
    "sdlpop",
    "cannonball",
    "devilutionx",
    "flash",
    "flatpak",
    "iortcw",
    "moonlight",
    "neogeo",
    "steam",
    "xash3d_fwgs",
    "namco357",
}

# Bundled Batocera stock demos inside lightgun systems
EXCLUDED_REL_FILES = {
    "c64|fix_it_felix_64.d64",
    "megadrive|Old-Towers.bin",
    "nes|2048 (tsone).nes",
    "snes|DonkeyKongClassic (Shiru).smc",
    "pygame|retrotrivia/retrotrivia.pygame",
}

# Pre-existing LGL/Batocera custom collections we never collide with
PROTECTED_COLLECTION_FILES = {
    "custom-3players.cfg",
    "custom-4players.cfg",
    "custom-arcade-classics.cfg",
    "custom-arcade-killer.cfg",
    "custom-beatemup.cfg",
    "custom-fighting.cfg",
    "custom-platform.cfg",
    "custom-puzzle.cfg",
    "custom-run-and-gun.cfg",
    "custom-shumps-horizontal.cfg",
    "custom-shumps-vertical.cfg",
    "custom-sports.cfg",
}

IGNORED_MEDIA_DIRS = {
    "images",
    "videos",
    "manuals",
    "marquee",
    "media",
    "downloaded_images",
    "bezels",
    "saves",
    ".zfs",
}

ARCADE_SYSTEMS = {
    "adrenaline",
    "arcadepc",
    "atomiswave",
    "chihiro",
    "fbneo",
    "globalvr",
    "hikaru",
    "konami573",
    "konamigq",
    "konamigv",
    "konamipc",
    "lindbergh",
    "mame",
    "model2",
    "model3",
    "namco10",
    "namco12",
    "namco2x6",
    "namco3xx",
    "namcoes3",
    "naomi",
    "rawthrills",
    "segaalls",
    "segaer",
    "seganu",
    "segare",
    "segarw",
    "singe",
    "typex",
    "typex2",
    "unis",
    "zn1",
}

KNOWN_ARCADE_BIOS_OR_DEVICES = {
    "acpsx",
    "awbios",
    "bubsys",
    "cchip",
    "coh1000a",
    "cpzn1",
    "cpzn2",
    "cvs",
    "decocass",
    "f355bios",
    "hd44780",
    "hikaru",
    "hng64",
    "hod2bios",
    "isgsm",
    "iteagle",
    "konamigx",
    "megaplay",
    "megatech",
    "midssio",
    "model1io2",
    "namcoc67",
    "namcoc68",
    "namcoc69",
    "namcoc70",
    "namcoc75",
    "naomi",
    "naomi2",
    "neogeo",
    "nmk004",
    "nss",
    "pgm",
    "playch10",
    "qsound",
    "segabill",
    "skns",
    "sys573",
    "taitotz",
    "tms32032",
    "tps",
    "ym2608",
}

DEFAULT_SYSTEM_EXTENSIONS: dict[str, set[str]] = {
    "3do": {".chd", ".cue", ".iso"},
    "adrenaline": {".pc", ".wsquashfs", ".wine"},
    "amstradcpc": {".7z", ".cdt", ".dsk", ".m3u", ".sna", ".tap", ".voc", ".zip"},
    "arcadepc": {".pc", ".wsquashfs", ".wine"},
    "atari2600": {".7z", ".a26", ".bin", ".zip"},
    "atari7800": {".7z", ".a78", ".bin", ".zip"},
    "atari800": {".7z", ".a52", ".atr", ".atx", ".bin", ".car", ".cas", ".cdm", ".m3u", ".rom", ".xex", ".xfd", ".zip"},
    "atomiswave": {".7z", ".bin", ".chd", ".dat", ".lst", ".zip"},
    "c64": {".7z", ".crt", ".d64", ".d71", ".d81", ".g64", ".m3u", ".nib", ".prg", ".t64", ".tap", ".zip"},
    "chihiro": {".bin", ".iso", ".squashfs"},
    "dreamcast": {".cdi", ".chd", ".cue", ".gdi", ".m3u"},
    "fbneo": {".7z", ".zip"},
    "globalvr": {".pc", ".wsquashfs", ".wine"},
    "gx4000": {".7z", ".cpr", ".dsk", ".m3u", ".zip"},
    "hikaru": {".7z", ".zip"},
    "konami573": {".7z", ".zip"},
    "konamigq": {".7z", ".zip"},
    "konamigv": {".7z", ".zip"},
    "konamipc": {".pc", ".wsquashfs", ".wine"},
    "lindbergh": {".game", ".squashfs"},
    "mame": {".7z", ".zip"},
    "mastersystem": {".7z", ".bin", ".sms", ".zip"},
    "megadrive": {".7z", ".bin", ".gen", ".md", ".sg", ".smd", ".zip"},
    "model2": {".7z", ".wsquashfs", ".zip"},
    "model3": {".7z", ".zip"},
    "msx1": {".7z", ".cas", ".dsk", ".m3u", ".mx1", ".ogv", ".openmsx", ".rom", ".zip"},
    "namco10": {".7z", ".zip"},
    "namco12": {".7z", ".zip"},
    "namco2x6": {".acgame"},
    "namco3xx": {".squashfs"},
    "namcoes3": {".pc", ".wsquashfs", ".wine"},
    "naomi": {".7z", ".bin", ".dat", ".lst", ".zip"},
    "nes": {".7z", ".nes", ".unf", ".unif", ".zip"},
    "ps2": {".bin", ".chd", ".cso", ".dump", ".gz", ".img", ".iso", ".m3u", ".mdf", ".nrg", ".zso"},
    "psx": {".cbn", ".ccd", ".chd", ".cue", ".img", ".iso", ".m3u", ".mdf", ".pbp", ".toc"},
    "pygame": {".pygame"},
    "rawthrills": {".game", ".pc", ".squashfs", ".wine", ".wsquashfs"},
    "saturn": {".ccd", ".chd", ".cue", ".iso", ".m3u", ".mds", ".zip"},
    "segaalls": {".pc", ".wsquashfs", ".wine"},
    "segacd": {".chd", ".cue", ".iso", ".m3u"},
    "segaer": {".pc", ".wsquashfs", ".wine"},
    "seganu": {".pc", ".wsquashfs", ".wine"},
    "segare": {".pc", ".wsquashfs", ".wine"},
    "segarw": {".pc", ".wsquashfs", ".wine"},
    "singe": {".daphne", ".squashfs"},
    "snes": {".7z", ".bsx", ".dx2", ".fig", ".gd3", ".gd7", ".sfc", ".smc", ".swc", ".zip"},
    "typex": {".pc", ".wsquashfs", ".wine"},
    "typex2": {".pc", ".wsquashfs", ".wine"},
    "unis": {".pc", ".wsquashfs", ".wine"},
    "wii": {".ciso", ".dol", ".elf", ".gcm", ".gcz", ".iso", ".json", ".m3u", ".rvz", ".wad", ".wbfs"},
    "windows": {".exe", ".pc", ".wine", ".wsquashfs", ".wtgz"},
    "xbox": {".chd", ".iso", ".squashfs", ".xiso"},
    "zn1": {".7z", ".zip"},
}

MODERN_SYSTEMS = {
    "adrenaline",
    "arcadepc",
    "chihiro",
    "globalvr",
    "konamipc",
    "lindbergh",
    "namco3xx",
    "namcoes3",
    "rawthrills",
    "segaalls",
    "segaer",
    "seganu",
    "segare",
    "segarw",
    "typex",
    "typex2",
    "unis",
    "windows",
}


@dataclass(frozen=True)
class RomEntry:
    sys: str
    rel: str
    cfg_path: str
    stem: str
    name: str
    hay: str


@dataclass(frozen=True)
class PlaylistRule:
    playlist_id: str
    title: str
    matcher: Callable[[RomEntry], bool]


PLAYLIST_RULES: list[PlaylistRule] = [
    PlaylistRule(
        "time-crisis",
        "Time Crisis",
        lambda g: bool(re.search(r"\btime crisis\b|\bcrisis zone\b|\brazing storm\b|timecrs|crszone", g.hay, re.I)),
    ),
    PlaylistRule(
        "house-of-the-dead",
        "House of the Dead",
        lambda g: bool(re.search(r"house of the dead|\bhotd", g.hay, re.I)),
    ),
    PlaylistRule(
        "virtua-cop",
        "Virtua Cop",
        lambda g: bool(re.search(r"\bvirtua cop\b|\bvcop", g.hay, re.I)),
    ),
    PlaylistRule(
        "point-blank",
        "Point Blank",
        lambda g: bool(re.search(r"\bpoint blank\b|ptblank|gunbulet|gunvari|\bghoul panic\b", g.hay, re.I)),
    ),
    PlaylistRule(
        "lethal-enforcers",
        "Lethal Enforcers",
        lambda g: bool(re.search(r"\blethal enforcers\b|\blethalen\b|\ble2\.zip", g.hay, re.I)),
    ),
    PlaylistRule(
        "big-buck-hunting",
        "Big Buck & Hunting",
        lambda g: bool(
            re.search(
                r"\bbig buck\b|\bbuck fever\b|\bdeer\b|\bextreme hunting\b|\bremington\b|\bpheasants\b"
                r"|\btrophy hunting\b|\bturkey\b|\bduck hunt|\bduckhunting|\bprimeval hunt\b|\bclay\b|\bclaybust"
                r"|\bskeet\b|\bsafari hunt\b|\bwing shooting\b|\bsports shooting\b|\btriple hunt\b"
                r"|\bchicken (?:blaster|riot|shoot)\b|\bmoorh(?:en|uhn)\b|\bgoosebusters\b|\branger mission\b"
                r"|\bmarksman shooting\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "operation-wolf",
        "Operation Wolf",
        lambda g: bool(re.search(r"\boperation (?:wolf|thunderbolt|tiger)\b|\bopwolf|\bothunder|\boptiger", g.hay, re.I)),
    ),
    PlaylistRule(
        "resident-evil",
        "Resident Evil",
        lambda g: bool(re.search(r"\bresident evil\b|\bgun survivor 2\b|\bbiohazard\b", g.hay, re.I)),
    ),
    PlaylistRule(
        "area-51",
        "Area 51 & Maximum Force",
        lambda g: bool(re.search(r"\barea 51\b|\bmaximum force\b|\ba51mx|\bmaxforce", g.hay, re.I)),
    ),
    PlaylistRule(
        "ghost-squad",
        "Ghost Squad",
        lambda g: bool(re.search(r"\bghost squad\b|\boperation g\.h\.o\.s\.t|\btarget bravo\b", g.hay, re.I)),
    ),
    PlaylistRule(
        "gunblade-la-machineguns",
        "Gunblade NY & L.A. Machineguns",
        lambda g: bool(re.search(r"\bgunblade\b|\bl\.?a\.? machineguns\b|\blamachin", g.hay, re.I)),
    ),
    PlaylistRule(
        "jurassic-park",
        "Jurassic Park & Dinos",
        lambda g: bool(re.search(r"\bjurassic park\b|\bjpark\b|\blostwsga\b|\bdino strike\b|\bprimeval hunt\b", g.hay, re.I)),
    ),
    PlaylistRule(
        "aliens-terminator",
        "Aliens & Terminator",
        lambda g: bool(re.search(r"\balien 3\b|\baliens (?:armageddon|extermination)\b|\bterminator\b|\bt2 : the arcade", g.hay, re.I)),
    ),
    PlaylistRule(
        "american-laser-games",
        "American Laser Games & FMV",
        lambda g: g.sys == "singe"
        or bool(
            re.search(
                r"\bmad dog\b|\bcrime patrol\b|\bdrug wars\b|\bfast draw showdown\b|\blast bounty hunter\b"
                r"|\bwho shot johnny rock\b|\bspace pirates\b|\bshootout at old tucson\b|\bcorpse killer\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "zombies-horror",
        "Zombies & Horror",
        lambda g: bool(
            re.search(
                r"house of the dead|\bhotd|\bresident evil\b|\bgun survivor 2\b|\bvampire night\b|\bevil night\b"
                r"|\bcrypt killer\b|\bsilent hill\b|\bcastlevania\b|\bcarnevil\b|\bchiller\b|\bbeast busters\b"
                r"|\bzombie|\bdark escape\b|\bhaunted museum\b|\bfrightfearland\b|\bcorpse killer\b|\bdead space\b"
                r"|\bnight hunter\b|\bakuma mortis\b|\bghoul panic\b|\bgolly! ghost|\blaser ghost\b|\bghost hunter\b"
                r"|\bghost ?busters\b|\bluigi's mansion\b|\bmanic panic ghosts\b|\bdeath crimson\b|\bdeath live\b"
                r"|\bmaze of the kings\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "wild-west",
        "Wild West",
        lambda g: bool(
            re.search(
                r"\bwild gunman\b|\bwild west\b|\bwestern heroes\b|\bspaghetti western\b|\bgunslinger|\bgunfighter\b"
                r"|\bmad dog\b|\bfast draw\b|\blast bounty hunter\b|\bshootout at old tucson\b|\bbilly the kid\b"
                r"|\bbank panic\b|\bbang!|\bcheyenne\b|\bshowdown\b|\bwanted\b|\blone ranger\b|\blethal enforcers ii\b"
                r"|\ble2\.zip|\bindian attack\b|\bbig town shoot out\b|\bmedaru no gunman\b|\btin star\b"
                r"|\bgunfight 3 in 1\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "movies-and-tv",
        "Movies, TV & Anime Tie-Ins",
        lambda g: bool(
            re.search(
                r"\balien 3\b|\baliens (?:armageddon|extermination)\b|\bterminator\b|\bt2 : the arcade|\bjurassic park\b"
                r"|\bjpark\b|\blostwsga\b|\bstar wars\b|\bempire strikes back\b|\bdie hard\b|\bghost ?busters\b"
                r"|\bmen in black\b|\bmission:? impossible\b|\btransformers\b|\btomb raider\b|\brambo\b|\bjudge dredd\b"
                r"|\bdemolition man\b|\bequipo a\b|\bhunt for red october\b|\bgolgo 13\b|\blupin\b|\bgundam\b"
                r"|\bcobra: the arcade\b|\blone ranger\b|\battack of the movies\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "shooting-galleries",
        "Shooting Galleries & Mini-Games",
        lambda g: bool(
            re.search(
                r"\bpoint blank\b|ptblank|gunbulet|gunvari|\bghoul panic\b|\bmighty hits\b|\bzero point\b"
                r"|\bshooting (?:gallery|range|arcade|master)\b|\btrick shooting\b|\bhogan's alley\b|\bpolice trainer\b"
                r"|\breload\b|\btop shot arcade\b|\btarget hits\b|\bcarnival king\b|\bcocoto\b|\bwicked monsters blast\b"
                r"|\bgashaaaan\b|\bnerf\b|\bmusic gungun|\bfruit ninja\b|\bblock king\b|\begg venture\b"
                r"|\bcritter crusher\b|\bmallet madness\b|\bhit marmot\b|\blink's crossbow\b|\bone shot one kill\b"
                r"|\bsharpshooter\b|\bcrackshot\b|\bhit 'n miss\b|\brapid fire\b|\btickee tickats\b"
                r"|\bbarnyard blaster\b|\bbug hunt\b|\bbug busters\b|\bbullseye\b|\bthe gun shooting\b|\bmenacer\b"
                r"|\bkdeadeye\b|\bdead eye\b|\bgunmania\b",
                g.hay,
                re.I,
            )
        ),
    ),
    PlaylistRule(
        "modern-hd-arcade",
        "Modern HD Arcade & PC",
        lambda g: g.sys in MODERN_SYSTEMS or (g.sys == "model2" and g.rel.lower().endswith(".wsquashfs")),
    ),
]


def load_es_system_extensions(es_cfg_dir: Path | None) -> dict[str, set[str]]:
    ext_map: dict[str, set[str]] = {k: set(v) for k, v in DEFAULT_SYSTEM_EXTENSIONS.items()}
    cfg_files: list[Path] = []
    sys_es_cfg = Path("/usr/share/emulationstation/es_systems.cfg")
    if sys_es_cfg.is_file():
        cfg_files.append(sys_es_cfg)
    if es_cfg_dir and es_cfg_dir.is_dir():
        cfg_files.extend(sorted(es_cfg_dir.glob("es_systems_*.cfg")))

    for cfg in cfg_files:
        try:
            tree = ET.parse(cfg)
        except Exception:
            continue
        for sys_el in tree.findall(".//system"):
            name = (sys_el.findtext("name") or "").strip()
            exts = (sys_el.findtext("extension") or "").strip()
            if name and exts:
                ext_map[name] = {e.lower() for e in exts.split() if e.startswith(".")}
    return ext_map


def load_arcade_metadata(xml_path: Path | None = None) -> tuple[dict[str, str], set[str]]:
    names: dict[str, str] = {}
    bios_or_dev: set[str] = set(KNOWN_ARCADE_BIOS_OR_DEVICES)
    candidates = [xml_path] if xml_path else [Path("/usr/share/emulationstation/resources/arcaderoms.xml")]
    for p in candidates:
        if not p or not p.is_file():
            continue
        try:
            for _, elem in ET.iterparse(p, events=("end",)):
                if elem.tag == "rom":
                    rid = elem.attrib.get("id", "")
                    if rid:
                        if elem.attrib.get("device") == "true" or elem.attrib.get("bios") == "true":
                            bios_or_dev.add(rid)
                        elif "name" in elem.attrib:
                            names[rid] = elem.attrib["name"]
                    elem.clear()
        except Exception:
            pass
    return names, bios_or_dev


def load_gamelist(sys_dir: Path) -> tuple[set[str], dict[str, str]]:
    hidden: set[str] = set()
    names: dict[str, str] = {}
    gl_path = sys_dir / "gamelist.xml"
    if not gl_path.is_file():
        return hidden, names
    try:
        tree = ET.parse(gl_path)
    except Exception:
        return hidden, names
    for game_el in tree.findall(".//game"):
        raw_path = (game_el.findtext("path") or "").strip()
        if not raw_path:
            continue
        rel = raw_path[2:] if raw_path.startswith("./") else raw_path
        rel_key = rel.replace("\\", "/").lower()
        hid_txt = (game_el.findtext("hidden") or "").strip().lower()
        if hid_txt == "true":
            hidden.add(rel_key)
        nm = (game_el.findtext("name") or "").strip()
        if nm:
            names[rel_key] = nm
    return hidden, names


def scan_roms(roms_dir: Path, ext_map: dict[str, set[str]], arcade_names: dict[str, str], bios_or_dev: set[str]) -> list[RomEntry]:
    entries: list[RomEntry] = []
    if not roms_dir.is_dir():
        raise FileNotFoundError(f"ROMs directory not found: {roms_dir}")

    for sys_entry in sorted(roms_dir.iterdir(), key=lambda p: p.name.lower()):
        if not sys_entry.is_dir():
            continue
        sys_name = sys_entry.name
        if sys_name in EXCLUDED_SYSTEMS or sys_name.startswith("."):
            continue
        exts = ext_map.get(sys_name)
        if not exts:
            continue

        hidden, gl_names = load_gamelist(sys_entry)
        is_arcade = sys_name in ARCADE_SYSTEMS

        def walk_dir(cur_dir: Path, rel_prefix: str) -> None:
            try:
                children = sorted(cur_dir.iterdir(), key=lambda p: p.name.lower())
            except OSError:
                return
            for item in children:
                fname = item.name
                if fname.lower() in IGNORED_MEDIA_DIRS or fname.startswith("."):
                    continue
                rel = f"{rel_prefix}/{fname}" if rel_prefix else fname
                rel_lower = rel.lower()
                ext = item.suffix.lower()

                if item.is_dir():
                    if ext in exts:
                        if rel_lower in hidden or f"{sys_name}|{rel}" in EXCLUDED_REL_FILES:
                            continue
                        stem = item.stem
                        dname = gl_names.get(rel_lower) or stem
                        entries.append(
                            RomEntry(
                                sys=sys_name,
                                rel=rel,
                                cfg_path=f"./roms/{sys_name}/{rel}",
                                stem=stem,
                                name=dname,
                                hay=f"{sys_name} | {dname} | {stem} | {rel}".lower(),
                            )
                        )
                    else:
                        # Skip MAME/FBNeo CHD directories matching a .zip/.7z sibling
                        if (cur_dir / f"{fname}.zip").exists() or (cur_dir / f"{fname}.7z").exists():
                            continue
                        walk_dir(item, rel)
                else:
                    if ext not in exts:
                        continue
                    if rel_lower in hidden or f"{sys_name}|{rel}" in EXCLUDED_REL_FILES:
                        continue
                    # Skip raw Policenauts multi-disc CHDs when .m3u exists
                    if sys_name == "psx" and re.match(r"^Policenauts \(Japan\) \(Disc \d\)", rel, re.I):
                        continue
                    if sys_name == "saturn" and re.match(r"^Policenauts \(English\)/POLICENAUTS_\d", rel, re.I):
                        continue
                    stem = item.stem
                    if is_arcade and stem in bios_or_dev:
                        continue
                    dname = gl_names.get(rel_lower) or (arcade_names.get(stem) if is_arcade else None) or stem
                    entries.append(
                        RomEntry(
                            sys=sys_name,
                            rel=rel,
                            cfg_path=f"./roms/{sys_name}/{rel}",
                            stem=stem,
                            name=dname,
                            hay=f"{sys_name} | {dname} | {stem} | {rel}".lower(),
                        )
                    )

        walk_dir(sys_entry, "")

    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Batocera EmulationStation custom lightgun playlists.")
    parser.add_argument("--roms-dir", default="/userdata/roms", help="Path to Batocera roms folder (default: /userdata/roms)")
    parser.add_argument(
        "--out-dir",
        default="/userdata/system/configs/emulationstation/collections",
        help="Output collections directory (default: /userdata/system/configs/emulationstation/collections)",
    )
    parser.add_argument("--es-dir", default=None, help="Optional EmulationStation config directory to read es_systems_*.cfg")
    parser.add_argument("--dry-run", action="store_true", help="Preview playlist counts without writing files")
    args = parser.parse_args(argv)

    roms_dir = Path(args.roms_dir)
    out_dir = Path(args.out_dir)
    es_dir = Path(args.es_dir) if args.es_dir else (out_dir.parent if out_dir.name == "collections" else None)

    ext_map = load_es_system_extensions(es_dir)
    arcade_names, bios_or_dev = load_arcade_metadata()
    games = scan_roms(roms_dir, ext_map, arcade_names, bios_or_dev)

    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for rule in PLAYLIST_RULES:
        fn = f"custom-{rule.playlist_id}.cfg"
        if fn.lower() in PROTECTED_COLLECTION_FILES:
            raise RuntimeError(f"Refusing to overwrite protected collection file: {fn}")

        seen: set[str] = set()
        matched: list[RomEntry] = []
        for g in games:
            if not rule.matcher(g) or g.cfg_path in seen:
                continue
            seen.add(g.cfg_path)
            matched.append(g)

        matched.sort(key=lambda g: (g.name.lower(), g.sys, g.rel))
        if len(matched) < 2:
            print(f"SKIP {fn:36s} ({len(matched)} game - minimum 2 required)")
            continue

        if not args.dry_run:
            target = out_dir / fn
            payload = "\n".join(g.cfg_path for g in matched) + "\n"
            with target.open("w", encoding="utf-8", newline="\n") as f:
                f.write(payload)

        written += 1
        verb = "WOULD WRITE" if args.dry_run else "WROTE"
        print(f"{verb} {fn:36s} {len(matched):3d} games  ({rule.title})")

    print(f"\nScanned {len(games)} lightgun ROMs; {'previewed' if args.dry_run else 'wrote'} {written} playlist(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
