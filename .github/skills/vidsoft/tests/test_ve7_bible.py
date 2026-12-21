import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from integration.tsavskill_visual import compile_job,prepare
from examples.ve7.host_assembly import validate_timeline
R=Path(__file__).resolve().parents[1]/"examples/ve7"
class BibleHandoff(unittest.TestCase):
    def setUp(self):
        self.a=json.loads((R/"A.json").read_text())
        self.b=json.loads((R/"B.json").read_text())
    def test_timeline(self):self.assertEqual(validate_timeline([self.a,self.b]),60)
    def test_weather_auto(self):
        from core.weather import resolve_job
        self.assertEqual(set(resolve_job(compile_job(self.b))["effects"]),{"snowfall"})
    def test_source_hash_and_timing_preserved(self):
        with patch("integration.tsavskill_visual.host_contract",return_value={"version":"2.0.0"}):
            r=prepare(self.b,".",bible=R/"STORY_BIBLE.md",which=lambda _: "/fake/blender")
            self.assertEqual(r["state"],"PLANNED")
            self.assertEqual(r["source"],self.b["source"])
            self.assertFalse(r["approval_verified"])
            self.assertEqual(r["job"]["output"]["size"],[270,480])
            self.assertEqual(r["job"]["timing"],{"fps":12,"frames":30})
    def test_bible_missing_or_changed(self):
        with patch("integration.tsavskill_visual.host_contract",return_value={}):
            self.assertEqual(prepare(self.a,".")["state"],"BLOCKED")
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/"bible.md";f.write_text("changed")
                self.assertEqual(prepare(self.a,".",bible=f)["state"],"BLOCKED")
    def test_gap(self):
        self.b["source"].update(start_frame=31,end_frame_exclusive=61)
        with self.assertRaises(ValueError):validate_timeline([self.a,self.b])
    def test_overlap(self):
        self.b["source"].update(start_frame=29,end_frame_exclusive=59)
        with self.assertRaises(ValueError):validate_timeline([self.a,self.b])
    def test_interval_mismatch(self):
        self.a["delivery"]["frames"]=29
        with self.assertRaises(ValueError):compile_job(self.a)
    def test_mixed_bible(self):
        self.b["source"]["document_sha256"]="0"*64
        with self.assertRaises(ValueError):validate_timeline([self.a,self.b])
    def test_mixed_delivery(self):
        self.b["delivery"]["size"]=[480,270]
        with self.assertRaises(ValueError):validate_timeline([self.a,self.b])
    def test_no_false_approval(self):
        self.a["authority"]="APPROVED_BY_ADAPTER"
        with self.assertRaises(ValueError):compile_job(self.a)
    def test_reject_character(self):
        self.a["scene"]["characters"]=["test"]
        with self.assertRaises(ValueError):compile_job(self.a)
    def test_duplicate_id(self):
        self.b["id"]="A";self.b["source"]["shot_id"]="A"
        with self.assertRaises(ValueError):validate_timeline([self.a,self.b])
