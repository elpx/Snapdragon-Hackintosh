#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Workaround for the macOS 27 / iOS 27 CoreLocation auto-cohort startup race:
# locationd's Cohort:0 worker can fault in libdispatch
# (_dispatch_lane_serial_drain, EXC_ARM_PAC_FAIL) a few seconds after boot.
#
# The system FeatureFlags domain is sealed, so this installs the local
# override under /Library/Preferences/FeatureFlags/Domain/CoreLocation.plist
# with CLAutoCohort = { Enabled = false }. init_featureflags builds its shared
# memory table at boot, so a reboot is required for the change to take effect.
# Do not keep both Enabled and DevelopmentPhase in the same flag dictionary:
# init_featureflags rejects the whole domain file in that case.

set -eu

DOMAIN_DIR=/Library/Preferences/FeatureFlags/Domain
OVERRIDE="$DOMAIN_DIR/CoreLocation.plist"
SYSTEM="/System/Library/FeatureFlags/Domain/CoreLocation.plist"
SUDO="${SUDO:-sudo}"

usage() {
    cat <<'EOF'
Usage: x1e-corelocation-cohorts.sh [status|disable|enable]

  status   Show the override file and the effective CoreLocation/CLAutoCohort flag
  disable  Create the local override disabling CLAutoCohort (reboot required)
  enable   Remove the override and return to the system default (reboot required)
EOF
}

probe_flag() {
    if [ -x /usr/bin/ruby ]; then
        /usr/bin/ruby -e '
            require "fiddle"
            h = Fiddle.dlopen("/usr/lib/libSystem.B.dylib")
            fn = Fiddle::Function.new(h["_os_feature_enabled_impl"],
                [Fiddle::TYPE_VOIDP, Fiddle::TYPE_VOIDP], Fiddle::TYPE_INT)
            v = fn.call(Fiddle::Pointer["CoreLocation\0"], Fiddle::Pointer["CLAutoCohort\0"])
            puts "effective CoreLocation/CLAutoCohort=#{v} (1=on, 0=off)"
        ' 2>/dev/null || true
    fi
}

case "${1:-status}" in
status)
    if [ -f "$OVERRIDE" ]; then
        echo "override: $OVERRIDE"
        plutil -lint "$OVERRIDE"
        plutil -p "$OVERRIDE" | grep -A3 '"CLAutoCohort"' || true
    else
        echo "override: none (system default)"
    fi
    probe_flag
    ;;
disable)
    $SUDO mkdir -p "$DOMAIN_DIR"
    $SUDO cp "$SYSTEM" "$OVERRIDE"
    $SUDO plutil -replace CLAutoCohort -json '{"Enabled":false}' "$OVERRIDE"
    $SUDO chown root:wheel "$OVERRIDE"
    $SUDO chmod 644 "$OVERRIDE"
    plutil -lint "$OVERRIDE"
    echo "Installed CoreLocation/CLAutoCohort=false override; reboot required."
    ;;
enable)
    $SUDO rm -f "$OVERRIDE"
    echo "Removed CoreLocation/CLAutoCohort override; reboot required."
    ;;
*)
    usage >&2
    exit 2
    ;;
esac
