#!/usr/bin/env python3
"""Host unit tests for tools/uefi-rtc-offset.py and deploy-time rendering."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import struct
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("uefi_rtc_offset", ROOT / "tools" / "uefi-rtc-offset.py")
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def make_efivar(offset_gps: int, attributes: int = 0x7) -> bytes:
    return struct.pack("<II", attributes, offset_gps) + b"\x00" * 8


def test_efivar_offset_calculation():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "RTCInfo"
        p.write_bytes(make_efivar(1469755445))
        assert MOD.read_unix_offset(p) == (1469755445, 1785720245)

        p.write_bytes(make_efivar(1474780083))
        assert MOD.read_unix_offset(p) == (1474780083, 1790744883)

        bad = Path(td) / "short"
        bad.write_bytes(b"\x00" * 15)
        try:
            MOD.read_unix_offset(bad)
        except ValueError as exc:
            assert "unexpected RTCInfo efivar size 15" in str(exc)
        else:
            raise AssertionError("short RTCInfo variable was accepted")

        try:
            MOD.read_unix_offset(Path(td) / "missing")
        except OSError:
            pass
        else:
            raise AssertionError("missing RTCInfo variable was accepted")


def test_render_toml_replaces_all_args_tokens_only():
    text = (
        "# x1e-rtc-offset=1 in a comment stays untouched\n"
        "[[entry]]\n"
        'id = "macos"\n'
        'args = "-v x1e-rtc-offset=1785720245 x1e-wifi=1"\n'
        "[[entry]]\n"
        'id = "safe"\n'
        'args = "-v x1e-wifi=1 x1e-rtc-offset=1785720245"\n'
    )
    rendered, count = MOD.render_toml(text, 1790744883)
    assert count == 2
    assert "# x1e-rtc-offset=1 in a comment stays untouched" in rendered
    assert rendered.count("x1e-rtc-offset=1790744883") == 2
    assert "x1e-rtc-offset=1785720245" not in rendered.split("#", 1)[1]
    assert 'args = "-v x1e-rtc-offset=1790744883 x1e-wifi=1"' in rendered
    assert 'args = "-v x1e-wifi=1 x1e-rtc-offset=1790744883"' in rendered

    for template in (
        '[[entry]]\nid = "macos"\ntype = "xnu"\nargs = "-v x1e-wifi=1"\n',
        '[[entry]]\nid = "ubuntu"\ntype = "efi"\npath = "/EFI/ubuntu/shimaa64.efi"\n',
    ):
        try:
            MOD.render_toml(template, 1790744883)
        except ValueError as exc:
            assert "no x1e-rtc-offset token" in str(exc)
        else:
            raise AssertionError("template without offset token was accepted")


def test_repo_asus_templates_render_without_touching_other_args():
    templates = (
        ROOT / "config" / "unixnu-asus-vivobook-s15.toml",
        ROOT / "config" / "unixnu-asus-vivobook-s15-nvme.toml",
    )
    for template in templates:
        text = template.read_text(encoding="utf-8")
        expected = text.count("x1e-rtc-offset=1785720245")
        rendered, count = MOD.render_toml(text, 1790744883)
        assert expected >= 2 and count == expected, (template.name, expected, count)
        assert "x1e-rtc-offset=1785720245" not in rendered
        assert "x1e-rtc-offset=1790744883" in rendered
        assert "x1e-wifi-aj=0" in rendered


def test_cli_read_and_render_modes():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        efivar = td / "RTCInfo"
        efivar.write_bytes(make_efivar(1474780083))
        template = td / "unixnu.toml"
        template.write_text(
            '[[entry]]\nid = "macos"\ntype = "xnu"\nargs = "-v x1e-rtc-offset=1785720245"\n',
            encoding="utf-8",
        )
        out = td / "out.toml"

        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            assert MOD.main(["--efivar", str(efivar), "--toml", str(template), "--output", str(out)]) == 0
        assert "x1e-rtc-offset=1790744883" in out.read_text(encoding="utf-8")
        assert "x1e-rtc-offset=1785720245" not in out.read_text(encoding="utf-8")
        assert stdout.getvalue() == ""
        assert "x1e-rtc-offset=1790744883 (1 entries)" in stderr.getvalue()

        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            assert MOD.main(["--efivar", str(efivar)]) == 0
        assert "RTCInfo offset_gps=1474780083 unix_offset=1790744883" in stdout.getvalue()
        assert "add to boot args: x1e-rtc-offset=1790744883" in stdout.getvalue()

        out2 = td / "out2.toml"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            assert MOD.main(["--offset", "1790744883", "--toml", str(template), "--output", str(out2)]) == 0
        assert out2.read_text(encoding="utf-8") == out.read_text(encoding="utf-8")

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            assert MOD.main(["--efivar", str(td / "missing"), "--toml", str(template), "--output", str(out)]) == 2
        assert "RTCInfo EFI variable not found" in stderr.getvalue()


def test_render_failure_does_not_modify_existing_output():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        template = td / "unixnu.toml"
        template.write_text('[[entry]]\nid = "macos"\nargs = "-v x1e-wifi=1"\n', encoding="utf-8")
        out = td / "out.toml"
        out.write_text("old", encoding="utf-8")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            assert MOD.main(["--offset", "1790744883", "--toml", str(template), "--output", str(out)]) == 2
        assert out.read_text(encoding="utf-8") == "old"
        assert "no x1e-rtc-offset token" in stderr.getvalue()


if __name__ == "__main__":
    test_efivar_offset_calculation()
    test_render_toml_replaces_all_args_tokens_only()
    test_repo_asus_templates_render_without_touching_other_args()
    test_cli_read_and_render_modes()
    test_render_failure_does_not_modify_existing_output()
    print("test_uefi_rtc_offset: PASS")
