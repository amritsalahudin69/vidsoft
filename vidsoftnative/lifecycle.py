"""Persistent native scene lifecycle, immutable revisions and receipt-backed frames."""
from __future__ import annotations

import copy
import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from vidsoft.core.incremental_motion import (
    canonical_digest,
    file_sha256,
    verify_frame_receipt,
    write_frame_receipt,
)
from vidsoft.runtime.video import encode, frame_paths

from .contracts import plan_job, validate_job
from .scene import compile_scene_assets, load_compiled_scene


_DEPENDENCIES = (
    "vidsoftnative/__init__.py",
    "vidsoftnative/composition.py",
    "vidsoftnative/contracts.py",
    "vidsoftnative/historical_motion.py",
    "vidsoftnative/environment_dynamics.py",
    "vidsoftnative/scene_adapter.py",
    "vidsoftnative/scene.py",
    "vidsoftnative/lifecycle.py",
    "vidsoftnative/provider.json",
    "providers.json",
    "vidsoft/core/incremental_motion.py",
    "vidsoft/core/dynamics.py",
    "vidsoft/runtime/optics_reference.py",
    "vidsoft/runtime/video.py",
)
PROVIDER_VERSION = "2.0.0"


def _candidate_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _source_hashes(candidate_root: Path) -> dict[str, str]:
    result = {}
    for relative in _DEPENDENCIES:
        path = candidate_root / Path(*relative.split("/"))
        if not path.is_file():
            raise FileNotFoundError(f"native provider dependency is missing: {relative}")
        result[relative] = file_sha256(path)
    return result


def _identity_parts(
    job: dict[str, Any],
    revision: int,
    compiled_assets: list[dict[str, Any]],
    source_hashes: dict[str, str],
) -> dict[str, str]:
    environment = {
        "job_environment": job["environment"],
        "compiled_assets": [
            {"path": item["path"], "sha256": item["sha256"]}
            for item in compiled_assets
        ],
    }
    environment_sha = canonical_digest(environment)
    motion_sha = canonical_digest(
        {
            "provider": "vidsoft-native",
            "scene_id": job["scene_id"],
            "scene_revision": revision,
            "environment_sha256": environment_sha,
            "motion": job["motion"],
            "timeline": job["timeline"],
            "dependency_hashes": source_hashes,
        }
    )
    render_sha = canonical_digest(
        {
            "provider": "vidsoft-native",
            "provider_version": PROVIDER_VERSION,
            "size": job["environment"]["size"],
            "output": job["output"],
            "fps": job["timeline"]["fps"],
            "dependency_hashes": source_hashes,
        }
    )
    return {
        "environment_sha256": environment_sha,
        "motion_sha256": motion_sha,
        "render_sha256": render_sha,
    }


def _make_record(
    job: dict[str, Any],
    revision: int,
    compiled_assets: list[dict[str, Any]],
    source_assets: list[dict[str, Any]],
    compiled_scene: dict[str, Any],
    source_hashes: dict[str, str],
) -> dict[str, Any]:
    identities = _identity_parts(job, revision, compiled_assets, source_hashes)
    record = {
        "schema_version": 1,
        "provider": "vidsoft-native",
        "provider_version": PROVIDER_VERSION,
        "scene_id": job["scene_id"],
        "scene_revision": revision,
        "job": job,
        "identities": identities,
        "compiled_assets": compiled_assets,
        "source_assets": source_assets,
        "compiled_scene": compiled_scene,
        "source_hashes": source_hashes,
    }
    record["record_sha256"] = canonical_digest(record)
    return record


def _write_json_atomic(path: Path, value: Any) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary, path)


