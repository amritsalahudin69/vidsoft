import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import importlib.util

from core.scene_identity import (
    DEPENDENCIES,
    check_compatibility,
    digest_json,
    environment_recipe,
    make_record,
    render_identity,
)
SKILL_ROOT = Path(__file__).resolve().parents[1]
PROVIDER_PATH = SKILL_ROOT / "subskills/vidsoft-blender/provider.py"
PROVIDER_SPEC = importlib.util.spec_from_file_location("peo02_provider", PROVIDER_PATH)
provider = importlib.util.module_from_spec(PROVIDER_SPEC)
PROVIDER_SPEC.loader.exec_module(provider)
RUNTIME = "5.2.0 LTS"
OUTPUT = {
    "artifact": "still",
    "size": [640, 360],
    "optical_mode": "trademark",
    "pitch": 4,
}


def sample_recipe():
    return json.loads((SKILL_ROOT / "examples/ve34_coastal_job.json").read_text(
        encoding="utf-8"
    ))["recipe"]


class SceneIdentityTests(unittest.TestCase):
    def make_record(self, folder, skill_root=SKILL_ROOT, recipe=None):
        folder.mkdir(parents=True, exist_ok=True)
        blend = folder / "native.blend"
        blend.write_bytes(b"test native blend payload")
        record_path = folder / "scene_identity.json"
        record = make_record(
            skill_root=skill_root,
            record_path=record_path,
            blend_path=blend,
            scene_id="scene-test-id",
            scene_revision=1,
            recipe=recipe or sample_recipe(),
            output=OUTPUT,
            runtime_version=RUNTIME,
            signatures={
                "geometry_sha256": "geometry",
                "material_sha256": "materials",
                "collection_sha256": "collections",
            },
            resources={},
        )
        record_path.write_text(json.dumps(record), encoding="utf-8")
        return record

    def test_environment_identity_excludes_camera_and_resolution(self):
        recipe = sample_recipe()
        changed = json.loads(json.dumps(recipe))
        changed["camera"]["position"][0] += 3
        changed["size"] = [128, 128]
        self.assertEqual(
            digest_json(environment_recipe(recipe)),
            digest_json(environment_recipe(changed)),
        )
        self.assertNotEqual(
            digest_json(render_identity(recipe, OUTPUT)),
            digest_json(render_identity(changed, OUTPUT)),
        )

    def test_open_compatibility_matches_current_sources_and_blend(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            result = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=folder / "scene_identity.json",
                recipe=sample_recipe(),
                output=OUTPUT,
                action="OPEN",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(result["status"], "COMPATIBLE")
            self.assertTrue(result["process_launch_permitted"])

    def test_reuse_allows_only_changed_camera(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            changed = sample_recipe()
            changed["camera"]["position"][0] += 2
            valid = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=folder / "scene_identity.json",
                recipe=changed,
                output=OUTPUT,
                action="REUSE",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(valid["status"], "COMPATIBLE")

            changed["size"] = [320, 180]
            invalid = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=folder / "scene_identity.json",
                recipe=changed,
                output=OUTPUT,
                action="REUSE",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(invalid["status"], "BLOCKED")
            self.assertIn("NON_CAMERA_CHANGE", {item["code"] for item in invalid["blockers"]})

    def test_stale_blend_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            with (folder / "native.blend").open("ab") as stream:
                stream.write(b"changed")
            result = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=folder / "scene_identity.json",
                recipe=sample_recipe(),
                output=OUTPUT,
                action="OPEN",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("STALE_BLEND", {item["code"] for item in result["blockers"]})

    def test_tampered_identity_digest_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            path = folder / "scene_identity.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["environment"]["recipe"]["seed"] += 1
            path.write_text(json.dumps(record), encoding="utf-8")
            result = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=path,
                action="INSPECT",
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("INVALID_IDENTITY", {item["code"] for item in result["blockers"]})

    def test_changed_dependency_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "skill"
            root.mkdir()
            for relative in DEPENDENCIES:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(SKILL_ROOT / relative, target)
            folder = Path(temp) / "output"
            self.make_record(folder, skill_root=root)
            changed_dependency = root / "subskills/vidsoft-blender/native/geometry.py"
            changed_dependency.write_bytes(changed_dependency.read_bytes() + b"\n# stale\n")
            result = check_compatibility(
                skill_root=root,
                record_path=folder / "scene_identity.json",
                recipe=sample_recipe(),
                output=OUTPUT,
                action="OPEN",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("STALE_SOURCE", {item["code"] for item in result["blockers"]})

    def test_runtime_mismatch_is_blocked_before_provider_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            with patch.object(provider.subprocess, "Popen", side_effect=AssertionError("Blender launched")):
                result = provider.open_scene(
                    folder / "scene_identity.json",
                    sample_recipe(),
                    OUTPUT,
                    Path(temp) / "open-output",
                    "not-a-real-blender",
                    "5.2.2 LTS",
                )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertFalse(result["process_launch_permitted"])
            self.assertFalse((Path(temp) / "open-output").exists())

    def test_environment_change_requires_rebuild_not_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "scene"
            self.make_record(folder)
            changed = sample_recipe()
            changed["components"][0]["height"] += 1
            result = check_compatibility(
                skill_root=SKILL_ROOT,
                record_path=folder / "scene_identity.json",
                recipe=changed,
                output=OUTPUT,
                action="REUSE",
                expected_runtime_version=RUNTIME,
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("ENVIRONMENT_MISMATCH", {item["code"] for item in result["blockers"]})


if __name__ == "__main__":
    unittest.main()
