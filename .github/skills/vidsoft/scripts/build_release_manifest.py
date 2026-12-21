#!/usr/bin/env python3
"""Build the deterministic VIDSOFT 1.0.0 package manifest."""

import argparse
import hashlib
import json
from pathlib import Path

VERSION = "1.0.0"
STATUS = "STABLE"
MANIFEST_NAME = "manifest.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="VIDSOFT package root")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        parser.error("--root must be a directory")

    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise SystemExit(f"Refusing symlink: {path.relative_to(root)}")
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative == MANIFEST_NAME:
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            raise SystemExit(f"Remove Python cache before packaging: {relative}")
        files[relative] = hashlib.sha256(path.read_bytes()).hexdigest()

    manifest = {
        "version": VERSION,
        "status": STATUS,
        "files": files,
    }
    destination = root / MANIFEST_NAME
    destination.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "status": "WRITTEN",
        "version": VERSION,
        "status_label": STATUS,
        "files": len(files),
        "manifest": destination.as_posix(),
    }, indent=2))


if __name__ == "__main__":
    main()
