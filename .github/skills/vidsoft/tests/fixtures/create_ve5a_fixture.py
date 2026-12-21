import json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from core.character_binding import PARENTS
j=json.loads((ROOT/"examples/ve4c_river_job.json").read_text())
j.pop("lighting");j["timing"]={"fps":12,"frames":24};j["quality"]="stable_preview"
j["recipe"]["size"]=j["output"]["size"]=[384,216]
j["recipe"]["camera"]={"position":[-3,-8,3.8],"target":[-5.3,2,2],"lens":33}
j["requires"].append("fixture_pose_binding")
b={"schema":"vidsoft.fixture_pose.v1","source":"synthetic_fixture","rig":"river_robot_v1","basis":"RH_Z_UP_METERS_XYZ_RAD","parents":PARENTS,"timing":j["timing"],"samples":[]}
for f in range(j["timing"]["frames"]):
    t=f/12
    r={k:[0,0,0] for k in PARENTS if k!="charRoot"}
    r["arm.L"]=[0,1.95,0];r["elbow.L"]=[0,.53+.4*math.sin(t*math.tau),0]
    r["head"]=[0,0,.16*math.sin(t*math.pi)]
    r["torso"]=[0,0,.08*math.sin(t*math.pi)]
    b["samples"].append({"frame":f,"root":[-6,0,1.19],"rotations":r})
j["character_binding"]=b
(ROOT/"examples/ve5a_fixture_job.json").write_text(json.dumps(j,indent=2)+"\n",encoding="utf-8")
