"""Parent visual intent resolution; structured jobs authored by agents."""
from copy import deepcopy
DEFAULTS={"flowing_river":{"speed":1.25},"dynamic_time_of_day":{"start_elevation":35.0,"end_elevation":9.0}}
def resolve_environment(job):
    j=deepcopy(job)
    if not isinstance(j,dict):raise ValueError("job must be object")
    for field,effect,allowed in (("water","flowing_river",("flowing","still")),("lighting","dynamic_time_of_day",("afternoon_to_golden_hour","static"))):
        if field not in j:continue
        value=j.pop(field)
        if value not in allowed:raise ValueError("unsupported "+field+" intent")
        if not isinstance(j.get("output"),dict) or j["output"].get("artifact")!="video":raise ValueError("environment temporal intent needs video")
        effects=j.setdefault("effects",{});required=j.setdefault("requires",[])
        if not isinstance(effects,dict) or not isinstance(required,list):raise ValueError("invalid effect declarations")
        if value==allowed[1]:
            if effect in effects or effect in required:raise ValueError("static override conflicts with "+effect)
            continue
        effects.setdefault(effect,deepcopy(DEFAULTS[effect]))
        for name in (effect,"environment_dynamics"):
            if name not in required:required.append(name)
    return j
def flow_distance(t,speed):
    return t*speed
def daylight(t,end,start_elevation,end_elevation):
    u=max(0,min(1,t/end));u=u*u*(3-2*u)
    return {"elevation":start_elevation+(end_elevation-start_elevation)*u,"warmth":u,"energy":2.1-0.8*u}
