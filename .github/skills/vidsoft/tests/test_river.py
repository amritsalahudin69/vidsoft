import json,unittest,copy,math
from pathlib import Path
from core.environment_intent import resolve_environment,flow_distance,daylight
from core.routing import plan
from core.dynamics import validate
class River(unittest.TestCase):
    def sample(self):return json.loads((Path(__file__).resolve().parents[1]/"examples/ve4c_river_job.json").read_text(encoding="utf-8"))
    def route(self,j):return plan(j,which=lambda _: "/test/blender")
    def test_combined(self):self.assertEqual(set(self.route(self.sample())["effects"]),{"flowing_river","dynamic_time_of_day"})
    def test_immutable(self):
        j=self.sample();a=copy.deepcopy(j);resolve_environment(j);self.assertEqual(j,a)
    def test_static_water(self):
        j=self.sample();j["water"]="still";self.assertEqual(set(self.route(j)["effects"]),{"dynamic_time_of_day"})
    def test_static_lighting(self):
        j=self.sample();j["lighting"]="static";self.assertEqual(set(self.route(j)["effects"]),{"flowing_river"})
    def test_static_both(self):
        j=self.sample();j["lighting"]="static";j["water"]="still";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_invalid_intent(self):
        j=self.sample();j["water"]="tsunami";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_conflict(self):
        j=self.sample();j["water"]="still";j["requires"].append("flowing_river");self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_explicit_conflict(self):
        j=self.sample();j["lighting"]="static";j["effects"]={"dynamic_time_of_day":{"start_elevation":35,"end_elevation":9}};self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_invalid_speed(self):
        j=self.sample();j["effects"]={"flowing_river":{"speed":-1}};self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_bad_sun(self):
        j=self.sample();j["effects"]={"dynamic_time_of_day":{"start_elevation":9,"end_elevation":35}};self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_flow_distance(self):self.assertEqual(flow_distance(3,1.25),3.75)
    def test_daylight_endpoints(self):
        self.assertEqual(daylight(0,4,35,9)["elevation"],35);self.assertEqual(daylight(4,4,35,9)["elevation"],9)
    def test_daylight_monotonic(self):
        a=[daylight(i/16,4,35,9)["elevation"] for i in range(65)];self.assertTrue(all(x>y for x,y in zip(a,a[1:])))
    def test_no_camera_override(self):
        j=self.sample();self.assertEqual(resolve_environment(j)["recipe"]["camera"],j["recipe"]["camera"])
    def test_river_only(self):
        j=self.sample();j["recipe"]["terrain"]="coast";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_bank(self):
        j=self.sample();j["recipe"]["components"][0]["xy"]=[0,5];self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_footprint(self):
        j=self.sample();j["recipe"]["components"][0]["dimensions"]=[20,4,3,2];self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_winter_blocked(self):
        j=self.sample();j["recipe"]["season"]="winter";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_rain_combination_blocked(self):
        j=self.sample();j["weather"]="rain";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_time_scope(self):
        j=self.sample();j["recipe"]["time"]="golden_hour";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_still_blocked(self):
        j=self.sample();j["output"]["artifact"]="still";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_missing_backend(self):self.assertEqual(plan(self.sample(),which=lambda _:None)["state"],"BLOCKED")
    def test_river_no_precip_only(self):
        j=self.sample();j.pop("water");j.pop("lighting");j["weather"]="rain";self.assertEqual(self.route(j)["state"],"BLOCKED")
