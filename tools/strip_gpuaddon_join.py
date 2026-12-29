#!/usr/bin/env python3
"""安全解析并剥离 DarwinBoot NGPUADD2 (.gpuaddon) 中的明文 Wi-Fi 凭证 join.txt。

用法：
  python3 tools/strip_gpuaddon_join.py <输入.gpuaddon> <输出_clean.gpuaddon>

安全说明：
  - 本仓库不分发任何 Qualcomm 专有固件二进制；本工具仅用于用户在本地自建或备份
    kc-x1e.macho.gpuaddon 时，彻底清除其中的明文 join.txt（Wi-Fi SSID/密码），
    并按 4 KiB 对齐重建合法的 NGPUADD2 镜像。
"""
import argparse
import struct
import sys
from pathlib import Path

MAGIC = b"NGPUADD2"
SUBMAGIC = b"X1EW"
ENTRY_FMT = "<48sQQ"
ENTRY_SIZE = struct.calcsize(ENTRY_FMT)


def parse_entries(data: bytes):
    if len(data) < 24 or data[:8] != MAGIC or data[8:12] != SUBMAGIC:
        raise ValueError("输入文件不是有效的 X1EW NGPUADD2 格式")
    count, total = struct.unpack_from("<IQ", data, 12)
    if total != len(data):
        raise ValueError(f"头部长度校验失败: header={total}, actual={len(data)}")
    entries = []
    pos = 24
    for _ in range(count):
        raw_name, off, size = struct.unpack_from(ENTRY_FMT, data, pos)
        pos += ENTRY_SIZE
        name = raw_name.split(b"\x00", 1)[0].decode("utf-8", errors="replace")
        if off + size > len(data):
            raise ValueError(f"表项越界: {name} off={off} size={size}")
        entries.append((name, data[off : off + size]))
    return entries


def build_addon(entries) -> bytes:
    header_size = 24 + ENTRY_SIZE * len(entries)
    base_off = (header_size + 4095) & ~4095
    table = []
    body = bytearray()
    for name, blob in entries:
        encoded = name.encode("utf-8")
        if len(encoded) >= 48:
            raise ValueError(f"表项名称过长: {name}")
        table.append(struct.pack(ENTRY_FMT, encoded, base_off + len(body), len(blob)))
        body += blob
        body += bytes((-len(body)) % 4096)
    total = base_off + len(body)
    out = bytearray(MAGIC + SUBMAGIC + struct.pack("<IQ", len(entries), total))
    out += b"".join(table)
    out += bytes(base_off - len(out))
    out += body
    assert len(out) == total
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="从 NGPUADD2 .gpuaddon 中剥离明文 join.txt")
    ap.add_argument("input", type=Path, help="原始 kc-x1e.macho.gpuaddon 路径")
    ap.add_argument("output", type=Path, help="脱敏后的输出路径")
    args = ap.parse_args()

    src = args.input.read_bytes()
    entries = parse_entries(src)
    removed = [n for n, _ in entries if n == "join.txt"]
    kept = [(n, b) for n, b in entries if n != "join.txt"]

    out_bytes = build_addon(kept)
    # 写前二次回读验证，确保输出中绝对不含 join.txt 表项
    verified = parse_entries(out_bytes)
    if any(n == "join.txt" for n, _ in verified):
        print("[FAIL] 脱敏后仍检测到 join.txt，中止写入", file=sys.stderr)
        return 1

    args.output.write_bytes(out_bytes)
    print(f"[OK] 已输出脱敏镜像: {args.output} ({len(out_bytes)} bytes)")
    print(f"     剥离项: {removed if removed else '无（原镜像不含 join.txt）'}")
    print(f"     保留项 ({len(verified)}): {', '.join(n for n, _ in verified)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
