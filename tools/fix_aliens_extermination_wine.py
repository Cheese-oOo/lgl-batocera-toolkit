#!/usr/bin/env python3
"""Fix Aliens: Extermination (Global VR / TeknoParrot) under Wine on Batocera.

Addresses three issues that prevent the LGL .wsquashfs build from running cleanly
under Wine (especially on Batocera v43-v45 / x86_64 & PS5):

  1. Wine PE loader truncation (~20s crash at 0x00456DF1 reading 0xFFFFFFF1):
     aliens dehasped.exe has HASP emulator shellcode + EEPROM data appended at
     file offsets 0x56DB6..0x56FFF, past the original .text header size 0x55DB6.
     Windows rounds SizeOfRawData up to FileAlignment (0x1000 -> 0x56000), while
     Wine (dlls/ntdll/unix/virtual.c) rounds only to 512-byte sectors (0x55E00),
     zeroing 505 non-zero bytes at 0x00456E00..0x00456FFF. This script updates
     .text VirtualSize and SizeOfRawData to FileAlignment (0x56000).

  2. TeknoParrot "Unsupported CRC" check after patching the PE header:
     Solves 4 IEEE 802.3 CRC32 compensation bytes over GF(2) and writes them
     into unused zero padding immediately after the PE section table (0x2B8..0x2BB
     for the 5-section LGL binary), restoring the exact original CRC32 at 0x2BC,
     0x400, 0x1000, and EOF.

  3. 4K dxvk::DxvkError & tiny 800x600 bottom-left viewport:
     Writes an overlay UserProfiles/AliensExtermination.xml enabling TeknoParrot's
     CustomResolution (default 1920x1080) and optionally sets wine-runner, dxvk=1,
     and videomode=max-1920x1080 in batocera.conf.

The source .wsquashfs archive is never modified; all writes go into the writable
Wine bottle overlay under /userdata/system/wine-bottles/ (or --out in --exe mode).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

WSQUASHFS_REL = Path("roms/globalvr/Aliens Extermination (demul).wsquashfs")
EXE_IN_ARCHIVE = "drive_c/game/Aliens Extermination/DATA/aliens dehasped.exe"
XML_IN_ARCHIVE = "drive_c/teknoparrot/UserProfiles/AliensExtermination.xml"
BOTTLE_NAME = "Aliens Extermination (demul).wsquashfs.wine"
CONF_PREFIX = 'globalvr["Aliens Extermination (demul).wsquashfs"]'


def _crc32_u32(data: bytes | bytearray) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def _solve_crc32_compensation(orig_prefix: bytes, patched_prefix_no_pad: bytes) -> bytes:
    """Solve 4 bytes B such that crc32(patched_prefix_no_pad + B) == crc32(orig_prefix)."""
    if len(orig_prefix) != len(patched_prefix_no_pad) + 4:
        raise ValueError("Expected orig_prefix to be exactly 4 bytes longer than patched_prefix_no_pad")

    target_crc = _crc32_u32(orig_prefix)
    base_crc = _crc32_u32(patched_prefix_no_pad + b"\x00\x00\x00\x00")
    diff = base_crc ^ target_crc

    # CRC32 over the final 4 bytes is an invertible 32x32 linear map over GF(2).
    cols = []
    for bit in range(32):
        vec = bytearray(4)
        vec[bit // 8] = 1 << (bit % 8)
        cols.append(_crc32_u32(patched_prefix_no_pad + bytes(vec)) ^ base_crc)

    rows = []
    for r in range(32):
        row = 0
        for c in range(32):
            if (cols[c] >> r) & 1:
                row |= 1 << c
        if (diff >> r) & 1:
            row |= 1 << 32
        rows.append(row)

    for col in range(32):
        piv = next((r for r in range(col, 32) if (rows[r] >> col) & 1), None)
        if piv is None:
            raise RuntimeError("Singular GF(2) matrix while solving CRC32 compensation")
        rows[col], rows[piv] = rows[piv], rows[col]
        for r in range(32):
            if r != col and ((rows[r] >> col) & 1):
                rows[r] ^= rows[col]

    x = 0
    for r in range(32):
        if (rows[r] >> 32) & 1:
            x |= 1 << r

    return struct.pack("<I", x)


def patch_pe_preserving_crc32(raw_bytes: bytes) -> tuple[bytes | None, dict]:
    """Patch .text VirtualSize/SizeOfRawData to FileAlignment and preserve CRC32.

    Returns (patched_bytes_or_None_if_already_patched, report_dict).
    """
    data = bytearray(raw_bytes)
    if data[:2] != b"MZ":
        raise ValueError("Not a valid PE executable (missing MZ signature)")

    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_off : pe_off + 4] != b"PE\x00\x00":
        raise ValueError("Not a valid PE executable (missing PE\\0\\0 signature)")

    nsect = struct.unpack_from("<H", data, pe_off + 6)[0]
    opt_sz = struct.unpack_from("<H", data, pe_off + 20)[0]
    opt_off = pe_off + 24
    file_align = struct.unpack_from("<I", data, opt_off + 36)[0]
    sect_align = struct.unpack_from("<I", data, opt_off + 32)[0]
    size_of_headers = struct.unpack_from("<I", data, opt_off + 60)[0]
    size_of_code = struct.unpack_from("<I", data, opt_off + 4)[0]
    checksum = struct.unpack_from("<I", data, opt_off + 64)[0]
    sect_off = opt_off + opt_sz

    if file_align == 0 or (file_align & (file_align - 1)) != 0:
        raise ValueError(f"Unexpected FileAlignment: {hex(file_align)}")

    text_off = None
    for i in range(nsect):
        o = sect_off + i * 40
        name = data[o : o + 8].rstrip(b"\x00").decode("latin1")
        if name == ".text":
            text_off = o
            break
    if text_off is None:
        raise ValueError("Could not find .text section in PE header")

    vsize, vaddr, rsize, roff = struct.unpack_from("<4I", data, text_off + 8)
    rsize_512 = (rsize + 0x1FF) & ~0x1FF
    rsize_aligned = (rsize + file_align - 1) & ~(file_align - 1)

    report = {
        "file_size": len(data),
        "pe_off": pe_off,
        "nsect": nsect,
        "file_align": file_align,
        "sect_align": sect_align,
        "size_of_code": size_of_code,
        "checksum": checksum,
        "size_of_headers": size_of_headers,
        "text_sect_off": text_off,
        "vsize_before": vsize,
        "rsize_before": rsize,
        "rsize_512": rsize_512,
        "rsize_aligned": rsize_aligned,
        "vaddr": vaddr,
        "roff": roff,
    }

    if rsize >= rsize_aligned and vsize >= rsize_aligned:
        report["already_patched"] = True
        report["crc32_full"] = _crc32_u32(data)
        return None, report

    if roff + rsize_aligned > len(data):
        raise ValueError(
            f"Aligned .text end ({hex(roff + rsize_aligned)}) exceeds file size ({hex(len(data))})"
        )

    slack = data[roff + rsize_512 : roff + rsize_aligned]
    nz_slack = sum(1 for b in slack if b != 0)
    report["nonzero_slack_bytes"] = nz_slack
    if nz_slack == 0:
        raise ValueError(
            f"No non-zero bytes found in .text slack ({hex(roff + rsize_512)}..{hex(roff + rsize_aligned)}); "
            "this executable does not appear to have the Wine-truncated HASP tail."
        )

    pad_off = sect_off + nsect * 40
    if pad_off + 4 > min(size_of_headers, 0x400):
        raise ValueError(f"Insufficient header padding after section table at {hex(pad_off)}")
    if data[pad_off : pad_off + 4] != b"\x00\x00\x00\x00":
        raise ValueError(
            f"Expected 4 zero padding bytes at {hex(pad_off)}, found {data[pad_off : pad_off + 4].hex()}"
        )

    orig_hdr = bytes(data[:0x1000])
    orig_crc_full = _crc32_u32(data)

    # Patch .text VirtualSize (+8) and SizeOfRawData (+16) to FileAlignment.
    struct.pack_into("<I", data, text_off + 8, rsize_aligned)
    struct.pack_into("<I", data, text_off + 16, rsize_aligned)

    comp = _solve_crc32_compensation(orig_hdr[: pad_off + 4], bytes(data[:pad_off]))
    data[pad_off : pad_off + 4] = comp

    # Verify CRC32 equality across header slices and the full file.
    checks = {}
    for end in (pad_off + 4, 0x400, 0x1000):
        if end <= len(data):
            c_orig = _crc32_u32(orig_hdr[:end])
            c_pat = _crc32_u32(data[:end])
            if c_orig != c_pat:
                raise RuntimeError(f"CRC32 mismatch at 0..{hex(end)}: orig={hex(c_orig)} patched={hex(c_pat)}")
            checks[f"0..{hex(end)}"] = c_pat

    crc_full_after = _crc32_u32(data)
    if crc_full_after != orig_crc_full:
        raise RuntimeError(
            f"Full-file CRC32 mismatch: orig={hex(orig_crc_full)} patched={hex(crc_full_after)}"
        )
    checks["full"] = crc_full_after

    report.update(
        {
            "already_patched": False,
            "vsize_after": rsize_aligned,
            "rsize_after": rsize_aligned,
            "pad_off": pad_off,
            "comp_bytes": comp.hex(),
            "crc_checks": checks,
        }
    )
    return bytes(data), report


def _update_profile_xml(xml_bytes: bytes, width: int, height: int) -> tuple[bytes, list[str]]:
    has_bom = xml_bytes.startswith(b"\xef\xbb\xbf")
    enc = "utf-8-sig" if has_bom else "utf-8"
    text = xml_bytes.decode(enc)
    changes = []

    for field, new_val in (
        ("CustomResolution", "1"),
        ("ResolutionWidth", str(width)),
        ("ResolutionHeight", str(height)),
    ):
        pat = re.compile(rf"(<FieldName>{re.escape(field)}</FieldName>\s*<FieldValue>)([^<]*)(</FieldValue>)")
        matches = list(pat.finditer(text))
        if len(matches) != 1:
            raise ValueError(f"Expected 1 match for {field} in AliensExtermination.xml, found {len(matches)}")
        old_val = matches[0].group(2)
        if old_val != new_val:
            text = pat.sub(rf"\g<1>{new_val}\g<3>", text, count=1)
            changes.append(f"{field}: {old_val} -> {new_val}")
        else:
            changes.append(f"{field}: {new_val} (unchanged)")

    return text.encode(enc), changes


def _find_7z() -> str | None:
    found = shutil.which("7z") or shutil.which("7z.exe")
    if found:
        return found
    win_default = Path(r"C:\Program Files\7-Zip\7z.exe")
    if win_default.exists():
        return str(win_default)
    return None


def _extract_from_squashfs(squashfs: Path, rel_paths: list[str], dest_dir: Path) -> None:
    unsquashfs = shutil.which("unsquashfs")
    if unsquashfs and os.name != "nt":
        cmd = [unsquashfs, "-f", "-d", str(dest_dir), str(squashfs), *rel_paths]
        subprocess.run(cmd, check=True)
        return

    seven_z = _find_7z()
    if seven_z:
        win_paths = [p.replace("/", "\\") for p in rel_paths]
        cmd = [seven_z, "x", str(squashfs), *win_paths, f"-o{dest_dir}", "-y"]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        return

    raise RuntimeError(
        "Neither 'unsquashfs' (Linux) nor '7z' (Windows/Linux) was found. "
        "Install squashfs-tools or 7-Zip, or pass --exe directly."
    )


def _update_batocera_conf(conf_path: Path, runner: str, dry_run: bool) -> list[str]:
    desired = [
        (f"{CONF_PREFIX}.wine-runner", runner),
        (f"{CONF_PREFIX}.dxvk", "1"),
        (f"{CONF_PREFIX}.videomode", "max-1920x1080"),
    ]
    raw = conf_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    out: list[str] = []
    seen: set[str] = set()
    changes: list[str] = []

    for line in lines:
        matched_key = None
        for key, val in desired:
            if line.startswith(f"{key}="):
                matched_key = key
                if key not in seen:
                    new_line = f"{key}={val}"
                    if line != new_line:
                        changes.append(f"{line} -> {new_line}")
                    else:
                        changes.append(f"{new_line} (unchanged)")
                    out.append(new_line)
                    seen.add(key)
                break
        if matched_key is None:
            out.append(line)

    for key, val in desired:
        if key not in seen:
            new_line = f"{key}={val}"
            out.append(new_line)
            changes.append(f"+ {new_line}")

    if not dry_run:
        bak = conf_path.with_name(conf_path.name + ".bak.aliens_fix")
        if not bak.exists():
            shutil.copy2(conf_path, bak)
        final = "\n".join(out).rstrip("\n") + "\n"
        conf_path.write_bytes(final.encode("utf-8"))

    return changes


def _print_pe_report(report: dict) -> None:
    print(f"  File size       : {report['file_size']:,} bytes")
    print(
        f"  .text header    : off={hex(report['text_sect_off'])} "
        f"VSize={hex(report['vsize_before'])} RSize={hex(report['rsize_before'])} "
        f"FileAlign={hex(report['file_align'])}"
    )
    if report.get("already_patched"):
        print(f"  Status          : ALREADY PATCHED (CRC32={hex(report['crc32_full'])})")
        return
    print(
        f"  Truncated slack : {report['nonzero_slack_bytes']} non-zero bytes in "
        f"{hex(report['roff'] + report['rsize_512'])}..{hex(report['roff'] + report['rsize_aligned'])}"
    )
    print(
        f"  Patched .text   : VSize={hex(report['vsize_after'])} RSize={hex(report['rsize_after'])}"
    )
    print(
        f"  CRC32 comp      : {report['comp_bytes']} at {hex(report['pad_off'])}..{hex(report['pad_off'] + 4)}"
    )
    for span, crc in report["crc_checks"].items():
        print(f"  CRC32 [{span:<8}]: {hex(crc)} (exact match)")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fix Aliens: Extermination Wine PE truncation, CRC32 mismatch, and 1080p viewport."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--share",
        type=Path,
        help="Path to Batocera share root (e.g. /userdata or \\\\batocera\\share).",
    )
    mode.add_argument(
        "--exe",
        type=Path,
        help="Path to a standalone 'aliens dehasped.exe' file to patch directly.",
    )
    parser.add_argument("--out", type=Path, help="Output path for --exe mode (defaults to in-place with .bak).")
    parser.add_argument("--no-backup", action="store_true", help="Skip creating .bak in direct --exe in-place mode.")
    parser.add_argument("--runner", default="wine-9.22-amd64", help="Wine runner bottle folder (default: wine-9.22-amd64).")
    parser.add_argument("--width", type=int, default=1920, help="CustomResolution width (default: 1920).")
    parser.add_argument("--height", type=int, default=1080, help="CustomResolution height (default: 1080).")
    parser.add_argument("--no-resolution", action="store_true", help="Skip writing overlay AliensExtermination.xml.")
    parser.add_argument(
        "--update-batocera-conf",
        action="store_true",
        help="Also set wine-runner, dxvk=1, and videomode=max-1920x1080 in batocera.conf.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Compute and verify patches without writing files.")
    args = parser.parse_args()

    if args.exe is not None:
        if not args.exe.is_file():
            print(f"ERROR: executable not found: {args.exe}", file=sys.stderr)
            return 1
        print(f"Inspecting {args.exe}...")
        patched, report = patch_pe_preserving_crc32(args.exe.read_bytes())
        _print_pe_report(report)
        if patched is None:
            return 0
        out_path = args.out or args.exe
        if args.dry_run:
            print(f"DRY RUN: would write patched executable to {out_path}")
            return 0
        if out_path.resolve() == args.exe.resolve() and not args.no_backup:
            bak = args.exe.with_name(args.exe.name + ".bak")
            if not bak.exists():
                shutil.copy2(args.exe, bak)
                print(f"  Backup saved    : {bak}")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(patched)
        print(f"  Wrote patched   : {out_path}")
        return 0

    share: Path = args.share
    squashfs = share / WSQUASHFS_REL
    if not squashfs.is_file():
        print(f"ERROR: squashfs archive not found: {squashfs}", file=sys.stderr)
        return 1

    bottle_dir = share / "system" / "wine-bottles" / "globalvr" / args.runner / BOTTLE_NAME
    dst_exe = bottle_dir / Path(EXE_IN_ARCHIVE)
    dst_xml = bottle_dir / Path(XML_IN_ARCHIVE)
    conf_path = share / "system" / "batocera.conf"

    rel_to_extract = [EXE_IN_ARCHIVE]
    if not args.no_resolution:
        rel_to_extract.append(XML_IN_ARCHIVE)

    print(f"Extracting {len(rel_to_extract)} file(s) from {squashfs} (read-only)...")
    with tempfile.TemporaryDirectory(prefix="aliens_fix_") as tmp:
        tmp_dir = Path(tmp)
        _extract_from_squashfs(squashfs, rel_to_extract, tmp_dir)

        src_exe = tmp_dir / Path(EXE_IN_ARCHIVE)
        if not src_exe.is_file():
            print(f"ERROR: failed to extract {EXE_IN_ARCHIVE}", file=sys.stderr)
            return 1

        print("Patching PE header & solving GF(2) CRC32 compensation...")
        patched_exe, report = patch_pe_preserving_crc32(src_exe.read_bytes())
        _print_pe_report(report)

        if not args.dry_run:
            if patched_exe is not None:
                dst_exe.parent.mkdir(parents=True, exist_ok=True)
                dst_exe.write_bytes(patched_exe)
                print(f"  Wrote overlay   : {dst_exe}")
            else:
                print("  Overlay exe     : skipped (archive already aligned)")
        else:
            print(f"DRY RUN: would write overlay exe to {dst_exe}")

        if not args.no_resolution:
            src_xml = tmp_dir / Path(XML_IN_ARCHIVE)
            if not src_xml.is_file():
                print(f"ERROR: failed to extract {XML_IN_ARCHIVE}", file=sys.stderr)
                return 1
            patched_xml, xml_changes = _update_profile_xml(src_xml.read_bytes(), args.width, args.height)
            print(f"Updating TeknoParrot profile ({args.width}x{args.height}):")
            for c in xml_changes:
                print(f"  {c}")
            if not args.dry_run:
                dst_xml.parent.mkdir(parents=True, exist_ok=True)
                dst_xml.write_bytes(patched_xml)
                print(f"  Wrote overlay   : {dst_xml}")
            else:
                print(f"DRY RUN: would write overlay xml to {dst_xml}")

    if args.update_batocera_conf:
        if not conf_path.is_file():
            print(f"ERROR: batocera.conf not found: {conf_path}", file=sys.stderr)
            return 1
        print(f"Updating {conf_path}:")
        conf_changes = _update_batocera_conf(conf_path, args.runner, args.dry_run)
        for c in conf_changes:
            print(f"  {c}")

    if args.dry_run:
        print("\nDry run complete — no files were written.")
    else:
        print("\nDone! Launch Aliens: Extermination to verify. Roll back by deleting the overlay files in the .wine bottle.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
