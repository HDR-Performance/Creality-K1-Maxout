#!/bin/sh
# Read-only K1 Max inventory. Review output before sharing it.
set -eu

section() {
    printf '\n=== %s ===\n' "$1"
}

section identity
uname -a
cat /etc/os-release 2>/dev/null || true
cat /etc/ota_info 2>/dev/null || true

section boot
cat /proc/cmdline
cat /proc/partitions
mount
df -h

section services
ps w

section firmware-hashes
for path in \
    /usr/bin/cx_ai_middleware \
    /usr/bin/ai_capture \
    /usr/bin/ai_engine \
    /usr/bin/lidarCalib \
    /usr/bin/master-server \
    /usr/bin/display-server \
    /usr/bin/upgrade-server \
    /usr/bin/web-server
do
    if [ -f "$path" ]; then
        sha256sum "$path"
    fi
done

section warning
printf '%s\n' 'Output may contain hostnames and device identifiers. Sanitize before publishing.'
