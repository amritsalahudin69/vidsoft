import json, unittest, math
from pathlib import Path
from core.routing import plan
from core.dynamics import validate,frame_time,wave_weights,wind_offset,leaf_pose

class Dynamics(unittest.TestCase):
    def sample(self):
        return json.loads((Path(__file__).resolve().parents[1]/'examples/ve4a_autumn_job.json').read_text(encoding='utf-8'))
    def route(self,j):return plan(j,which=lambda _: '/test/blender')
    def test_video_plan(self):self.assertEqual(self.route(self.sample())['state'],'PLANNED')
    def test_missing_effect(self):
        j=self.sample();del j['effects']['water_ripples'];self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_unknown_rain(self):
        j=self.sample();j['effects']['rainfall']={};j['requires'].append('rainfall');self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_unknown_snow(self):
        j=self.sample();j['requires'].append('snowfall');self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_bad_timing(self):
        j=self.sample();j['timing']['fps']=0;self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_bad_parameter(self):
        j=self.sample();j['effects']['water_ripples']['amplitude']=float('nan');self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_still_reject_temporal(self):
        j=self.sample();j['output']['artifact']='still';self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_time(self):self.assertEqual(frame_time(59,20),2.95)
    def test_determinism(self):
        args=(1.2,(0,0,8),.4,.6,.3)
        self.assertEqual(leaf_pose(*args),leaf_pose(*args))
    def test_falling(self):
        a,_=leaf_pose(0,(0,0,8),.4,.6,.3);b,_=leaf_pose(2,(0,0,8),.4,.6,.3)
        self.assertAlmostEqual(a[2]-b[2],1.2)
    def test_wave_bounds(self):
        for i in range(60):
            self.assertTrue(all(abs(v)<=1 for v in wave_weights(i/20,.42)))
    def test_wind_bound(self):
        for i in range(60):
            a,b=wind_offset(i/20,2,.07,.52)
            self.assertLessEqual(abs(a),.07);self.assertLessEqual(abs(b),.028000000000000004)
    def test_scope(self):
        j=self.sample();j['recipe']['terrain']='alpine';self.assertEqual(self.route(j)['state'],'BLOCKED')
    def test_dependency(self):self.assertEqual(plan(self.sample(),which=lambda _:None)['state'],'BLOCKED')
