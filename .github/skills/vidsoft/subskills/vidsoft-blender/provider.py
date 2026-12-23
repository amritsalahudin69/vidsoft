"""Provider-owned Blender creation and compatible native scene reuse."""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from core.scene_identity import (
    check_compatibility,
    digest_json,
    environment_recipe,
    make_record,
    render_identity,
    source_hashes,
)


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
READY_MARKER = "VIDSOFT_SCENE_SCRIPT_READY"


def _launch(command):
    started = time.perf_counter()
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = []
    ready_seconds = None
    for line in process.stdout:
        output.append(line)
        if ready_seconds is None and READY_MARKER in line:
            ready_seconds = time.perf_counter() - started
    return_code = process.wait()
    wall_seconds = time.perf_counter() - started
    return return_code, "".join(output), ready_seconds, wall_seconds


def _write_record(path, record):
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def execute(recipe, destination, executable, output=None):
    """CREATE a new scene and render one still, preserving the legacy call shape."""
    destination = Path(destination).resolve()
    output = output or {
        "artifact": "still",
        "size": recipe["size"],
        "optical_mode": "trademark",
        "pitch": 6,
    }
    scene_id = str(uuid.uuid4())
    scene_revision = 1
    environment_digest = digest_json(environment_recipe(recipe))
    dependencies = source_hashes(ROOT)
    identity_request = {
        "scene_id": scene_id,
        "scene_revision": scene_revision,
        "environment_recipe_sha256": environment_digest,
        "source_hashes": dependencies,
    }
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        recipe_path = temp / "recipe.json"
        identity_path = temp / "identity-request.json"
        recipe_path.write_text(json.dumps(recipe), encoding="utf-8")
        identity_path.write_text(json.dumps(identity_request), encoding="utf-8")
        command = [
            executable,
            "-b",
            "--factory-startup",
            "-t",
            "8",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "render_scene.py"),
            "--",
            str(recipe_path),
            str(destination),
            str(identity_path),
        ]
        return_code, log, startup_seconds, wall_seconds = _launch(command)
    if destination.is_dir():
        (destination / "render.log").write_text(log, encoding="utf-8")
    if return_code:
        raise RuntimeError(f"provider exited {return_code}: {log[-1500:]}")
    evidence_path = destination / "source_evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    if evidence.get("renderer") is None:
        raise RuntimeError("Blender runtime version missing from scene evidence")
    resources = {
        "blender_process_count": 1,
        "startup_to_script_ready_seconds": startup_seconds,
        "blender_process_wall_seconds": wall_seconds,
        "geometry_build_seconds": evidence["geometry_build_seconds"],
        "scene_signature_seconds": evidence["scene_signature_seconds"],
        "blend_save_seconds": evidence["blend_save_seconds"],
        "render_seconds": evidence["render_seconds"],
        "peak_memory": "NOT_MEASURED",
    }
    record = make_record(
        skill_root=ROOT,
        record_path=destination / "scene_identity.json",
        blend_path=destination / "native.blend",
        scene_id=scene_id,
        scene_revision=scene_revision,
        recipe=recipe,
        output=output,
        runtime_version=evidence["renderer"],
        signatures=evidence["signatures"],
        resources=resources,
    )
    _write_record(destination / "scene_identity.json", record)
    return {
        "source_artifact": "native.blend",
        "smooth_artifact": "smooth.png",
        "evidence_artifact": "source_evidence.json",
        "identity_artifact": "scene_identity.json",
        "log_artifact": "render.log",
    }


def inspect(identity_path, recipe=None, output=None, expected_runtime_version=None):
    return check_compatibility(
        skill_root=ROOT,
        record_path=Path(identity_path),
        recipe=recipe,
        output=output,
        action="INSPECT",
        expected_runtime_version=expected_runtime_version,
    )


def _open_or_reuse(action, identity_path, recipe, output, destination, executable, expected_runtime_version):
    identity_path = Path(identity_path).resolve()
    destination = Path(destination).resolve()
    compatibility = check_compatibility(
        skill_root=ROOT,
        record_path=identity_path,
        recipe=recipe,
        output=output,
        action=action,
        expected_runtime_version=expected_runtime_version,
    )
    if compatibility["status"] != "COMPATIBLE":
        return compatibility
    if destination.exists():
        raise FileExistsError(destination)
    destination.mkdir(parents=True)
    record = compatibility["record"]
    blend_path = identity_path.parent / Path(*record["native_blend"]["path"].split("/"))
    request = {
        "action": action,
        "record": record,
        "record_path": str(identity_path),
        "blend_path": str(blend_path),
        "destination": str(destination),
        "recipe": recipe,
        "output": output,
        "expected_runtime_version": expected_runtime_version,
    }
    with tempfile.TemporaryDirectory() as temp_dir:
        request_path = Path(temp_dir) / "scene-request.json"
        request_path.write_text(json.dumps(request), encoding="utf-8")
        command = [
            executable,
            "-b",
            "-t",
            "8",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "scene_lifecycle.py"),
            "--",
            str(request_path),
        ]
        return_code, log, startup_seconds, wall_seconds = _launch(command)
    (destination / "render.log").write_text(log, encoding="utf-8")
    if return_code:
        raise RuntimeError(f"scene {action.lower()} exited {return_code}: {log[-1500:]}")
    evidence_path = destination / "reuse_evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    evidence["resources"] = {
        "blender_process_count": 1,
        "startup_to_script_ready_seconds": startup_seconds,
        "blender_process_wall_seconds": wall_seconds,
        "scene_open_seconds": evidence["scene_open_seconds"],
        "scene_reuse_validation_seconds": evidence["scene_reuse_validation_seconds"],
        "geometry_build_seconds": 0.0,
        "geometry_builder_invocations": evidence["geometry_builder_invocations"],
        "blend_save_seconds": evidence["blend_save_seconds"],
        "render_seconds": evidence["render_seconds"],
        "peak_memory": "NOT_MEASURED",
    }
    evidence_path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    artifacts = {
        "smooth_artifact": "smooth.png",
        "evidence_artifact": "reuse_evidence.json",
        "log_artifact": "render.log",
    }
    if action == "REUSE":
        new_record = make_record(
            skill_root=ROOT,
            record_path=destination / "scene_identity.json",
            blend_path=destination / "native.blend",
            scene_id=record["scene_id"],
            scene_revision=record["scene_revision"] + 1,
            recipe=recipe,
            output=output,
            runtime_version=evidence["runtime_version"],
            signatures=evidence["signatures"],
            resources=evidence["resources"],
        )
        _write_record(destination / "scene_identity.json", new_record)
        artifacts["source_artifact"] = "native.blend"
        artifacts["identity_artifact"] = "scene_identity.json"
    return {
        "status": "OPENED" if action == "OPEN" else "REUSED",
        "scene_id": record["scene_id"],
        "scene_revision": evidence["scene_revision"],
        "compatibility": compatibility,
        "evidence": evidence,
        "artifacts": artifacts,
    }


def open_scene(identity_path, recipe, output, destination, executable, expected_runtime_version):
    return _open_or_reuse(
        "OPEN", identity_path, recipe, output, destination, executable, expected_runtime_version
    )


def reuse_scene(identity_path, recipe, output, destination, executable, expected_runtime_version):
    return _open_or_reuse(
        "REUSE", identity_path, recipe, output, destination, executable, expected_runtime_version
    )
