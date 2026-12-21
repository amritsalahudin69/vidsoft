import json,unittest,copy
from pathlib import Path
from core.weather import resolve_job, precipitation_pose
from core.routing import plan
class Weather(unittest.TestCase):
    def sample(self,name="winter"):
        return json.loads((Path(__file__).resolve().parents[1]/f"examples/ve4b_{name}_job.json").read_text(encoding="utf-8"))
    def route(self,j):return plan(j,which=lambda _: "/test/blender")
    def test_winter_auto(self):
        self.assertEqual(set(self.route(self.sample())["effects"]),{"snowfall"})
    def test_rain(self):
        self.assertEqual(set(self.route(self.sample("rain"))["effects"]),{"rainfall"})
    def test_defaults_do_not_mutate(self):
        j=self.sample();old=copy.deepcopy(j);resolve_job(j);self.assertEqual(j,old)
    def test_clear_suppresses_snow(self):
        j=self.sample();j["weather"]="clear";r=resolve_job(j);self.assertFalse(r["effects"]);self.assertNotIn("snowfall",r["requires"])
        self.assertEqual(self.route(j)["state"],"BLOCKED") # no static video capability
    def test_clear_conflict(self):
        j=self.sample();j["weather"]="clear";j["requires"].append("snowfall");self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_mixed(self):
        j=self.sample();j["effects"]={"rainfall":{"count":10}};self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_wrong_season(self):
        j=self.sample("rain");j["recipe"]["season"]="winter";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_explicit_snow(self):
        j=self.sample();j["weather"]="snow";self.assertEqual(self.route(j)["state"],"PLANNED")
    def test_unknown_weather(self):
        j=self.sample();j["weather"]="hail";self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_auto_summer_clear(self):
        j=self.sample("rain");j["weather"]="auto";self.assertFalse(resolve_job(j)["effects"])
    def test_custom_particle_count(self):
        j=self.sample();e=resolve_job(j)["effects"];e["snowfall"]["count"]=65;j["effects"]=e
        self.assertEqual(self.route(j)["effects"]["snowfall"]["count"],65)
    def test_invalid_particle_count(self):
        j=self.sample();j["effects"]=resolve_job(j)["effects"];j["effects"]["snowfall"]["count"]=1.5
        self.assertEqual(self.route(j)["state"],"BLOCKED")
    def test_snow_slow_rain_fast(self):
        a=(0,0,10);snow=precipitation_pose(1,a,.48,.1,0,"snowfall");rain=precipitation_pose(1,a,5.2,.1,0,"rainfall")
        self.assertGreater(snow[2],rain[2])
    def test_seek_deterministic(self):
        args=(1.3,(0,0,10),.48,.16,.4,"snowfall");p=precipitation_pose(*args);precipitation_pose(0,*args[1:]);self.assertEqual(p,precipitation_pose(*args))
    def test_dependency_blocked(self):
        self.assertEqual(plan(self.sample(),which=lambda _:None)["state"],"BLOCKED")
    def test_no_weather_still(self):
        j=self.sample();j["output"]["artifact"]="still";self.assertEqual(self.route(j)["state"],"BLOCKED")
