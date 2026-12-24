from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vidsoftnative.contracts import plan_job
from vidsoftnative.lifecycle import render_scene, update_scene
from vidsoftrouting.__main__ import execute, plan


JOB_PATH = ROOT / "examples" / "lake-village" / "scene.json"


class NormalDynamicsIntegrationTests(unittest.TestCase):
    def test_normal_route_attaches_dynamics_and_motion_update_invalidates_cache(self) -> None:
        job = json.loads(JOB_PATH.read_text(encoding="utf-8"))
        route = plan(JOB_PATH)
        self.assertEqual(route["status"], "PLANNED")
        self.assertEqual(route["selected_provider"], "vidsoft-native")
        self.assertEqual(route["fallback"], "none")
        self.assertEqual(plan_job(job)["status"], "PLANNED")

        with tempfile.TemporaryDirectory() as temporary:
            scene_path = Path(temporary) / "scene"
            execution = execute(JOB_PATH, scene_path)
            self.assertEqual(execution["status"], "ROUTED")

            from vidsoftnative.lifecycle import open_scene
            from vidsoftnative.scene_adapter import EnvironmentalScene

            scene, opened = open_scene(scene_path)
            self.assertIsInstance(scene, EnvironmentalScene)
            self.assertEqual(opened["compiled_scene_rebuilds"], 0)
            first = scene.evaluate(1.5)
            scene.evaluate(0.2)
            self.assertEqual(first, scene.evaluate(1.5))
            self.assertEqual(scene.evaluation_count, 3)
            self.assertEqual(first["environmental_dynamics"]["wind_speed_px_s"], 18.0)

            cold = render_scene(scene_path, frame_start=0, frame_end=1)
            self.assertEqual((cold["cache_hits"], cold["cache_misses"]), (0, 1))
            old_identity = cold["motion_identity_sha256"]

            patch = {
                "motion": {
                    "environmental_dynamics": {
                        "water": {
                            "wave": {
                                "phase_rad": 0.7,
                            }
                        }
                    }
                }
            }
            updated = update_scene(scene_path, patch)
            self.assertEqual(updated["status"], "UPDATED")
            self.assertTrue(updated["previous_record_preserved"])
            changed = render_scene(scene_path, frame_start=0, frame_end=1)
            self.assertNotEqual(changed["motion_identity_sha256"], old_identity)
            self.assertEqual((changed["cache_hits"], changed["cache_misses"]), (0, 1))
            exact = render_scene(scene_path, frame_start=0, frame_end=1)
            self.assertEqual((exact["cache_hits"], exact["cache_misses"]), (1, 0))

    def test_candidate_only_weather_and_organic_deformation_are_not_routed(self) -> None:
        job = json.loads(JOB_PATH.read_text(encoding="utf-8"))
        snowfall = copy.deepcopy(job)
        snowfall["motion"]["environmental_dynamics"]["particle_kind"] = "snowfall"
        self.assertEqual(plan_job(snowfall)["status"], "BLOCKED")

        organic = copy.deepcopy(job)
        organic["requires"].append("organic_deformation")
        self.assertEqual(plan_job(organic)["status"], "BLOCKED")

    def test_shared_core_has_one_optical_source_and_one_capability_registry(self) -> None:
        registry = json.loads((ROOT / "providers.json").read_text(encoding="utf-8"))
        self.assertEqual(len(registry["providers"]), 1)
        provider = registry["providers"][0]
        self.assertEqual(provider["status"], "stable")
        self.assertNotIn("organic_deformation", provider["capabilities"])

        metadata = json.loads(
            (ROOT / "vidsoftnative" / "provider.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("capabilities", metadata)
        self.assertEqual(metadata["registry"], "../providers.json")
        optics = list(ROOT.rglob("optics_reference.py"))
        self.assertEqual(optics, [ROOT / "vidsoft" / "runtime" / "optics_reference.py"])


if __name__ == "__main__":
    unittest.main()
