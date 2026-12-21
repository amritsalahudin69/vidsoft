import copy
import json
import unittest
from pathlib import Path
from core.routing import plan

ROOT=Path(__file__).resolve().parents[1]
class Routing(unittest.TestCase):
    def sample(self):
        return json.loads((ROOT/"examples/ve34_coastal_job.json").read_text(encoding="utf-8"))
    def route(self,j):
        return plan(j,which=lambda name:"/test/blender")
    def test_explicit_valid(self):
        self.assertEqual(self.route(self.sample())["state"],"PLANNED")
    def test_auto(self):
        j=self.sample();j.pop("provider")
        self.assertEqual(self.route(j)["provider"],"vidsoft-blender")
    def test_no_fallback(self):
        j=self.sample();j["provider"]="vidsoft-compositor"
        r=self.route(j);self.assertEqual(r["state"],"BLOCKED");self.assertIsNone(r["provider"])
    def test_dependency(self):
        r=plan(self.sample(),which=lambda name:None)
        self.assertEqual(r["state"],"BLOCKED");self.assertIn("dependency",r["blockers"][0])
    def test_dynamic_block(self):
        j=self.sample();j["requires"].append("environment_dynamics")
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_interactive_camera_block(self):
        j=self.sample();j["requires"].append("interactive_camera")
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_video_block(self):
        j=self.sample();j["output"]["artifact"]="video"
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_dimensions_exact(self):
        j=self.sample();j["output"]["size"]=[720,1280]
        self.assertEqual(self.route(j)["state"],"BLOCKED")
        j["recipe"]["size"]=j["output"]["size"]
        self.assertEqual(self.route(j)["state"],"PLANNED")
    def test_unknown_terrain(self):
        j=self.sample();j["recipe"]["terrain"]="urban"
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_unverified_winter(self):
        j=self.sample();j["recipe"]["season"]="winter"
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_mode_conflict(self):
        j=self.sample();j["output"]["optical_mode"]="smooth"
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_bad_job(self):
        j=self.sample();j["requires"].append(j["requires"][0])
        self.assertRaises(ValueError,self.route,j)
    def test_scope_not_runtime(self):
        r=self.route(self.sample())
        self.assertEqual(r["runtime"],"NOT_TESTED")
        self.assertEqual(r["visual"],"NOT_TESTED")
    def test_missing_recipe(self):
        j=self.sample();j.pop("recipe")
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_no_silent_weather(self):
        j=self.sample();j["recipe"]["weather"]="snow"
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_no_silent_component_property(self):
        j=self.sample();j["recipe"]["components"][0]["animate"]=True
        self.assertEqual(self.route(j)["state"],"BLOCKED")
