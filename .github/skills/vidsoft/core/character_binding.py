"""Bounded, external-pose handoff. No motion synthesis; no external code execution."""
import hashlib,json,math
CAP="fixture_pose_binding"
PARENTS={"charRoot":None,"pelvis":"charRoot","torso":"pelvis","head":"torso","arm.L":"torso","elbow.L":"arm.L","arm.R":"torso","elbow.R":"arm.R","leg.L":"pelvis","knee.L":"leg.L","leg.R":"pelvis","knee.R":"leg.R"}
def digest(binding):
    return hashlib.sha256(json.dumps(binding,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def vec(v,limit):
    return isinstance(v,list) and len(v)==3 and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=limit for x in v)
def validate_binding(job):
    b=job.get("character_binding")
    required=CAP in job.get("requires",[])
    if b is None:
        if required:raise ValueError("fixture binding missing")
        return None
    if not required:raise ValueError("declare fixture_pose_binding")
    if job.get("output",{}).get("artifact")!="video":raise ValueError("binding needs video")
    if not isinstance(b,dict) or set(b)!={"schema","source","rig","basis","parents","timing","samples"}:raise ValueError("invalid binding fields")
    if (b["schema"],b["source"],b["rig"],b["basis"])!=("vidsoft.fixture_pose.v1","synthetic_fixture","river_robot_v1","RH_Z_UP_METERS_XYZ_RAD"):
        raise ValueError("unsupported character binding; no real engine adapter certified")
    if b["parents"]!=PARENTS:raise ValueError("pelvis hierarchy mismatch")
    if b["timing"]!=job.get("timing"):raise ValueError("character timeline mismatch")
    frames=job["timing"]["frames"]
    if not isinstance(b["samples"],list) or len(b["samples"])!=frames:raise ValueError("incomplete pose samples")
    for i,s in enumerate(b["samples"]):
        if not isinstance(s,dict) or set(s)!={"frame","root","rotations"} or type(s["frame"]) is not int or s["frame"]!=i or not vec(s["root"],40):
            raise ValueError("invalid pose frame/root")
        r=s["rotations"]
        if not isinstance(r,dict) or set(r)!=set(PARENTS)-{"charRoot"} or any(not vec(v,math.pi) for v in r.values()):
            raise ValueError("invalid joint rotation channels")
        # v1 fixture is planted upper-body motion ONLY; no unsupported pelvis/leg movement.
        if any(any(v!=0 for v in r[k]) for k in ("pelvis","leg.L","knee.L","leg.R","knee.R")) or s["root"]!=b["samples"][0]["root"]:
            raise ValueError("fixture supports planted upper-body motion only")
    return b
