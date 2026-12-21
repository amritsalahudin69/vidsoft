import copy,json,unittest
from pathlib import Path
from core.routing import plan
from core.character_binding import validate_binding,digest
from core.temporal_quality import cycle_sample,cyclic_pose
from runtime.quality import edge_preserving_rgb
from PIL import Image
class Binding(unittest.TestCase):
    def setUp(self):
        self.j=json.loads((Path(__file__).resolve().parents[1]/"examples/ve5a_fixture_job.json").read_text())
    def route(self):return plan(self.j,which=lambda _: "/fake/blender")
    def test_plan(self):self.assertEqual(self.route()["state"],"PLANNED")
    def test_digest(self):self.assertEqual(self.route()["character_binding_sha256"],digest(self.j["character_binding"]))
    def test_immutable(self):
        prev=copy.deepcopy(self.j);self.route();self.assertEqual(prev,self.j)
    def test_wrong_parent(self):
        self.j["character_binding"]["parents"]["leg.L"]="charRoot";self.assertEqual(self.route()["state"],"BLOCKED")
    def test_missing_channel(self):
        self.j["character_binding"]["samples"][1]["rotations"].pop("head");self.assertEqual(self.route()["state"],"BLOCKED")
    def test_missing_sample(self):
        self.j["character_binding"]["samples"].pop();self.assertEqual(self.route()["state"],"BLOCKED")
    def test_wrong_frame(self):
        self.j["character_binding"]["samples"][1]["frame"]=0;self.assertEqual(self.route()["state"],"BLOCKED")
    def test_wrong_fps(self):
        self.j["character_binding"]["timing"]["fps"]=24;self.assertEqual(self.route()["state"],"BLOCKED")
    def test_wrong_basis(self):
        self.j["character_binding"]["basis"]="Y_UP";self.assertEqual(self.route()["state"],"BLOCKED")
    def test_nan(self):
        self.j["character_binding"]["samples"][2]["rotations"]["head"][0]=float("nan");self.assertEqual(self.route()["state"],"BLOCKED")
    def test_missing_declaration(self):
        self.j["requires"].remove("fixture_pose_binding");self.assertEqual(self.route()["state"],"BLOCKED")
    def test_missing_binding(self):
        self.j.pop("character_binding");self.assertEqual(self.route()["state"],"BLOCKED")
    def test_motion_unclaimed(self):
        self.j["requires"].append("character_motion");self.assertEqual(self.route()["state"],"BLOCKED")
    def test_root_move(self):
        self.j["character_binding"]["samples"][1]["root"][0]+=.01;self.assertEqual(self.route()["state"],"BLOCKED")
    def test_leg_move(self):
        self.j["character_binding"]["samples"][1]["rotations"]["leg.L"][0]=.1;self.assertEqual(self.route()["state"],"BLOCKED")
    def test_source_claim(self):
        self.j["character_binding"]["source"]="buildcharacter";self.assertEqual(self.route()["state"],"BLOCKED")
    def test_quality(self):
        self.j["quality"]="unknown";self.assertEqual(self.route()["state"],"BLOCKED")
    def test_cycle_wrap(self):
        self.assertEqual(cycle_sample(19,0,20,3),(19,0))
        self.assertEqual(cycle_sample(20,0,20,3),(0,0))
    def test_cycle_active(self):
        self.assertEqual(cycle_sample(10,0,20,3),(10,1))
    def test_cycle_repeat(self):
        a=lambda f:cyclic_pose(f,0,40,4,12,(0,0,12),3,.2,1,"rainfall")
        self.assertEqual(a(3),a(43))
    def test_filter_constant(self):
        im=Image.new("RGB",(5,9),(12,89,200))
        self.assertEqual(edge_preserving_rgb(im).tobytes(),im.tobytes())
