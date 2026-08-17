#!/bin/sh
# Read-only OTA, boot, and partition inventory for Creality K1-series printers.
# This script does not read raw partition contents or change device state.
set -eu

section() {
    printf '\n=== %s ===\n' "$1"
}

show_file() {
    path="$1"
    if [ -f "$path" ]; then
        printf '\n--- %s ---\n' "$path"
        sed -n '1,240p' "$path"
    fi
}

section identity
uname -a
show_file /etc/os-release
show_file /etc/ota_info
show_file /usr/data/creality/userdata/config/system_version.json

section boot
show_file /proc/cmdline
show_file /proc/partitions
show_file /proc/mounts

section emmc-sysfs
for device in /sys/class/block/mmcblk0 /sys/class/block/mmcblk0p*; do
    [ -e "$device" ] || continue
    name="${device##*/}"
    printf '%s' "$name"
    for field in start size ro; do
        if [ -r "$device/$field" ]; then
            value="$(cat "$device/$field")"
            printf ' %s=%s' "$field" "$value"
        fi
    done
    printf '\n'
    show_file "$device/uevent"
done

section partition-tools
if command -v fdisk >/dev/null 2>&1; then
    fdisk -l /dev/mmcblk0 2>&1 || true
fi
if command -v blkid >/dev/null 2>&1; then
    blkid 2>&1 || true
fi

section boot-environment-tools
for tool in fw_printenv fw_setenv mmc ubootenv; do
    if command -v "$tool" >/dev/null 2>&1; then
        command -v "$tool"
    fi
done
show_file /etc/fw_env.config

section ota-entrypoints
for path in \
    /etc/ota_bin/get_ota_current_version.sh \
    /etc/ota_bin/get_ota_board_name.sh \
    /etc/ota_bin/local_ota_update.sh \
    /etc/init.d/S*upgrade* \
    /etc/init.d/S*ota*
do
    [ -f "$path" ] && show_file "$path"
done

section ota-files
for path in /etc/ota_bin /usr/data/creality/upgrade /usr/share/cert; do
    if [ -d "$path" ]; then
        printf '\n--- %s ---\n' "$path"
        find "$path" -maxdepth 3 -type f -print 2>/dev/null | sort
    fi
done

section ota-hashes
for path in \
    /usr/bin/upgrade-server \
    /usr/bin/7z \
    /etc/ota_bin/get_ota_current_version.sh \
    /etc/ota_bin/get_ota_board_name.sh \
    /etc/ota_bin/local_ota_update.sh
do
    [ -f "$path" ] && sha256sum "$path"
done

section sensitive-data-warning
printf '%s\n' 'Review before publishing. Hostnames and device identifiers may be present.'
