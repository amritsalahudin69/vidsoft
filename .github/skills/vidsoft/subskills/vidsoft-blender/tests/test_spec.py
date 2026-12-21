import unittest,json
from pathlib import Path
from spec import validate
class TestSpec(unittest.TestCase):
    def sample(self):return json.loads((Path(__file__).resolve().parents[1]/"examples/coastal_autumn.json").read_text(encoding="utf8"))
    def test_both(self):
        for p in (Path(__file__).resolve().parents[1]/"examples").glob("*.json"):self.assertIsInstance(validate(json.loads(p.read_text(encoding="utf8"))),dict)
    def test_unknown_profile(self):
        a=self.sample();a["terrain"]="urban";self.assertRaises(ValueError,validate,a)
    def test_unknown_component(self):
        a=self.sample();a["components"][0]["kind"]="dragon";self.assertRaises(ValueError,validate,a)
    def test_bad_dims(self):
        a=self.sample();a["size"]=[0,648];self.assertRaises(ValueError,validate,a)
    def test_camera(self):
        a=self.sample();a["camera"]["target"]=a["camera"]["position"];self.assertRaises(ValueError,validate,a)
    def test_outside_terrain(self):
        a=self.sample();a["components"][0]["xy"]=[80,0];self.assertRaises(ValueError,validate,a)
    def test_bad_pier(self):
        a=self.sample();a["components"].append({"kind":"pier","xy":[40,0],"length":8});self.assertRaises(ValueError,validate,a)
    def test_bad_yaw(self):
        a=self.sample();a["components"][1]["yaw"]="invalid";self.assertRaises(ValueError,validate,a)
