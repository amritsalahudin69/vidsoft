"""Blender child for motion-only scene updates and receipt-backed frame rendering."""
import json
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from core.dynamics import frame_time, wind_offset
from core.incremental_motion import file_sha256, write_frame_receipt
from native.lighting import set_camera
from scene_signature import assert_scene_signature, snapshot_scene


def _atomic_json(path, value):
    target = Path(path)
    temporary = target.with_name("." + target.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
    temporary.replace(target)


def _version_tuple(value):
    import re

    match = re.search(r"(\d+)\.(\d+)\.(\d+)", value)
    return tuple(int(part) for part in match.groups()) if match else None


def _validate_embedded(scene, record, expected_runtime):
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
        payload = json.loads(text.as_string())
    except (ValueError, TypeError) as exc:
        raise RuntimeError("embedded VIDSOFT scene identity is invalid") from exc
    expected = {
        "scene_id": record["scene_id"],
        "scene_revision": record["scene_revision"],
        "environment_recipe_sha256": record["environment"]["recipe_sha256"],
        "runtime_version": record["runtime_version"],
    }
    if embedded != expected or payload.get("identity") != embedded:
        raise RuntimeError("embedded scene identity does not match the scene record")
    if payload.get("signatures") != record["signatures"]:
        raise RuntimeError("embedded scene signatures do not match the scene record")
    actual_version = _version_tuple(bpy.app.version_string)
    expected_version = _version_tuple(expected_runtime)
    if actual_version is None or actual_version != expected_version:
        raise RuntimeError(
            f"runtime mismatch: expected {expected_runtime}, actual {bpy.app.version_string}"
        )
    return text


def _assert_static_signature(actual, expected):
    keys = (
        "object_count",
        "mesh_object_count",
        "material_count",
        "collection_count",
        "object_sha256",
        "material_sha256",
        "collection_sha256",
    )
    mismatches = []
    for key in keys:
        if actual.get(key) != expected.get(key):
            mismatches.append(key)
    if mismatches:
        raise RuntimeError(
            "static scene identity signature mismatch: " + ", ".join(mismatches)
        )


def _prepare_animation(scene, request):
    recipe = request["recipe"]
    timing = request["timing"]
    effects = request["effects"]
    previous_names = json.loads(scene.get("vidsoft_motion_targets", "[]"))
    for name in previous_names:
        target = bpy.data.objects.get(name)
        if target is None:
            raise RuntimeError(f"prior motion target missing: {name}")
        target.animation_data_clear()

    set_camera(recipe["camera"])
    scene.render.resolution_x, scene.render.resolution_y = request["output"]["size"]
    scene.render.resolution_percentage = 100
    scene.render.fps = timing["fps"]
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = timing["frames"]
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 123
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.use_file_extension = True
    scene.frame_set(1)

    wind = effects["vegetation_wind"]
    targets = [
        obj for obj in scene.objects
        if obj.name.startswith("irregular foliage cluster") and obj.location.y < 24
    ]
    if not targets:
        raise RuntimeError("verified vegetation wind targets are missing")
    for obj in targets:
        origin = obj.location.copy()
        phase = origin.x * 0.17 + origin.y * 0.11
        for frame in range(1, timing["frames"] + 1):
            seconds = frame_time(frame - 1, timing["fps"])
            x, y = wind_offset(
                seconds, phase, wind["amplitude"], wind["frequency_hz"]
            )
            obj.location = origin.copy()
            obj.location.x += x
            obj.location.y += y
            obj.keyframe_insert(data_path="location", frame=frame)
        animation = obj.animation_data
        if animation and animation.action:
            action = animation.action
            if hasattr(action, "fcurves"):
                curves = action.fcurves
            else:
                curves = (
                    curve
                    for layer in action.layers
                    for strip in layer.strips
                    for bag in strip.channelbags
                    for curve in bag.fcurves
                )
            for curve in curves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"
    scene["vidsoft_motion_targets"] = json.dumps(sorted(obj.name for obj in targets))
    scene.frame_set(1)
    return {"wind_clusters": len(targets)}


def execute(request):
    destination = Path(request["destination"]).resolve()
    scene_path = Path(request["scene_path"]).resolve()
    action = request["action"]
    source_record = request["source_record"]
    motion_record = request["motion_record"]
    motion_identity = request["motion_identity"]
    expected_runtime = request["expected_runtime_version"]
    frame_indices = request["frame_indices"]
    frame_keys = request["frame_cache_keys"]
    source_open_started = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    scene_open_seconds = time.perf_counter() - source_open_started
    scene = bpy.context.scene
    embedded_text = _validate_embedded(scene, source_record, expected_runtime)
    scene.frame_set(1)
    source_signature = snapshot_scene(scene, bpy.data)
    _assert_static_signature(source_signature, source_record["signatures"])
    animated_targets = {}

    if action == "PREPARE":
        animated_targets = _prepare_animation(scene, request)
        scene.frame_set(1)
        _assert_static_signature(
            snapshot_scene(scene, bpy.data), source_record["signatures"]
        )
        identity = {
            "scene_id": motion_record["scene_id"],
            "scene_revision": motion_record["scene_revision"],
            "environment_recipe_sha256": motion_record["environment"]["recipe_sha256"],
            "runtime_version": motion_record["runtime_version"],
        }
        scene["vidsoft_scene_revision"] = motion_record["scene_revision"]
        embedded_text.clear()
        embedded_text.write(json.dumps(
            {"identity": identity, "signatures": motion_record["signatures"]},
            sort_keys=True,
        ))
        bpy.ops.wm.save_as_mainfile(filepath=str(destination / "native.blend"))
        motion_record["native_blend"]["path"] = "native.blend"
        motion_record["native_blend"]["sha256"] = file_sha256(
            destination / "native.blend"
        )
        _atomic_json(destination / "scene_identity.json", motion_record)
    elif action == "RESUME":
        if motion_record["motion_identity"] != motion_identity:
            raise RuntimeError("resume motion identity mismatch")
        if source_record["scene_revision"] != motion_record["scene_revision"]:
            raise RuntimeError("resume scene revision mismatch")
        animated_targets = {
            "wind_clusters": len(
                json.loads(scene.get("vidsoft_motion_targets", "[]"))
            )
        }
    else:
        raise ValueError(f"unsupported motion action: {action}")

    scene.frame_set(1)
    _assert_static_signature(
        snapshot_scene(scene, bpy.data), motion_record["signatures"]
    )
    frames_dir = destination / "frames"
    receipts_dir = destination / "receipts"
    frames_dir.mkdir(parents=True, exist_ok=True)
    receipts_dir.mkdir(parents=True, exist_ok=True)
    render_seconds = 0.0
    rendered = []
    for frame_index in frame_indices:
        scene.frame_set(frame_index)
        frame_path = frames_dir / f"{frame_index - 1:06d}.png"
        scene.render.filepath = str(frame_path)
        started = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_seconds += time.perf_counter() - started
        receipt_path = receipts_dir / f"{frame_index:06d}.json"
        receipt = write_frame_receipt(
            receipt_path, frame_path, motion_identity, frame_index
        )
        rendered.append({
            "frame_index": frame_index,
            "frame_time_seconds": (frame_index - 1) / request["timing"]["fps"],
            "raw_sha256": receipt["raw_sha256"],
        })

    final_signature = snapshot_scene(scene, bpy.data)
    result = {
        "action": action,
        "scene_id": motion_record["scene_id"],
        "scene_revision": motion_record["scene_revision"],
        "runtime_version": bpy.app.version_string,
        "scene_open_seconds": scene_open_seconds,
        "geometry_builder_invocations": 0,
        "geometry_signature_before": source_signature["geometry_sha256"],
        "geometry_signature_after": final_signature["geometry_sha256"],
        "object_signature_before": source_signature["object_sha256"],
        "object_signature_after": final_signature["object_sha256"],
        "render_seconds": render_seconds,
        "rendered_frames": rendered,
        "animated_targets": animated_targets or motion_identity["effects"],
        "renderer_process_count": 1,
        "external_image_sources": [
            image.filepath for image in bpy.data.images
            if image.source in ("FILE", "MOVIE", "SEQUENCE") and image.filepath
        ],
    }
    _atomic_json(destination / "motion_process_evidence.json", result)
    print("PEO03_MOTION_RESULT=" + json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    request_path = Path(sys.argv[sys.argv.index("--") + 1])
    execute(json.loads(request_path.read_text(encoding="utf-8")))
