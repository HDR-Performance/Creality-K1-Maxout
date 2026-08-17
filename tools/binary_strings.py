#!/usr/bin/env python3
"""Extract useful printable strings from firmware executables without executing them."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


DEFAULT_TERMS = (
    "ota|upgrade|update|rollback|version|partition|mmc|rootfs|kernel|uboot|"
    "decrypt|encrypt|password|verify|signature|certificate|hash|md5|sha|7z"
)


def strings(data: bytes, minimum: int) -> list[str]:
    pattern = rb"[\x20-\x7e]{" + str(minimum).encode("ascii") + rb",}"
    return [value.decode("ascii") for value in re.findall(pattern, data)]


def inspect(path: Path, minimum: int, query: re.Pattern[str]) -> dict[str, object]:
    values = strings(path.read_bytes(), minimum)
    matches = [
        {"ordinal": index, "value": value}
        for index, value in enumerate(values)
        if query.search(value)
    ]
    return {"path": str(path), "string_count": len(values), "matches": matches}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--min-length", type=int, default=5)
    parser.add_argument("--terms", default=DEFAULT_TERMS, help="case-insensitive regex")
    args = parser.parse_args()
    missing = [str(path) for path in args.paths if not path.is_file()]
    if missing:
        parser.error("not a file: " + ", ".join(missing))
    query = re.compile(args.terms, re.IGNORECASE)
    report = [inspect(path, args.min_length, query) for path in args.paths]
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
