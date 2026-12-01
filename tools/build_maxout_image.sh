#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
BASE_HASH=7d13a32a3e190fb538a7dd90e849b3d883eb946078eff7389b97a8126a636256
HELPER_REPOSITORY=https://github.com/Guilouz/Creality-Helper-Script.git
HELPER_COMMIT=b46787a61b3ce2f04ec04d115a73a46c26814057
BASE_IMAGE=
OUTPUT_IMAGE="$ROOT_DIR/output/maxout-0.1-dev-rootfs.squashfs"
ALLOW_UNKNOWN=0

usage() {
    cat <<'EOF'
Usage: tools/build_maxout_image.sh --base BASE.squashfs [--output IMAGE] [--allow-unknown-base]

Builds a Maxout development SquashFS from a privately supplied K1 Max
1.3.3.46 root filesystem. Vendor firmware is never downloaded or committed.
EOF
}

while (($#)); do
    case "$1" in
        --base) BASE_IMAGE=$2; shift 2 ;;
        --output) OUTPUT_IMAGE=$2; shift 2 ;;
        --allow-unknown-base) ALLOW_UNKNOWN=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
    esac
done

[[ -n "$BASE_IMAGE" && -f "$BASE_IMAGE" ]] || { usage >&2; exit 2; }
for tool in git sha256sum unsquashfs mksquashfs awk sed install; do
    command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done

ACTUAL_HASH=$(sha256sum "$BASE_IMAGE" | awk '{print $1}')
if [[ "$ALLOW_UNKNOWN" != 1 && "$ACTUAL_HASH" != "$BASE_HASH" ]]; then
    echo "Refusing unknown base image: $ACTUAL_HASH" >&2
    echo "Expected active K1 Max 1.3.3.46 rootfs: $BASE_HASH" >&2
    exit 1
fi

WORK_DIR=$(mktemp -d)
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

ROOTFS="$WORK_DIR/rootfs"
HELPER="$WORK_DIR/helper-script"
unsquashfs -d "$ROOTFS" "$BASE_IMAGE"

git clone --quiet --filter=blob:none "$HELPER_REPOSITORY" "$HELPER"
git -C "$HELPER" checkout --quiet "$HELPER_COMMIT"

install -d "$ROOTFS/usr/share/maxout/kamp"
install -m 0644 "$HELPER"/files/kamp/*.cfg "$ROOTFS/usr/share/maxout/kamp/"
install -m 0644 "$HELPER/LICENSE" "$ROOTFS/usr/share/maxout/KAMP-LICENSE-GPL-3.0"
cp -a "$ROOT_DIR/image-overlay/." "$ROOTFS/"
chmod 0755 "$ROOTFS/usr/share/maxout/provision.sh"

KLIPPER_INIT="$ROOTFS/etc/init.d/S55klipper_service"
[[ -f "$KLIPPER_INIT" ]] || { echo "Missing stock Klipper init script" >&2; exit 1; }
if ! grep -Fq '/usr/share/maxout/provision.sh' "$KLIPPER_INIT"; then
    sed -i '/^[[:space:]]*HOME=\/root start-stop-daemon/i\        /usr/share/maxout/provision.sh "$PRINTER_CONFIG_DIR"' "$KLIPPER_INIT"
fi

mkdir -p "$(dirname "$OUTPUT_IMAGE")"
rm -f "$OUTPUT_IMAGE"
mksquashfs "$ROOTFS" "$OUTPUT_IMAGE" -comp gzip -b 131072 -noappend -all-root
sha256sum "$OUTPUT_IMAGE" > "$OUTPUT_IMAGE.sha256"

echo "Built: $OUTPUT_IMAGE"
cat "$OUTPUT_IMAGE.sha256"
