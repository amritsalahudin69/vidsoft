"""Persistent, content-addressed identity for reusable VIDSOFT Blender scenes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
DEPENDENCIES = (
    "core/scene_identity.py",
    "core/execute.py",
    "core/routing.py",
    "core/environment_intent.py",
    "subskills/vidsoft-blender/provider.py",
    "subskills/vidsoft-blender/scene_lifecycle.py",
    "subskills/vidsoft-blender/scene_signature.py",
    "subskills/vidsoft-blender/render_scene.py",
    "subskills/vidsoft-blender/spec.py",
    "subskills/vidsoft-blender/route_recipe.py",
    "subskills/vidsoft-blender/native/architecture.py",
    "subskills/vidsoft-blender/native/geometry.py",
    "subskills/vidsoft-blender/native/landscape.py",
    "subskills/vidsoft-blender/native/lighting.py",
    "subskills/vidsoft-blender/native/materials.py",
    "subskills/vidsoft-blender/native/vegetation.py",
)


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def digest_json(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value)).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def environment_recipe(recipe: dict[str, Any]) -> dict[str, Any]:
    """Fields that construct geometry, materials and static environment lighting."""
    return {
        key: recipe[key]
        for key in ("terrain", "season", "time", "seed", "components")
    }


def render_identity(recipe: dict[str, Any], output: dict[str, Any]) -> dict[str, Any]:
    """Camera, output layout and optical settings are not environment identity."""
    return {
        "camera": recipe["camera"],
        "size": recipe["size"],
        "optical": {
            "artifact": output["artifact"],
            "mode": output["optical_mode"],
            "pitch": output["pitch"],
        },
        "timeline": None,
    }


def source_hashes(skill_root: Path) -> dict[str, str]:
    hashes = {}
    for relative in DEPENDENCIES:
        path = skill_root / Path(*relative.split("/"))
        if not path.is_file():
            raise FileNotFoundError(f"scene dependency missing: {relative}")
        hashes[relative] = file_sha256(path)
    return hashes


def make_record(
    *,
    skill_root: Path,
    record_path: Path,
    blend_path: Path,
    scene_id: str,
    scene_revision: int,
    recipe: dict[str, Any],
    output: dict[str, Any],
    runtime_version: str,
    signatures: dict[str, Any],
    resources: dict[str, Any],
) -> dict[str, Any]:
    record_path = record_path.resolve()
    blend_path = blend_path.resolve()
    if not blend_path.is_file():
        raise FileNotFoundError(f"native scene missing: {blend_path}")
    environment = environment_recipe(recipe)
    rendering = render_identity(recipe, output)
    try:
        relative_blend = blend_path.relative_to(record_path.parent.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError("native scene must be inside the identity record directory") from exc
    return {
        "schema_version": SCHEMA_VERSION,
        "scene_id": scene_id,
        "scene_revision": scene_revision,
        "provider": "vidsoft-blender",
        "runtime_version": runtime_version,
        "environment": {
            "recipe": environment,
            "recipe_sha256": digest_json(environment),
            "source_hashes": source_hashes(skill_root),
        },
        "render": {
            "identity": rendering,
            "identity_sha256": digest_json(rendering),
        },
        "native_blend": {
            "path": relative_blend,
            "sha256": file_sha256(blend_path),
        },
        "signatures": signatures,
        "resources": resources,
    }


def _read_record(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid scene identity record: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported scene identity schema")
    required = {
        "scene_id", "scene_revision", "provider", "runtime_version",
        "environment", "render", "native_blend", "signatures",
    }
    if not required.issubset(value):
        raise ValueError("scene identity record is incomplete")
    if not isinstance(value["scene_id"], str) or not value["scene_id"]:
        raise ValueError("scene identity ID is invalid")
    if type(value["scene_revision"]) is not int or value["scene_revision"] < 1:
        raise ValueError("scene identity revision is invalid")
    environment = value["environment"]
    rendering = value["render"]
    if not isinstance(environment, dict) or not isinstance(environment.get("recipe"), dict):
        raise ValueError("scene environment identity is invalid")
    try:
        environment_digest = digest_json(environment["recipe"])
        render_digest = (
            digest_json(rendering["identity"])
            if isinstance(rendering, dict) and isinstance(rendering.get("identity"), dict)
            else None
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("scene identity contains non-canonical data") from exc
    if environment.get("recipe_sha256") != environment_digest:
        raise ValueError("scene environment digest does not match its recipe")
    if not isinstance(environment.get("source_hashes"), dict):
        raise ValueError("scene dependency hashes are invalid")
    if not isinstance(rendering, dict) or not isinstance(rendering.get("identity"), dict):
        raise ValueError("scene render identity is invalid")
    if rendering.get("identity_sha256") != render_digest:
        raise ValueError("scene render digest does not match its identity")
    blend = value["native_blend"]
    if not isinstance(blend, dict) or not isinstance(blend.get("path"), str):
        raise ValueError("native blend reference is invalid")
    return value


def check_compatibility(
    *,
    skill_root: Path,
    record_path: Path,
    recipe: dict[str, Any] | None = None,
    output: dict[str, Any] | None = None,
    action: str = "INSPECT",
    expected_runtime_version: str | None = None,
) -> dict[str, Any]:
    """Dry-run scene compatibility; this function never starts Blender."""
    record_path = record_path.resolve()
    blockers: list[dict[str, str]] = []
    try:
        record = _read_record(record_path)
    except ValueError as exc:
        return {
            "status": "BLOCKED",
            "action": action,
            "process_launch_permitted": False,
            "blockers": [{"code": "INVALID_IDENTITY", "message": str(exc)}],
        }

    if record.get("provider") != "vidsoft-blender":
        blockers.append({"code": "PROVIDER_MISMATCH", "message": "provider is not vidsoft-blender"})

    current_sources = source_hashes(skill_root)
    if record["environment"].get("source_hashes") != current_sources:
        blockers.append({
            "code": "STALE_SOURCE",
            "message": "one or more scene construction dependencies changed",
        })

    blend_info = record["native_blend"]
    blend_path = (record_path.parent / blend_info.get("path", "")).resolve()
    if not blend_path.is_relative_to(record_path.parent.resolve()):
        blockers.append({"code": "UNSAFE_BLEND_PATH", "message": "native blend path escapes record directory"})
    elif not blend_path.is_file():
        blockers.append({"code": "MISSING_BLEND", "message": "native .blend file does not exist"})
    elif file_sha256(blend_path) != blend_info.get("sha256"):
        blockers.append({"code": "STALE_BLEND", "message": "native .blend SHA-256 does not match the record"})

    if action in {"OPEN", "REUSE"}:
        if not expected_runtime_version:
            blockers.append({
                "code": "RUNTIME_VERSION_REQUIRED",
                "message": "supply the expected Blender version for a pre-launch compatibility check",
            })
        elif record.get("runtime_version") != expected_runtime_version:
            blockers.append({
                "code": "RUNTIME_MISMATCH",
                "message": f"scene requires {record.get('runtime_version')}; requested {expected_runtime_version}",
            })

    if recipe is not None:
        environment = environment_recipe(recipe)
        if digest_json(environment) != record["environment"].get("recipe_sha256"):
            blockers.append({
                "code": "ENVIRONMENT_MISMATCH",
                "message": "requested environment recipe differs from the stored scene",
            })
        if output is None:
            blockers.append({"code": "OUTPUT_REQUIRED", "message": "render output settings are required"})
        else:
            current_render = render_identity(recipe, output)
            stored_render = record["render"].get("identity")
            if action == "OPEN" and current_render != stored_render:
                blockers.append({
                    "code": "OPEN_IDENTITY_MISMATCH",
                    "message": "OPEN requires the original camera and render identity",
                })
            elif action == "REUSE":
                if not isinstance(stored_render, dict):
                    blockers.append({"code": "INVALID_RENDER_IDENTITY", "message": "stored render identity is invalid"})
                else:
                    old_without_camera = {k: v for k, v in stored_render.items() if k != "camera"}
                    new_without_camera = {k: v for k, v in current_render.items() if k != "camera"}
                    if new_without_camera != old_without_camera:
                        blockers.append({
                            "code": "NON_CAMERA_CHANGE",
                            "message": "REUSE permits camera-only changes; size, output and timeline must match",
                        })
                    if current_render.get("camera") == stored_render.get("camera"):
                        blockers.append({
                            "code": "CAMERA_UNCHANGED",
                            "message": "REUSE requires a changed caller-supplied camera",
                        })

    return {
        "status": "BLOCKED" if blockers else "COMPATIBLE",
        "action": action,
        "scene_id": record.get("scene_id"),
        "scene_revision": record.get("scene_revision"),
        "environment_recipe_sha256": record["environment"].get("recipe_sha256"),
        "native_blend": str(blend_path),
        "process_launch_required": action in {"OPEN", "REUSE"},
        "process_launch_permitted": action in {"OPEN", "REUSE"} and not blockers,
        "runtime_version_preflight": (
            "MATCHED_TO_CALLER_EXPECTATION"
            if expected_runtime_version and expected_runtime_version == record.get("runtime_version")
            else "NOT_CHECKED"
        ),
        "blockers": blockers,
        "record": record,
    }
