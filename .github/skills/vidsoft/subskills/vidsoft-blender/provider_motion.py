"""Blender motion provider with legacy build and PEO-03 incremental reuse paths."""
from __future__ import annotations

import copy
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

from core.incremental_motion import (
    file_sha256,
    frame_cache_key,
    make_motion_identity,
    validate_frame_range,
    verify_frame_receipt,
)
from core.scene_identity import (
    check_compatibility,
    digest_json,
    environment_recipe,
)
from core.dynamics import validate as validate_motion

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RESULT_MARKER = "PEO03_MOTION_RESULT="


def _legacy_execute(job, destination, executable):
    destination = Path(destination).resolve()
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        spec = temp / "job.json"
        spec.write_text(json.dumps(job), encoding="utf-8")
        command = [
            executable, "-b", "--factory-startup", "-t", "8",
            "--python-exit-code", "1",
            "--python", str(HERE / "render_motion.py"),
            "--", str(spec), str(destination),
        ]
        log_path = temp / "render.log"
        with log_path.open("w", encoding="utf-8") as stream:
            process = subprocess.run(
                command,
                stdout=stream,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
            )
        if destination.is_dir():
            (destination / "render.log").write_bytes(log_path.read_bytes())
        if process.returncode:
            raise RuntimeError(
                f"provider exited {process.returncode}: "
                f"{log_path.read_text(encoding='utf-8')[-1500:]}"
            )
    return {
        "source_artifact": "native.blend",
        "frames_artifact": "frames",
        "evidence_artifact": "source_evidence.json",
        "log_artifact": "render.log",
    }


def _version_tuple(value):
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", str(value))
    return tuple(int(part) for part in match.groups()) if match else None


def _probe_runtime(executable):
    started = time.perf_counter()
    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, {
            "status": "BLOCKED",
            "blockers": [f"Blender runtime preflight failed: {exc}"],
            "process_count": 0,
            "wall_seconds": time.perf_counter() - started,
        }
    output = result.stdout + result.stderr
    version = _version_tuple(output)
    if result.returncode or version is None:
        return None, {
            "status": "BLOCKED",
            "blockers": ["Blender --version did not return a parseable version"],
            "process_count": 1,
            "wall_seconds": time.perf_counter() - started,
            "output": output[-1000:],
        }
    return version, {
        "status": "PASS",
        "process_count": 1,
        "wall_seconds": time.perf_counter() - started,
        "reported_version": output.splitlines()[0] if output.splitlines() else "",
    }


def _check_source_record(record_path, job, runtime_version, skill_root):
    preflight = check_compatibility(
        skill_root=skill_root,
        record_path=record_path,
        action="INSPECT",
    )
    if preflight["status"] != "COMPATIBLE":
        return preflight
    record = preflight["record"]
    if _version_tuple(record["runtime_version"]) != runtime_version:
        return {
            "status": "BLOCKED",
            "action": "MOTION",
            "scene_id": record.get("scene_id"),
            "scene_revision": record.get("scene_revision"),
            "process_launch_permitted": False,
            "blockers": [{
                "code": "RUNTIME_MISMATCH",
                "message": (
                    f"scene requires {record['runtime_version']}; "
                    f"installed Blender is {'.'.join(map(str, runtime_version))}"
                ),
            }],
        }
    requested_environment = digest_json(environment_recipe(job["recipe"]))
    if requested_environment != record["environment"]["recipe_sha256"]:
        return {
            "status": "BLOCKED",
            "action": "MOTION",
            "scene_id": record.get("scene_id"),
            "scene_revision": record.get("scene_revision"),
            "process_launch_permitted": False,
            "blockers": [{
                "code": "ENVIRONMENT_MISMATCH",
                "message": "motion reuse requires the stored environment recipe",
            }],
        }
    motion_identity = record.get("motion_identity")
    if motion_identity is not None:
        if record.get("motion_identity_sha256") != digest_json(motion_identity):
            return {
                "status": "BLOCKED",
                "action": "MOTION",
                "scene_id": record.get("scene_id"),
                "scene_revision": record.get("scene_revision"),
                "process_launch_permitted": False,
                "blockers": [{
                    "code": "INVALID_MOTION_IDENTITY",
                    "message": "stored motion identity digest is invalid",
                }],
            }
    else:
        stored_render = record["render"]["identity"]
        stored_output = {
            "artifact": stored_render["optical"]["artifact"],
            "size": stored_render["size"],
            "optical_mode": stored_render["optical"]["mode"],
            "pitch": stored_render["optical"]["pitch"],
        }
        validation_recipe = copy.deepcopy(job["recipe"])
        validation_recipe["camera"] = stored_render["camera"]
        validation_recipe["size"] = stored_render["size"]
        preflight = check_compatibility(
            skill_root=skill_root,
            record_path=record_path,
            recipe=validation_recipe,
            output=stored_output,
            action="OPEN",
            expected_runtime_version=record["runtime_version"],
        )
        if preflight["status"] != "COMPATIBLE":
            return preflight
        record = preflight["record"]
    return {
        "status": "COMPATIBLE",
        "action": "MOTION",
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "native_blend": preflight.get("native_blend"),
        "process_launch_permitted": True,
        "record": record,
        "blockers": [],
    }


