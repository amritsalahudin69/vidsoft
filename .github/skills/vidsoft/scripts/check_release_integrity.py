#!/usr/bin/env python3
"""Verify VIDSOFT release hashes, package inventory and local Markdown links."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

VERSION = "1.1.0"
STATUS = "STABLE"
MANIFEST_NAME = "manifest.json"
REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "INSTALL.md",
    "CHANGELOG.md",
    "TSA_STATE.md",
    "TSA_KNOWLEDGE.md",
    "CAPABILITY_MATRIX.md",
    "RUNTIME_COMPATIBILITY.md",
    "KNOWN_LIMITATIONS.md",
    "MIGRATION.md",
    "TSAVSKILL_INTEGRATION.md",
    "RELEASE_VALIDATION.md",
    "manifest.json",
    "core/providers.json",
    "runtime/optics_reference.py",
    "subskills/vidsoft-blender/SKILL.md",
    "scripts/build_release_manifest.py",
    "core/execute_motion.py",
    "core/incremental_motion.py",
    "core/scene_identity.py",
    "subskills/vidsoft-blender/render_motion_reuse.py",
    "subskills/vidsoft-blender/scene_lifecycle.py",
    "subskills/vidsoft-blender/scene_signature.py",
    "tests/test_incremental_motion.py",
    "tests/test_scene_identity.py",
)
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+[^)]*)?\)")


def safe_manifest_path(value):
    if not isinstance(value, str) or "\\" in value:
        return False
    path = PurePosixPath(value)
    return (
        value not in ("", MANIFEST_NAME)
        and not path.is_absolute()
        and all(part not in ("", ".", "..") for part in path.parts)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="VIDSOFT package root")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    issues = []
    manifest_path = root / MANIFEST_NAME

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "FAIL", "issues": [f"manifest: {error}"]}, indent=2))
        return 1

    if manifest.get("version") != VERSION:
        issues.append(f"unexpected manifest version: {manifest.get('version')!r}")
    if manifest.get("status") != STATUS:
        issues.append(f"unexpected manifest status: {manifest.get('status')!r}")
    expected = manifest.get("files")
    if not isinstance(expected, dict):
        issues.append("manifest files must be an object")
        expected = {}

    for relative, digest in sorted(expected.items()):
        if not safe_manifest_path(relative):
            issues.append(f"unsafe manifest path: {relative!r}")
            continue
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            issues.append(f"invalid SHA-256 value: {relative}")
            continue
        target = root.joinpath(*PurePosixPath(relative).parts)
        if not target.is_file() or target.is_symlink():
            issues.append(f"missing or non-regular file: {relative}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            issues.append(f"SHA-256 mismatch: {relative}")

    actual_files = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            issues.append(f"symlink is not allowed: {path.relative_to(root).as_posix()}")
        elif path.is_file():
            relative = path.relative_to(root).as_posix()
            if relative == MANIFEST_NAME:
                continue
            actual_files.add(relative)
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                issues.append(f"Python cache in release: {relative}")
    expected_files = set(expected)
    for relative in sorted(expected_files - actual_files):
        if safe_manifest_path(relative):
            issues.append(f"manifest entry not packaged: {relative}")
    for relative in sorted(actual_files - expected_files):
        issues.append(f"unmanifested package file: {relative}")

    for relative in REQUIRED_FILES:
        if not (root / Path(*PurePosixPath(relative).parts)).is_file():
            issues.append(f"required file missing: {relative}")

    markdown_files = sorted(root.rglob("*.md"))
    for markdown in markdown_files:
        text = markdown.read_text(encoding="utf-8", errors="replace")
        for match in LINK_PATTERN.finditer(text):
            destination = match.group(1).strip("<>")
            parsed = urlsplit(destination)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            relative_path = unquote(parsed.path).replace("\\", "/")
            target = (markdown.parent / Path(*PurePosixPath(relative_path).parts)).resolve()
            if not target.is_relative_to(root) or not target.exists():
                rel_source = markdown.relative_to(root).as_posix()
                issues.append(f"broken internal link in {rel_source}: {destination}")

    result = {
        "status": "PASS" if not issues else "FAIL",
        "version": manifest.get("version"),
        "hashed_files": len(expected),
        "actual_files_excluding_manifest": len(actual_files),
        "markdown_files_checked": len(markdown_files),
        "issues": issues,
        "manifest_self_hash": "EXCLUDED",
    }
    print(json.dumps(result, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
