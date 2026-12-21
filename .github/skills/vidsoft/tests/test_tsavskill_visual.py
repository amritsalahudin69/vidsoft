import copy,json,unittest,tempfile
from pathlib import Path
from integration.tsavskill_visual import compile_job,prepare,canonical_hash,host_contract
from core.routing import plan
R=Path(__file__).resolve().parents[1]
class Handoff(unittest.TestCase):
    def setUp(self):
        self.s=json.loads((R/"examples/ve6a/river_shot.json").read_text(encoding="utf-8"))
    def test_nominal(self):
        j=compile_job(self.s);p=plan(j,which=lambda _: "/fake/blender")
        self.assertEqual(p["state"],"PLANNED")
        self.assertEqual(p["provider"],"vidsoft-blender")
        self.assertEqual(set(p["effects"]),{"flowing_river","dynamic_time_of_day"})
        self.assertEqual(j["timing"],{"fps":12,"frames":36})
    def test_immutable(self):
        h=canonical_hash(self.s);compile_job(self.s);self.assertEqual(h,canonical_hash(self.s))
    def test_no_fixed_layout(self):
        self.s["delivery"]["size"]=[270,480]
        j=compile_job(self.s);self.assertEqual(plan(j,which=lambda _: "/fake/blender")["state"],"PLANNED");self.assertEqual(j["recipe"]["size"],[270,480])
    def test_timing_preserved(self):
        self.s["delivery"]["fps"]=24;self.s["delivery"]["frames"]=96
        j=compile_job(self.s);self.assertEqual(j["timing"],{"fps":24,"frames":96})
    def test_camera_preserved(self):self.assertEqual(compile_job(self.s)["recipe"]["camera"],self.s["scene"]["camera"])
    def test_character_rejected(self):
        self.s["scene"]["characters"]=["actor"]
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_interactive_rejected(self):
        self.s["scene"]["interactive_camera"]=True
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_audio_rejected(self):
        self.s["scene"]["audio"]=True
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_subtitles_rejected(self):
        self.s["scene"]["subtitles"]=True
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_html_no_fallback(self):
        self.s["binding"]["engine"]="scene-prodhtml"
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_no_owner_change(self):
        self.s["binding"]["timeline_owner"]="vidsoft"
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_no_silent_capability_drop(self):
        self.s["required_capabilities"].append("rainfall")
        self.assertEqual(plan(compile_job(self.s),which=lambda _: "/fake/blender")["state"],"BLOCKED")
    def test_no_html_output(self):
        self.s["delivery"]["artifact"]="html"
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_missing_capability(self):
        self.s["required_capabilities"].remove("continuous_mp4")
        with self.assertRaises(ValueError):compile_job(self.s)
    def test_missing_host(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(prepare(self.s,d)["state"],"BLOCKED")
    def test_wrong_version(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,"RELEASE_MANIFEST.json").write_text(json.dumps({"version":"1.0.0"}))
            self.assertEqual(prepare(self.s,d)["state"],"BLOCKED")
    def test_bad_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/"RELEASE_MANIFEST.json").write_text(json.dumps({"version":"2.0.0-rc.1","files":{}}))
            for f in [".github/skills/scene-production/SKILL.md",".github/skills/scene-production/references/engine-integration.md"]:
                a=p/f;a.parent.mkdir(parents=True,exist_ok=True);a.write_text("modified")
            self.assertEqual(prepare(self.s,d)["state"],"BLOCKED")
    def test_missing_blender(self):
        self.assertEqual(plan(compile_job(self.s),which=lambda _:None)["state"],"BLOCKED")
    def test_reject_unknown_scene_field(self):
        self.s["scene"]["random_new_requirement"]=1
        with self.assertRaises(ValueError):compile_job(self.s)
if __name__=="__main__":unittest.main()