def _read_record(path):
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid scene identity record: {exc}") from exc
    if not isinstance(record, dict):
        raise ValueError("scene identity record must be an object")
    return record


def _atomic_json(path, value):
    target = Path(path)
    temporary = target.with_name("." + target.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
    temporary.replace(target)


def _run_blender(executable, request, destination):
    with tempfile.TemporaryDirectory() as temp_dir:
        spec = Path(temp_dir) / "motion-request.json"
        spec.write_text(json.dumps(request), encoding="utf-8")
        command = [
            executable, "-b", "--factory-startup", "-t", "8",
            "--python-exit-code", "1",
            "--python", str(HERE / "render_motion.py"),
            "--", str(spec), str(destination),
        ]
        started = time.perf_counter()
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        wall_seconds = time.perf_counter() - started
    log = process.stdout + process.stderr
    (Path(destination) / "render.log").write_text(log, encoding="utf-8")
    if process.returncode:
        raise RuntimeError(
            f"motion provider exited {process.returncode}: {log[-2500:]}"
        )
    result = None
    for line in log.splitlines():
        if line.startswith(RESULT_MARKER):
            result = json.loads(line[len(RESULT_MARKER):])
    if not isinstance(result, dict):
        raise RuntimeError("motion provider omitted PEO-03 process evidence")
    return result, wall_seconds, log


def _frame_paths(destination, frame_index):
    root = Path(destination)
    return (
        root / "frames" / f"{frame_index - 1:06d}.png",
        root / "receipts" / f"{frame_index:06d}.json",
    )


def execute_incremental(
    job,
    destination,
    executable,
    *,
    scene_record,
    frame_start=1,
    frame_end=None,
    resume=False,
):
    destination = Path(destination).resolve()
    source_path = Path(scene_record).resolve()
    timing, effects = validate_motion(job.get("timing"), job.get("effects"))
    if set(effects) != {"vegetation_wind"}:
        return {
            "status": "BLOCKED",
            "action": "MOTION",
            "process_launch_permitted": False,
            "blockers": [
                "PEO-03 native reuse currently supports the verified vegetation_wind effect only"
            ],
        }
    start, end = validate_frame_range(frame_start, frame_end, timing["frames"])
    version, runtime_probe = _probe_runtime(executable)
    if runtime_probe["status"] != "PASS":
        return runtime_probe
    source_check = _check_source_record(source_path, job, version, ROOT)
    if source_check["status"] != "COMPATIBLE":
        source_check["runtime_probe"] = runtime_probe
        return source_check
    source_record = source_check["record"]
    output = dict(job["output"])
    identity = make_motion_identity(
        skill_root=ROOT,
        source_record=source_record,
        recipe=job["recipe"],
        timing=timing,
        effects=effects,
        output=output,
        runtime_version=source_record["runtime_version"],
    )
    identity_digest = digest_json(identity)
    if resume:
        if not destination.is_dir():
            raise FileNotFoundError(f"resume destination does not exist: {destination}")
        destination_record_path = destination / "scene_identity.json"
        resume_check = check_compatibility(
            skill_root=ROOT,
            record_path=destination_record_path,
            action="INSPECT",
        )
        if resume_check["status"] != "COMPATIBLE":
            return resume_check
        motion_record = resume_check["record"]
        if (
            motion_record.get("motion_identity") != identity
            or motion_record.get("motion_identity_sha256") != identity_digest
        ):
            return {
                "status": "BLOCKED",
                "action": "RESUME",
                "process_launch_permitted": False,
                "blockers": [{
                    "code": "MOTION_IDENTITY_MISMATCH",
                    "message": "resume inputs differ; use a new destination for this revision",
                }],
                "runtime_probe": runtime_probe,
            }
        if (
            _version_tuple(motion_record["runtime_version"]) != version
            or motion_record["scene_revision"] != identity["scene_revision"]
        ):
            return {
                "status": "BLOCKED",
                "action": "RESUME",
                "process_launch_permitted": False,
                "blockers": [{
                    "code": "RESUME_REVISION_MISMATCH",
                    "message": "stored motion revision or runtime is stale",
                }],
                "runtime_probe": runtime_probe,
            }
        motion_record = copy.deepcopy(motion_record)
        scene_path = destination / "native.blend"
        blender_action = "RESUME"
        blender_source_record = motion_record
    else:
        if destination.exists():
            raise FileExistsError(destination)
        motion_record = copy.deepcopy(source_record)
        motion_record["scene_revision"] = identity["scene_revision"]
        motion_record["native_blend"] = {
            "path": "native.blend",
            "sha256": "",
        }
        motion_record["motion_identity"] = identity
        motion_record["motion_identity_sha256"] = identity_digest
        scene_path = source_path.parent.joinpath(
            *source_record["native_blend"]["path"].split("/")
        )
        blender_action = "PREPARE"
        blender_source_record = source_record

    destination.parent.mkdir(parents=True, exist_ok=True)
    if not resume:
        destination.mkdir()
    lock_path = destination / ".peo03.lock"
    try:
        lock = lock_path.open("x", encoding="utf-8")
    except FileExistsError:
        raise RuntimeError(f"motion cache is already in use: {destination}") from None
    lock.close()
    run_started = time.perf_counter()
    try:
        for folder in ("frames", "receipts"):
            (destination / folder).mkdir(exist_ok=True)
        requested = list(range(start, end + 1))
        cache_hits = []
        rejected = []
        to_render = []
        for frame_index in requested:
            frame_path, receipt_path = _frame_paths(destination, frame_index)
            valid, reason = verify_frame_receipt(
                receipt_path, frame_path, identity, frame_index
            )
            if valid:
                cache_hits.append(frame_index)
            else:
                if receipt_path.exists() or frame_path.exists():
                    rejected.append({"frame_index": frame_index, "reason": reason})
                to_render.append(frame_index)
        process_result = None
        process_wall_seconds = 0.0
        if to_render or blender_action == "PREPARE":
            request = {
                "action": blender_action,
                "destination": str(destination),
                "scene_path": str(scene_path),
                "source_record": blender_source_record,
                "motion_record": motion_record,
                "motion_identity": identity,
                "expected_runtime_version": source_record["runtime_version"],
                "recipe": job["recipe"],
                "timing": timing,
                "effects": effects,
                "output": output,
                "frame_indices": to_render,
                "frame_cache_keys": {
                    str(index): frame_cache_key(identity, index)[0]
                    for index in to_render
                },
            }
            process_result, process_wall_seconds, _ = _run_blender(
                executable, {"_peo03_request": request, **job}, destination
            )
        latest_record = _read_record(destination / "scene_identity.json")
        postflight = check_compatibility(
            skill_root=ROOT,
            record_path=destination / "scene_identity.json",
            action="INSPECT",
        )
        if postflight["status"] != "COMPATIBLE":
            raise RuntimeError(f"saved motion scene failed integrity check: {postflight}")
        all_valid = []
        for frame_index in range(1, timing["frames"] + 1):
            frame_path, receipt_path = _frame_paths(destination, frame_index)
            valid, _ = verify_frame_receipt(
                receipt_path, frame_path, identity, frame_index
            )
            if valid:
                all_valid.append(frame_index)
        complete = len(all_valid) == timing["frames"]
        process_evidence = process_result or {}
        if not process_evidence:
            previous_evidence = destination / "motion_process_evidence.json"
            if previous_evidence.is_file():
                process_evidence = _read_record(previous_evidence)
        meta = {
            "engine": "CYCLES",
            "renderer": latest_record["runtime_version"],
            "rendered": complete,
            "dimensions": output["size"],
            "fps": timing["fps"],
            "frames": timing["frames"],
            "external_image_sources": process_evidence.get(
                "external_image_sources", []
            ),
            "effects": sorted(effects),
            "animated_targets": process_evidence.get(
                "animated_targets", {"wind_clusters": 0}
            ),
            "source_frames": len(all_valid),
            "geometry_builder_invocations": 0,
        }
        _atomic_json(destination / "source_evidence.json", meta)
        run_evidence = {
            "status": "COMPLETE" if complete else "PARTIAL",
            "scene_id": latest_record["scene_id"],
            "scene_revision": latest_record["scene_revision"],
            "motion_identity_sha256": identity_digest,
            "requested_frame_range": [start, end],
            "requested_frames": len(requested),
            "cache_hits": len(cache_hits),
            "cache_hit_frames": cache_hits,
            "rendered_frames": len(to_render) if process_result else 0,
            "rendered_frame_indices": to_render,
            "rejected_frames": rejected,
            "valid_frames_total": len(all_valid),
            "required_frames": timing["frames"],
            "processes": {
                "blender_version_probe_count": runtime_probe["process_count"],
                "blender_render_process_count": 1 if process_result else 0,
                "blender_process_count": runtime_probe["process_count"] + (
                    1 if process_result else 0
                ),
                "ffmpeg_encode_process_count": 0,
                "version_probe_wall_seconds": runtime_probe["wall_seconds"],
                "blender_render_wall_seconds": process_wall_seconds,
                "frame_render_seconds": process_evidence.get("render_seconds", 0.0),
                "scene_open_seconds": process_evidence.get("scene_open_seconds", 0.0),
                "geometry_builder_invocations": 0,
                "peak_memory": "NOT_MEASURED",
            },
            "runtime_version": latest_record["runtime_version"],
            "render_settings": identity["render_settings"],
        }
        _atomic_json(destination / "motion_run.json", run_evidence)
        return {
            "status": "RENDERED_VIDEO" if complete else "PARTIAL",
            "state": "RENDERED_VIDEO" if complete else "PARTIAL",
            "scene_action": "REUSE",
            "source_evidence": meta,
            "metrics": run_evidence,
            "compatibility": source_check,
            "artifacts": {
                "source_artifact": "native.blend",
                "frames_artifact": "frames",
                "evidence_artifact": "source_evidence.json",
                "identity_artifact": "scene_identity.json",
                "receipt_artifact": "receipts",
                "log_artifact": "render.log",
                "run_evidence_artifact": "motion_run.json",
            },
        }
    finally:
        lock_path.unlink(missing_ok=True)


def execute(
    job,
    destination,
    executable,
    *,
    scene_record=None,
    frame_start=1,
    frame_end=None,
    resume=False,
):
    if scene_record is None:
        return _legacy_execute(job, destination, executable)
    return execute_incremental(
        job,
        destination,
        executable,
        scene_record=scene_record,
        frame_start=frame_start,
        frame_end=frame_end,
        resume=resume,
    )
