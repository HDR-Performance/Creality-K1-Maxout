#!/bin/sh

set -eu

CONFIG_DIR=${1:-/usr/data/printer_data/config}
MAXOUT_SOURCE=${MAXOUT_SOURCE:-/usr/share/maxout/config}
KAMP_SOURCE=${KAMP_SOURCE:-/usr/share/maxout/kamp}
MAXOUT_CONFIG_DIR="$CONFIG_DIR/Maxout"
PRINTER_CONFIG="$CONFIG_DIR/printer.cfg"
MOONRAKER_CONFIG="$CONFIG_DIR/moonraker.conf"
STATE_DIR=${MAXOUT_STATE_DIR:-/usr/data/maxout}

mkdir -p "$MAXOUT_CONFIG_DIR/KAMP" "$STATE_DIR"
cp -f "$MAXOUT_SOURCE/maxout.cfg" "$MAXOUT_CONFIG_DIR/maxout.cfg"
cp -f "$KAMP_SOURCE"/*.cfg "$MAXOUT_CONFIG_DIR/KAMP/"

if [ ! -f "$PRINTER_CONFIG" ]; then
    echo "Maxout: printer.cfg does not exist yet" >&2
    exit 1
fi

if ! grep -Fq '[include Maxout/maxout.cfg]' "$PRINTER_CONFIG"; then
    cp -f "$PRINTER_CONFIG" "$STATE_DIR/printer.cfg.before-maxout"
    printf '\n%s\n' '[include Maxout/maxout.cfg]' >> "$PRINTER_CONFIG"
fi

if [ -f "$MOONRAKER_CONFIG" ]; then
    if grep -Eq '^[[:space:]#]*enable_object_processing[[:space:]]*:' "$MOONRAKER_CONFIG"; then
        sed -i 's/^[[:space:]#]*enable_object_processing[[:space:]]*:.*/enable_object_processing: True/' "$MOONRAKER_CONFIG"
    elif grep -Eq '^\[file_manager\][[:space:]]*$' "$MOONRAKER_CONFIG"; then
        awk '
            /^\[file_manager\][[:space:]]*$/ && !added {
                print
                print "enable_object_processing: True"
                added=1
                next
            }
            { print }
        ' "$MOONRAKER_CONFIG" > "$MOONRAKER_CONFIG.maxout"
        mv "$MOONRAKER_CONFIG.maxout" "$MOONRAKER_CONFIG"
    else
        printf '\n[file_manager]\nenable_object_processing: True\n' >> "$MOONRAKER_CONFIG"
    fi
fi

printf '%s\n' '0.1-dev' > "$STATE_DIR/config-version"
sync
