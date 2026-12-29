#!/usr/bin/env bash
# Restore a previous UniXNU deployment from a tools/deploy-esp.sh backup.
#
#   sudo tools/rollback-esp.sh [--esp /boot] [BACKUP_DIR]
#
# With no BACKUP_DIR, uses the newest build/esp-backup/UniXNU-* directory.
# This script never writes firmware partitions and never changes BootOrder or
# arms BootNext. It saves the current EFI/UniXNU tree before restoring, then
# verifies every restored file by SHA-256.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ESP=""
BAK=""
while [ $# -gt 0 ]; do
  case "$1" in
    --esp) ESP="$2"; shift 2 ;;
    -h|--help)
      sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    *)
      [ -z "$BAK" ] || { echo "multiple backup directories given" >&2; exit 2; }
      BAK="$1"; shift ;;
  esac
done
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
if [ -z "$ESP" ]; then
  for c in /boot /efi /boot/efi; do
    if mountpoint -q "$c" && [ "$(findmnt -no FSTYPE "$c")" = vfat ] && [ -d "$c/EFI" ]; then
      ESP="$c"; break
    fi
  done
fi
[ -n "$ESP" ] && [ -d "$ESP/EFI" ] || { echo "ESP not found; pass --esp <mountpoint>" >&2; exit 1; }
if [ -z "$BAK" ]; then
  BAK="$(find "$ROOT/build/esp-backup" -maxdepth 1 -mindepth 1 -type d -name 'UniXNU-*' 2>/dev/null | sort | tail -1 || true)"
fi
[ -n "$BAK" ] && [ -d "$BAK" ] || { echo "backup directory not found: ${BAK:-<none>}" >&2; exit 1; }
[ -s "$BAK/UniXNU.efi" ] && [ -s "$BAK/unixnu.toml" ] && [ -s "$BAK/Drivers/DarwinBoot.efi" ] || {
  echo "backup is incomplete (need UniXNU.efi, unixnu.toml, Drivers/DarwinBoot.efi): $BAK" >&2
  exit 1
}

DST="$ESP/EFI/UniXNU"
TS="$(date +%Y%m%d-%H%M%S)"
SAVE="$ROOT/build/esp-backup/UniXNU-pre-rollback-$TS"
if [ -d "$DST" ]; then
  mkdir -p "$SAVE"
  cp -a "$DST/." "$SAVE/"
  echo "saved current EFI/UniXNU -> $SAVE"
fi

mkdir -p "$DST/Drivers" "$DST/Payloads"
install -m 644 "$BAK/UniXNU.efi" "$DST/UniXNU.efi"
install -m 644 "$BAK/unixnu.toml" "$DST/unixnu.toml"
install -m 644 "$BAK/Drivers/DarwinBoot.efi" "$DST/Drivers/DarwinBoot.efi"

restored=("UniXNU.efi" "unixnu.toml" "Drivers/DarwinBoot.efi")
if [ -d "$BAK/Payloads" ]; then
  for f in "$BAK"/Payloads/*; do
    [ -f "$f" ] || continue
    name="$(basename "$f")"
    case "$name" in
      ._*|*.tmp|*.working_bak|SHA256SUMS.txt) continue ;;
    esac
    install -m 644 "$f" "$DST/Payloads/$name"
    restored+=("Payloads/$name")
  done
fi
for f in kc-x1e.macho kc-x1e.macho.adt kc-x1e.macho.trustcache; do
  if [ ! -f "$DST/Payloads/$f" ]; then
    echo "warning: $DST/Payloads/$f is missing after rollback (backup had no copy)" >&2
  fi
done
sync

for rel in "${restored[@]}"; do
  s1="$(sha256sum "$BAK/$rel" | awk '{print $1}')"
  s2="$(sha256sum "$DST/$rel" | awk '{print $1}')"
  echo "  restored $rel: $s2"
  [ "$s1" = "$s2" ] || { echo "SHA-256 mismatch after rollback: $DST/$rel" >&2; exit 1; }
done
echo "ESP_ROLLBACK_OK (BootOrder and BootNext untouched)"
echo "source backup: $BAK"
