"""Content-addressed identities and receipts for bounded motion rendering."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any


MOTION_DEPENDENCIES = (
    "core/incremental_motion.py",
    "core/execute_motion.py",
    "core/routing.py",
    "core/dynamics.py",
    "core/video_delivery.py",
    "core/scene_identity.py",
    "runtime/video.py",
    "runtime/optics_reference.py",
    "subskills/vidsoft-blender/provider_motion.py",
    "subskills/vidsoft-blender/render_motion.py",
    "subskills/vidsoft-blender/render_motion_reuse.py",
    "subskills/vidsoft-blender/native/lighting.py",
    "subskills/vidsoft-blender/scene_signature.py",
)

RENDER_SETTINGS = {
    "engine": "CYCLES",
    "samples": 8,
    "animated_seed": False,
    "seed": 123,
    "image_format": "PNG",
    "color_mode": "RGB",
    "color_depth": "8",
}


def canonical_digest(value: Any) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def motion_source_hashes(skill_root: Path) -> dict[str, str]:
    root = Path(skill_root)
    hashes = {}
    for relative in MOTION_DEPENDENCIES:
        path = root.joinpath(*relative.split("/"))
        if not path.is_file():
            raise FileNotFoundError(f"motion dependency missing: {relative}")
        hashes[relative] = file_sha256(path)
    return hashes


def validate_frame_range(frame_start: int, frame_end: int | None, total_frames: int) -> tuple[int, int]:
    if type(total_frames) is not int or total_frames < 1:
        raise ValueError("timeline frame count must be positive")
    if frame_end is None:
        frame_end = total_frames
    if (
        type(frame_start) is not int
        or type(frame_end) is not int
        or frame_start < 1
        or frame_end < frame_start
        or frame_end > total_frames
    ):
        raise ValueError(f"frame range must be within 1..{total_frames}")
    return frame_start, frame_end


def make_motion_identity(
    *,
    skill_root: Path,
    source_record: dict[str, Any],
    recipe: dict[str, Any],
    timing: dict[str, Any],
    effects: dict[str, Any],
    output: dict[str, Any],
    runtime_version: str,
) -> dict[str, Any]:
    scene_revision = source_record["scene_revision"] + 1
    return {
        "schema_version": 1,
        "provider": "vidsoft-blender",
        "provider_version": "peo03-motion-1",
        "scene_id": source_record["scene_id"],
        "source_scene_revision": source_record["scene_revision"],
        "scene_revision": scene_revision,
        "environment_recipe_sha256": source_record["environment"]["recipe_sha256"],
        "source_blend_sha256": source_record["native_blend"]["sha256"],
        "runtime_version": runtime_version,
        "camera": recipe["camera"],
        "timeline": {
            "fps": timing["fps"],
            "frames": timing["frames"],
            "frame_origin": 1,
            "time_formula": "(frame_index - 1) / fps",
        },
        "effects": effects,
        "output": output,
        "render_settings": dict(RENDER_SETTINGS),
        "dependencies": motion_source_hashes(skill_root),
    }


def frame_cache_key(motion_identity: dict[str, Any], frame_index: int) -> tuple[str, float]:
    timeline = motion_identity["timeline"]
    if type(frame_index) is not int or not 1 <= frame_index <= timeline["frames"]:
        raise ValueError("frame index is outside the motion timeline")
    frame_time = (frame_index - 1) / timeline["fps"]
    key = canonical_digest({
        "motion_identity_sha256": canonical_digest(motion_identity),
        "scene_revision": motion_identity["scene_revision"],
        "frame_index": frame_index,
        "frame_time_seconds": frame_time,
    })
    return key, frame_time


def write_frame_receipt(
    receipt_path: Path,
    frame_path: Path,
    motion_identity: dict[str, Any],
    frame_index: int,
) -> dict[str, Any]:
    key, frame_time = frame_cache_key(motion_identity, frame_index)
    raw_path = Path(frame_path)
    receipt = {
        "schema_version": 1,
        "frame_index": frame_index,
        "frame_time_seconds": frame_time,
        "cache_key": key,
        "raw_sha256": file_sha256(raw_path),
        "size_bytes": raw_path.stat().st_size,
    }
    target = Path(receipt_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(receipt, sort_keys=True), encoding="utf-8")
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return receipt


def verify_frame_receipt(
    receipt_path: Path,
    frame_path: Path,
    motion_identity: dict[str, Any],
    frame_index: int,
) -> tuple[bool, str]:
    receipt_path = Path(receipt_path)
    frame_path = Path(frame_path)
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False, "receipt missing"
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False, "receipt unreadable"
    try:
        expected_key, expected_time = frame_cache_key(motion_identity, frame_index)
    except (KeyError, TypeError, ValueError):
        return False, "motion identity invalid"
    expected_fields = {
        "schema_version": 1,
        "frame_index": frame_index,
        "frame_time_seconds": expected_time,
        "cache_key": expected_key,
    }
    if not isinstance(receipt, dict) or any(
        receipt.get(key) != value for key, value in expected_fields.items()
    ):
        return False, "receipt identity stale or mismatched"
    try:
        if not frame_path.is_file():
            return False, "raw frame missing"
        if receipt.get("size_bytes") != frame_path.stat().st_size:
            return False, "raw frame size mismatch"
        if receipt.get("raw_sha256") != file_sha256(frame_path):
            return False, "raw frame SHA-256 mismatch"
        from PIL import Image

        with Image.open(frame_path) as image:
            image.verify()
        with Image.open(frame_path) as image:
            if image.mode != "RGB":
                return False, "raw frame is not RGB"
            if list(image.size) != motion_identity["output"]["size"]:
                return False, "raw frame dimensions mismatch"
    except (OSError, ValueError, KeyError, TypeError):
        return False, "raw frame is corrupt or invalid"
    return True, "valid"
