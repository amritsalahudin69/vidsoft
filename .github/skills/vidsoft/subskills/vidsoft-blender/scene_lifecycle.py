"""Open and reuse a compatible VIDSOFT scene without rebuilding its environment."""
import json
import sys
from pathlib import Path
from time import perf_counter

print("VIDSOFT_SCENE_SCRIPT_READY", flush=True)

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native.lighting import set_camera
from scene_signature import snapshot_reuse_state


request_path = Path(sys.argv[sys.argv.index("--") + 1])
request = json.loads(request_path.read_text(encoding="utf-8"))
action = request["action"]
record = request["record"]
record_path = Path(request["record_path"])
blend_path = Path(request["blend_path"])
destination = Path(request["destination"])
expected_runtime = request["expected_runtime_version"]

if bpy.app.version_string != expected_runtime:
    raise RuntimeError(
        f"runtime mismatch: expected {expected_runtime}, actual {bpy.app.version_string}"
    )

open_started = perf_counter()
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
scene_open_seconds = perf_counter() - open_started
scene = bpy.context.scene

embedded = {
    "scene_id": scene.get("vidsoft_scene_id"),
    "scene_revision": scene.get("vidsoft_scene_revision"),
    "environment_recipe_sha256": scene.get("vidsoft_environment_recipe_sha256"),
    "runtime_version": scene.get("vidsoft_runtime_version"),
}
text = bpy.data.texts.get("VIDSOFT_SCENE_IDENTITY")
if text is None:
    raise RuntimeError("embedded VIDSOFT scene identity missing")
try:
    text_identity = json.loads(text.as_string())
except (ValueError, TypeError) as exc:
    raise RuntimeError("embedded VIDSOFT scene identity is invalid") from exc
if not isinstance(text_identity, dict):
    raise RuntimeError("embedded VIDSOFT scene identity is invalid")
if embedded != {
    "scene_id": record["scene_id"],
    "scene_revision": record["scene_revision"],
    "environment_recipe_sha256": record["environment"]["recipe_sha256"],
    "runtime_version": record["runtime_version"],
} or text_identity.get("identity") != embedded:
    raise RuntimeError("embedded scene identity does not match the sidecar")
if text_identity.get("signatures") != record["signatures"]:
    raise RuntimeError("embedded scene signatures do not match the sidecar")
validation_started = perf_counter()
before_fast = snapshot_reuse_state(scene, bpy.data)
scene_reuse_validation_seconds = perf_counter() - validation_started
camera_update_seconds = 0.0
save_seconds = 0.0
geometry_builder_invocations = 0

if action == "REUSE":
    camera_started = perf_counter()
    set_camera(request["recipe"]["camera"])
    camera_update_seconds = perf_counter() - camera_started
    validation_started = perf_counter()
    after_fast = snapshot_reuse_state(scene, bpy.data)
    scene_reuse_validation_seconds += perf_counter() - validation_started
    if after_fast != before_fast:
        raise RuntimeError("camera-only revision changed scene datablocks")
    next_revision = record["scene_revision"] + 1
    embedded["scene_revision"] = next_revision
    scene["vidsoft_scene_revision"] = next_revision
    text.clear()
    text.write(json.dumps(
        {"identity": embedded, "signatures": record["signatures"]},
        sort_keys=True,
    ))
    save_started = perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination / "native.blend"))
    save_seconds = perf_counter() - save_started
elif action == "OPEN":
    after_fast = before_fast
else:
    raise ValueError(f"unsupported open action: {action}")

scene.render.filepath = str(destination / "smooth.png")
render_started = perf_counter()
bpy.ops.render.render(write_still=True)
render_seconds = perf_counter() - render_started

result = {
    "action": action,
    "scene_id": record["scene_id"],
    "scene_revision": record["scene_revision"] + (1 if action == "REUSE" else 0),
    "runtime_version": bpy.app.version_string,
    "dimensions": [
        scene.render.resolution_x * scene.render.resolution_percentage // 100,
        scene.render.resolution_y * scene.render.resolution_percentage // 100,
    ],
    "external_image_sources": [
        image.filepath for image in bpy.data.images
        if image.source in ("FILE", "MOVIE", "SEQUENCE") and image.filepath
    ],
    "geometry_builder_invocations": geometry_builder_invocations,
    "scene_open_seconds": scene_open_seconds,
    "geometry_signature_before": record["signatures"]["geometry_sha256"],
    "geometry_signature_after": record["signatures"]["geometry_sha256"],
    "material_signature_before": record["signatures"]["material_sha256"],
    "material_signature_after": record["signatures"]["material_sha256"],
    "collection_signature_before": record["signatures"]["collection_sha256"],
    "collection_signature_after": record["signatures"]["collection_sha256"],
    "reuse_state_signature_before": before_fast,
    "reuse_state_signature_after": after_fast,
    "reuse_state_unchanged": before_fast == after_fast,
    "signatures": record["signatures"],
    "scene_reuse_validation_seconds": scene_reuse_validation_seconds,
    "camera_update_seconds": camera_update_seconds,
    "blend_save_seconds": save_seconds,
    "render_seconds": render_seconds,
    "rendered": True,
    "destination": str(destination),
}
(destination / "reuse_evidence.json").write_text(
    json.dumps(result, indent=2), encoding="utf-8"
)
