import copy
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from core.incremental_motion import (
    canonical_digest,
    frame_cache_key,
    make_motion_identity,
    validate_frame_range,
    verify_frame_receipt,
    write_frame_receipt,
)


ROOT = Path(__file__).resolve().parents[1]


class IncrementalMotionTests(unittest.TestCase):
    def setUp(self):
        self.source_record = {
            "scene_id": "test-scene",
            "scene_revision": 4,
            "environment": {"recipe_sha256": "environment-digest"},
            "native_blend": {"sha256": "source-blend-digest"},
        }
        self.recipe = {
            "camera": {
                "position": [1.0, -2.0, 3.0],
                "target": [0.0, 1.0, 2.0],
                "lens": 32,
            },
            "size": [64, 64],
        }
        self.timing = {"fps": 12, "frames": 6}
        self.effects = {
            "vegetation_wind": {"amplitude": 0.2, "frequency_hz": 1.5}
        }
        self.output = {
            "artifact": "video",
            "size": [64, 64],
            "optical_mode": "trademark",
            "pitch": 4,
        }
        self.identity = self.make_identity()

    def make_identity(self, **overrides):
        values = {
            "skill_root": ROOT,
            "source_record": self.source_record,
            "recipe": self.recipe,
            "timing": self.timing,
            "effects": self.effects,
            "output": self.output,
            "runtime_version": "5.2.0 LTS",
        }
        values.update(overrides)
        return make_motion_identity(**values)

    def test_explicit_frame_range_is_inclusive_and_bounded(self):
        self.assertEqual(validate_frame_range(2, 4, 6), (2, 4))
        self.assertEqual(validate_frame_range(1, None, 6), (1, 6))
        for bounds in ((0, 2, 6), (4, 3, 6), (1, 7, 6)):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                validate_frame_range(*bounds)

    def test_frame_time_and_cache_key_are_deterministic(self):
        first = frame_cache_key(self.identity, 3)
        self.assertEqual(first, frame_cache_key(self.identity, 3))
        self.assertEqual(first[1], 2 / 12)
        self.assertNotEqual(first[0], frame_cache_key(self.identity, 4)[0])

    def test_camera_effect_timeline_and_runtime_changes_invalidate_cache(self):
        variants = []
        camera = copy.deepcopy(self.recipe)
        camera["camera"]["position"][0] += 1
        variants.append(self.make_identity(recipe=camera))
        effects = copy.deepcopy(self.effects)
        effects["vegetation_wind"]["amplitude"] = 0.19
        variants.append(self.make_identity(effects=effects))
        timing = {"fps": 12, "frames": 5}
        variants.append(self.make_identity(timing=timing))
        variants.append(self.make_identity(runtime_version="5.2.2 LTS"))
        original_key = frame_cache_key(self.identity, 1)[0]
        for identity in variants:
            with self.subTest(identity=identity):
                self.assertNotEqual(original_key, frame_cache_key(identity, 1)[0])

    def test_scene_revision_and_render_settings_are_in_identity(self):
        changed_source = copy.deepcopy(self.source_record)
        changed_source["scene_revision"] += 1
        changed = self.make_identity(source_record=changed_source)
        self.assertNotEqual(canonical_digest(self.identity), canonical_digest(changed))
        self.assertEqual(self.identity["render_settings"]["samples"], 8)

    def test_valid_receipt_is_reused_and_raw_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frame = root / "000000.png"
            receipt = root / "000001.json"
            Image.new("RGB", (64, 64), (20, 40, 60)).save(frame)
            write_frame_receipt(receipt, frame, self.identity, 1)
            self.assertEqual(
                verify_frame_receipt(receipt, frame, self.identity, 1),
                (True, "valid"),
            )
            frame.write_bytes(frame.read_bytes() + b"corrupt")
            valid, reason = verify_frame_receipt(
                receipt, frame, self.identity, 1
            )
            self.assertFalse(valid)
            self.assertIn("mismatch", reason)

    def test_stale_identity_receipt_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            frame = root / "000000.png"
            receipt = root / "000001.json"
            Image.new("RGB", (64, 64), (20, 40, 60)).save(frame)
            write_frame_receipt(receipt, frame, self.identity, 1)
            changed_effects = copy.deepcopy(self.effects)
            changed_effects["vegetation_wind"]["frequency_hz"] = 1.4
            changed = self.make_identity(effects=changed_effects)
            valid, reason = verify_frame_receipt(receipt, frame, changed, 1)
            self.assertFalse(valid)
            self.assertEqual(reason, "receipt identity stale or mismatched")

    def test_missing_receipt_and_missing_frame_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            valid, reason = verify_frame_receipt(
                root / "000001.json", root / "000000.png", self.identity, 1
            )
            self.assertFalse(valid)
            self.assertEqual(reason, "receipt missing")

    def test_motion_dependency_hashes_are_present_and_deterministic(self):
        first = self.make_identity()["dependencies"]
        second = self.make_identity()["dependencies"]
        self.assertEqual(first, second)
        self.assertIn("subskills/vidsoft-blender/render_motion_reuse.py", first)
        self.assertIn("core/execute_motion.py", first)


if __name__ == "__main__":
    unittest.main()
