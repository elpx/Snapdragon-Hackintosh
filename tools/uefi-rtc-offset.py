#!/usr/bin/env python3
"""Read the Qualcomm UEFI RTCInfo offset_gps variable and render the Unix RTC offset.

The PMK8350 RTC_RW counter plus `x1e-rtc-offset` must equal UTC. The offset is
per-machine: it comes from this board's UEFI `RTCInfo` variable
(`offset_gps + GPS_TO_UNIX`). Deploy scripts use `--toml` to write that local
value into the installed `unixnu.toml` instead of trusting a template example.
"""
from __future__ import annotations

import argparse
import glob
import re
import struct
import sys
from pathlib import Path

GUID = "882f8c2b-9646-435f-8de5-f208ff80c1bd"
GPS_TO_UNIX = 315964800
RTCINFO_SIZE = 16  # 4 bytes EFI attributes + 12 bytes RTCInfo data
RTC_ARGS_LINE = re.compile(r'^(\s*(?:args|kernel_args)\s*=\s*")([^"]*)(".*)$', re.DOTALL)
RTC_TOKEN = re.compile(r'(?<![A-Za-z0-9_-])x1e-rtc-offset=[^"\s]+')


def find_variable(path: Path | None) -> Path:
    if path:
        if not path.is_file():
            raise FileNotFoundError(f"RTCInfo EFI variable not found: {path}")
        return path
    matches = glob.glob(f"/sys/firmware/efi/efivars/RTCInfo-{GUID}")
    if not matches:
        raise FileNotFoundError(
            "RTCInfo EFI variable not found under /sys/firmware/efi/efivars "
            "(boot this machine in UEFI mode, or pass --offset <unix_offset>)"
        )
    return Path(matches[0])


def offset_gps_from_efivar(data: bytes) -> int:
    if len(data) != RTCINFO_SIZE:
        raise ValueError(f"unexpected RTCInfo efivar size {len(data)} (expected 16: 4 attributes + 12 data)")
    return struct.unpack_from("<I", data, 4)[0]


def unix_offset_from_gps(offset_gps: int) -> int:
    return (offset_gps + GPS_TO_UNIX) & 0xFFFFFFFF


def read_unix_offset(path: Path | None = None) -> tuple[int, int]:
    efivar = find_variable(path)
    offset_gps = offset_gps_from_efivar(efivar.read_bytes())
    return offset_gps, unix_offset_from_gps(offset_gps)


def validate_offset(value: int) -> int:
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError(f"RTC offset {value} does not fit in uint32")
    return value


def render_toml(text: str, offset: int) -> tuple[str, int]:
    """Replace every `x1e-rtc-offset=...` token in `args = "..."` lines."""
    validate_offset(offset)
    lines = text.splitlines(keepends=True)
    replaced = 0
    for index, line in enumerate(lines):
        match = RTC_ARGS_LINE.match(line)
        if not match:
            continue
        prefix, args_text, suffix = match.groups()
        new_args, count = RTC_TOKEN.subn(f"x1e-rtc-offset={offset}", args_text)
        if count:
            lines[index] = prefix + new_args + suffix
            replaced += count
    if not replaced:
        raise ValueError("no x1e-rtc-offset token found in args lines")
    return "".join(lines), replaced


def parse_offset(value: str) -> int:
    try:
        return validate_offset(int(value, 0))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--efivar", type=Path, help="path to the RTCInfo EFI variable")
    parser.add_argument(
        "--offset",
        type=parse_offset,
        help="explicit Unix RTC offset (skip reading RTCInfo; use on non-UEFI/test hosts)",
    )
    parser.add_argument("--toml", type=Path, help="render a unixnu.toml template with this machine's offset")
    parser.add_argument("--output", type=Path, help="write rendered TOML here (default: stdout)")
    args = parser.parse_args(argv)

    try:
        if args.offset is not None:
            offset_gps: int | None = None
            offset = args.offset
        else:
            offset_gps, offset = read_unix_offset(args.efivar)

        if args.toml:
            rendered, count = render_toml(args.toml.read_text(encoding="utf-8"), offset)
            if args.output:
                with args.output.open("w", encoding="utf-8", newline="") as out:
                    out.write(rendered)
            else:
                sys.stdout.write(rendered)
            destination = args.output if args.output else "stdout"
            print(
                f"RTCInfo offset applied: x1e-rtc-offset={offset} "
                f"({count} entries) -> {destination}",
                file=sys.stderr,
            )
            return 0

        if args.output:
            parser.error("--output requires --toml")
        if offset_gps is not None:
            print(f"RTCInfo offset_gps={offset_gps} unix_offset={offset}")
        else:
            print(f"unix_offset={offset} (explicit)")
        print(f"add to boot args: x1e-rtc-offset={offset}")
        return 0
    except (OSError, ValueError, struct.error) as exc:
        print(f"uefi-rtc-offset: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