def _read_record(scene_directory: Path) -> tuple[dict[str, Any], bytes]:
    scene_directory = Path(scene_directory).resolve()
    path = scene_directory / "scene.json"
    try:
        raw = path.read_bytes()
        record = json.loads(raw.decode("utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"native scene does not exist: {path}") from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"native scene record is unreadable: {exc}") from exc
    if not isinstance(record, dict) or record.get("schema_version") != 1:
        raise ValueError("unsupported native scene schema")
    stored_digest = record.get("record_sha256")
    unsigned = {key: value for key, value in record.items() if key != "record_sha256"}
    if not isinstance(stored_digest, str) or stored_digest != canonical_digest(unsigned):
        raise ValueError("native scene record digest mismatch")
    if record.get("provider") != "vidsoft-native":
        raise ValueError("scene provider is not vidsoft-native")
    if type(record.get("scene_revision")) is not int or record["scene_revision"] < 1:
        raise ValueError("native scene revision is invalid")
    required_fields = {
        "scene_id",
        "provider_version",
        "compiled_assets",
        "source_assets",
        "compiled_scene",
        "source_hashes",
        "identities",
    }
    if not required_fields.issubset(record):
        raise ValueError("native scene record is incomplete")
    if (
        not isinstance(record["compiled_assets"], list)
        or not isinstance(record["source_assets"], list)
        or not isinstance(record["compiled_scene"], dict)
        or not isinstance(record["source_hashes"], dict)
    ):
        raise ValueError("native scene record asset metadata is invalid")
    validate_job(record.get("job"))
    expected_ids = _identity_parts(
        record["job"],
        record["scene_revision"],
        record["compiled_assets"],
        record["source_hashes"],
    )
    if record.get("identities") != expected_ids:
        raise ValueError("native scene identities do not match the stored recipe")
    return record, raw


def _verify_source_hashes(
    record: dict[str, Any],
    candidate_root: Path,
) -> None:
    current = _source_hashes(candidate_root)
    if record.get("source_hashes") != current:
        raise ValueError("native scene source dependencies are stale")


def _verify_assets(
    record: dict[str, Any],
    scene_directory: Path,
) -> None:
    root = Path(scene_directory).resolve()
    for asset in record["compiled_assets"]:
        relative = asset.get("path")
        if not isinstance(relative, str):
            raise ValueError("compiled asset path is invalid")
        path = (root / Path(*relative.split("/"))).resolve()
        if not path.is_relative_to(root):
            raise ValueError("compiled asset path escapes the scene directory")
        if not path.is_file():
            raise ValueError(f"compiled scene asset is missing: {relative}")
        if file_sha256(path) != asset.get("sha256"):
            raise ValueError(f"compiled scene asset integrity failure: {relative}")


def inspect_scene(
    scene_directory: Path,
    *,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    root = Path(candidate_root).resolve() if candidate_root else _candidate_root()
    record, _ = _read_record(scene_directory)
    _verify_source_hashes(record, root)
    _verify_assets(record, scene_directory)
    return {
        "status": "INSPECTED",
        "provider": record["provider"],
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "identities": record["identities"],
        "compiled_asset_count": len(record["compiled_assets"]),
        "source_asset_count": len(record["source_assets"]),
        "dimensions": record["job"]["environment"]["size"],
        "timeline": record["job"]["timeline"],
    }


def open_scene(
    scene_directory: Path,
    *,
    candidate_root: Path | None = None,
) -> tuple[Any, dict[str, Any]]:
    root = Path(candidate_root).resolve() if candidate_root else _candidate_root()
    record, _ = _read_record(scene_directory)
    _verify_source_hashes(record, root)
    _verify_assets(record, scene_directory)
    scene = load_compiled_scene(Path(scene_directory).resolve(), record)
    dynamics = record["job"]["motion"].get("environmental_dynamics")
    if dynamics is not None:
        from .scene_adapter import EnvironmentalDynamicsAdapter

        scene = EnvironmentalDynamicsAdapter().attach(scene, dynamics)
    return scene, {
        "status": "OPENED",
        "provider": record["provider"],
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "asset_load_count": scene.asset_loads,
        "compiled_scene_rebuilds": scene.compiled_scene_builds,
        "scene_state_sha256": record["record_sha256"],
    }


def create_scene(
    job: dict[str, Any],
    scene_directory: Path,
    *,
    source_root: Path | None = None,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    plan = plan_job(job)
    if plan["status"] != "PLANNED":
        return plan
    job = validate_job(job)
    destination = Path(scene_directory).resolve()
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    base = Path(candidate_root).resolve() if candidate_root else _candidate_root()
    assets_source = Path(source_root).resolve() if source_root else Path.cwd()
    stage = Path(
        tempfile.mkdtemp(prefix=f".{destination.name}.create-", dir=destination.parent)
    )
    try:
        compiled_assets, source_assets, metadata = compile_scene_assets(
            job,
            stage,
            assets_source,
        )
        hashes = _source_hashes(base)
        record = _make_record(
            job,
            1,
            compiled_assets,
            source_assets,
            metadata,
            hashes,
        )
        (stage / "revisions").mkdir()
        (stage / "renders").mkdir()
        _write_json_atomic(stage / "scene.json", record)
        initial = (stage / "scene.json").read_bytes()
        (stage / "revisions" / "000001.json").write_bytes(initial)
        os.replace(stage, destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return {
        "status": "CREATED",
        "provider": "vidsoft-native",
        "scene_id": record["scene_id"],
        "scene_revision": 1,
        "scene_state_sha256": record["record_sha256"],
        "compiled_asset_count": len(compiled_assets),
        "compiled_scene_builds": 1,
        "destination": str(destination),
    }


def reuse_scene(
    scene_directory: Path,
    job: dict[str, Any] | None = None,
    *,
    candidate_root: Path | None = None,
) -> tuple[Any | None, dict[str, Any]]:
    record, _ = _read_record(scene_directory)
    if job is not None:
        try:
            validate_job(job)
        except (TypeError, ValueError) as exc:
            return None, {
                "status": "BLOCKED",
                "provider": "vidsoft-native",
                "reason": str(exc),
                "rebuild_required": False,
            }
        if canonical_digest(job["environment"]) != canonical_digest(
            record["job"]["environment"]
        ):
            return None, {
                "status": "BLOCKED",
                "provider": "vidsoft-native",
                "reason": "environment or compiled asset request differs from the stored scene",
                "rebuild_required": True,
            }
    scene, result = open_scene(
        scene_directory,
        candidate_root=candidate_root,
    )
    result["status"] = "REUSED"
    result["geometry_reconstruction_count"] = 0
    result["compiled_assets_rebuilt"] = False
    return scene, result


def _merge_patch(target: dict[str, Any], patch: dict[str, Any]) -> None:
    for key, value in patch.items():
        if key in target and isinstance(target[key], dict) and isinstance(value, dict):
            _merge_patch(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


def update_scene(
    scene_directory: Path,
    patch: dict[str, Any],
    *,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    directory = Path(scene_directory).resolve()
    record, old_raw = _read_record(directory)
    root = Path(candidate_root).resolve() if candidate_root else _candidate_root()
    _verify_source_hashes(record, root)
    _verify_assets(record, directory)
    if not isinstance(patch, dict) or not patch:
        return {
            "status": "BLOCKED",
            "provider": "vidsoft-native",
            "reason": "UPDATE requires a non-empty motion, timeline or output patch",
            "rebuild_required": False,
        }
    disallowed = set(patch) - {"motion", "timeline", "output"}
    if disallowed:
        return {
            "status": "BLOCKED",
            "provider": "vidsoft-native",
            "reason": "environment/assets are immutable in UPDATE; CREATE a new scene",
            "rebuild_required": True,
        }
    job = copy.deepcopy(record["job"])
    _merge_patch(job, patch)
    try:
        validate_job(job)
    except (TypeError, ValueError) as exc:
        return {
            "status": "BLOCKED",
            "provider": "vidsoft-native",
            "reason": str(exc),
            "rebuild_required": False,
        }

    history_path = directory / "revisions" / f"{record['scene_revision']:06d}.json"
    if history_path.exists():
        if history_path.read_bytes() != old_raw:
            raise RuntimeError("immutable scene revision history conflicts with current state")
    else:
        history_path.write_bytes(old_raw)

    updated = _make_record(
        job,
        record["scene_revision"] + 1,
        record["compiled_assets"],
        record["source_assets"],
        record["compiled_scene"],
        record["source_hashes"],
    )
    _write_json_atomic(directory / "scene.json", updated)
    return {
        "status": "UPDATED",
        "provider": "vidsoft-native",
        "scene_id": updated["scene_id"],
        "previous_revision": record["scene_revision"],
        "scene_revision": updated["scene_revision"],
        "previous_record_preserved": history_path.read_bytes() == old_raw,
        "compiled_assets_rebuilt": False,
        "scene_state_sha256": updated["record_sha256"],
    }


def evaluate_scene(
    scene_directory: Path,
    time_seconds: float,
    *,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    scene, opened = open_scene(scene_directory, candidate_root=candidate_root)
    state = scene.evaluate(time_seconds)
    return {
        "status": "EVALUATED",
        "scene_id": opened["scene_id"],
        "scene_revision": opened["scene_revision"],
        "asset_load_count": opened["asset_load_count"],
        "compiled_scene_rebuilds": opened["compiled_scene_rebuilds"],
        "state": state,
    }


def _motion_identity(record: dict[str, Any]) -> dict[str, Any]:
    job = record["job"]
    return {
        "schema_version": 1,
        "provider": record["provider"],
        "provider_version": record["provider_version"],
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "environment_sha256": record["identities"]["environment_sha256"],
        "motion_sha256": record["identities"]["motion_sha256"],
        "render_sha256": record["identities"]["render_sha256"],
        "dependencies": record["source_hashes"],
        "timeline": {
            "fps": job["timeline"]["fps"],
            "frames": job["timeline"]["frames"],
            "frame_origin": 1,
            "time_formula": "(frame_index - 1) / fps",
        },
        "output": {"size": job["environment"]["size"]},
    }


def render_scene(
    scene_directory: Path,
    *,
    frame_start: int = 0,
    frame_end: int | None = None,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    opened, open_result = open_scene(scene_directory, candidate_root=candidate_root)
    record = opened.record
    total_frames = opened.timeline["frames"]
    if frame_end is None:
        frame_end = total_frames
    if (
        type(frame_start) is not int
        or type(frame_end) is not int
        or frame_start < 0
        or frame_end <= frame_start
        or frame_end > total_frames
    ):
        raise ValueError(f"frame range must be a non-empty half-open range within 0..{total_frames}")

    identity = _motion_identity(record)
    identity_sha = canonical_digest(identity)
    render_root = Path(scene_directory).resolve() / "renders" / identity_sha
    frame_directory = render_root / "frames"
    receipt_directory = render_root / "receipts"
    frame_directory.mkdir(parents=True, exist_ok=True)
    receipt_directory.mkdir(parents=True, exist_ok=True)
    hits = 0
    misses = 0
    frame_seconds = []
    started = time.perf_counter()
    for index in range(frame_start, frame_end):
        frame_path = frame_directory / f"{index:06d}.png"
        receipt_path = receipt_directory / f"{index + 1:06d}.json"
        valid, _reason = verify_frame_receipt(
            receipt_path,
            frame_path,
            identity,
            index + 1,
        )
        if valid:
            hits += 1
            continue
        frame_started = time.perf_counter()
        frame, _state = opened.render_at(index / opened.timeline["fps"])
        frame.save(
            frame_path,
            format="PNG",
            optimize=False,
            compress_level=1,
        )
        write_frame_receipt(
            receipt_path,
            frame_path,
            identity,
            index + 1,
        )
        frame_seconds.append(time.perf_counter() - frame_started)
        misses += 1
    elapsed = time.perf_counter() - started
    return {
        "status": "RENDERED",
        "provider": "vidsoft-native",
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "scene_state_sha256": record["record_sha256"],
        "motion_identity_sha256": identity_sha,
        "frame_range": [frame_start, frame_end],
        "frame_count": frame_end - frame_start,
        "cache_hits": hits,
        "cache_misses": misses,
        "compiled_scene_rebuilds": opened.compiled_scene_builds,
        "asset_load_count": open_result["asset_load_count"],
        "geometry_reconstruction_count": 0,
        "elapsed_seconds": elapsed,
        "rendered_frame_seconds": {
            "total": sum(frame_seconds),
            "mean": sum(frame_seconds) / len(frame_seconds) if frame_seconds else 0.0,
            "max": max(frame_seconds) if frame_seconds else 0.0,
        },
        "frames_directory": str(frame_directory),
        "receipts_directory": str(receipt_directory),
    }


def export_scene(
    scene_directory: Path,
    output_path: Path,
    *,
    candidate_root: Path | None = None,
) -> dict[str, Any]:
    result = render_scene(scene_directory, candidate_root=candidate_root)
    directory = Path(scene_directory).resolve()
    record, _ = _read_record(directory)
    identity = _motion_identity(record)
    render_root = directory / "renders" / canonical_digest(identity)
    frames_directory = render_root / "frames"
    receipts_directory = render_root / "receipts"
    paths = frame_paths(frames_directory)
    expected = record["job"]["timeline"]["frames"]
    if len(paths) != expected:
        raise RuntimeError("EXPORT blocked until every frame in the caller timeline is present")
    for index, frame_path in enumerate(paths):
        valid, reason = verify_frame_receipt(
            receipts_directory / f"{index + 1:06d}.json",
            frame_path,
            identity,
            index + 1,
        )
        if not valid:
            raise RuntimeError(f"EXPORT frame receipt validation failed: {reason}")
    encoded = encode(
        frames_directory,
        output_path,
        record["job"]["timeline"]["fps"],
        pitch=record["job"]["output"]["pitch"],
        mode=record["job"]["output"]["optical_mode"],
    )
    return {
        "status": "EXPORTED",
        "provider": "vidsoft-native",
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "render": result,
        "encoding": encoded,
        "artifact_count": 1,
    }
