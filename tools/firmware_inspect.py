#!/usr/bin/env python3
"""Read-only metadata inspector for K1 Max firmware containers."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path


MAGIC = {
    b"PK\x03\x04": "zip",
    b"7z\xbc\xaf\x27\x1c": "7z",
    b"hsqs": "squashfs-little-endian",
    b"sqsh": "squashfs-big-endian",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect(header: bytes) -> str:
    for signature, name in MAGIC.items():
        if header.startswith(signature):
            return name
    return "unknown"


def inspect(path: Path, list_archive: bool) -> dict[str, object]:
    with path.open("rb") as stream:
        header = stream.read(64)
    kind = detect(header)
    report: dict[str, object] = {
        "name": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "format": kind,
        "header_hex": header.hex(),
    }
    if kind == "zip" and list_archive:
        with zipfile.ZipFile(path) as archive:
            report["members"] = [
                {"path": item.filename, "bytes": item.file_size, "crc32": f"{item.CRC:08x}"}
                for item in archive.infolist()
            ]
    if kind.startswith("squashfs") and len(header) >= 16:
        endian = "<" if kind.endswith("little-endian") else ">"
        report["inode_count"] = struct.unpack_from(f"{endian}I", header, 4)[0]
        report["block_size"] = struct.unpack_from(f"{endian}I", header, 12)[0]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--list", action="store_true", help="list ZIP members")
    args = parser.parse_args()
    missing = [str(path) for path in args.paths if not path.is_file()]
    if missing:
        print("not a file: " + ", ".join(missing), file=sys.stderr)
        return 2
    print(json.dumps([inspect(path, args.list) for path in args.paths], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
