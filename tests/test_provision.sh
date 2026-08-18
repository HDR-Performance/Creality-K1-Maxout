#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
WORK_DIR=$(mktemp -d)
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

mkdir -p "$WORK_DIR/config" "$WORK_DIR/source" "$WORK_DIR/kamp" "$WORK_DIR/state"
printf '%s\n' '[include gcode_macro.cfg]' > "$WORK_DIR/config/printer.cfg"
printf '%s\n' '[file_manager]' 'enable_object_processing: False' > "$WORK_DIR/config/moonraker.conf"
printf '%s\n' '[include KAMP/KAMP_Settings.cfg]' > "$WORK_DIR/source/maxout.cfg"
printf '%s\n' '[gcode_macro _KAMP_Settings]' 'gcode:' > "$WORK_DIR/kamp/KAMP_Settings.cfg"

MAXOUT_SOURCE="$WORK_DIR/source" \
KAMP_SOURCE="$WORK_DIR/kamp" \
MAXOUT_STATE_DIR="$WORK_DIR/state" \
    sh "$ROOT_DIR/image-overlay/usr/share/maxout/provision.sh" "$WORK_DIR/config"

# Re-run to verify provisioning is idempotent.
MAXOUT_SOURCE="$WORK_DIR/source" \
KAMP_SOURCE="$WORK_DIR/kamp" \
MAXOUT_STATE_DIR="$WORK_DIR/state" \
    sh "$ROOT_DIR/image-overlay/usr/share/maxout/provision.sh" "$WORK_DIR/config"

[[ $(grep -Fc '[include Maxout/maxout.cfg]' "$WORK_DIR/config/printer.cfg") == 1 ]]
grep -Fq 'enable_object_processing: True' "$WORK_DIR/config/moonraker.conf"
[[ -f "$WORK_DIR/config/Maxout/maxout.cfg" ]]
[[ -f "$WORK_DIR/config/Maxout/KAMP/KAMP_Settings.cfg" ]]
[[ -f "$WORK_DIR/state/printer.cfg.before-maxout" ]]

echo "provision-test-ok"
