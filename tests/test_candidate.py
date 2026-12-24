from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vidsoftnative.contracts import plan_job


CANONICAL_SHA256 = "78278d01bfe229be7ba3c3452dc47b32f1a52d01247ce3349a668cd93e4f14de"
JOB = ROOT / "examples" / "lake-village" / "scene.json"


class IndependentCandidateTests(unittest.TestCase):
    def test_job_routes_to_native_provider(self) -> None:
        result = plan_job(json.loads(JOB.read_text(encoding="utf-8")))
        self.assertEqual(result["status"], "PLANNED")
        self.assertEqual(result["provider"], "vidsoft-native")

    def test_unsupported_capability_is_blocked_without_fallback(self) -> None:
        from vidsoftrouting.__main__ import plan

        payload = json.loads(JOB.read_text(encoding="utf-8"))
        payload["requires"].append("unsupported_visual_capability")
        blocker_job = ROOT / "examples" / "lake-village" / "unsupported.json"
        blocker_job.write_text(json.dumps(payload), encoding="utf-8")
        try:
            result = plan(blocker_job)
        finally:
            blocker_job.unlink(missing_ok=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["fallback"], "none")
        self.assertEqual(result["blender_probe_count"], 0)
        self.assertEqual(result["blender_invocations"], 0)

    def test_optical_source_hash_is_canonical(self) -> None:
        source = ROOT / "vidsoft" / "runtime" / "optics_reference.py"
        self.assertEqual(
            hashlib.sha256(source.read_bytes()).hexdigest(),
            CANONICAL_SHA256,
        )

    def test_native_import_does_not_load_blender_or_browser(self) -> None:
        import vidsoftnative.lifecycle  # noqa: F401

        self.assertNotIn("bpy", sys.modules)
        self.assertNotIn("selenium", sys.modules)
        self.assertNotIn("playwright", sys.modules)

    def test_runtime_and_skills_are_package_local(self) -> None:
        for path in (
            ROOT / ".github" / "skills" / "vidsoft" / "SKILL.md",
            ROOT / ".github" / "skills" / "vidsoftnative" / "SKILL.md",
            ROOT / "vidsoft" / "core" / "incremental_motion.py",
            ROOT / "vidsoftnative" / "lifecycle.py",
        ):
            self.assertTrue(path.is_file(), path)
            self.assertTrue(path.resolve().is_relative_to(ROOT.resolve()))


if __name__ == "__main__":
    unittest.main()
