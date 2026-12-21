"""Parent weather intent mapping; agent passes semantic values, not particle tuning."""
from copy import deepcopy
from math import sin,cos
DEFAULTS={
 "snowfall":{"count":150,"fall_speed":.48,"drift":.16,"radius":.055},
 "rainfall":{"count":280,"fall_speed":5.2,"drift":.65,"radius":.014,"length":.27}
}
PRECIPITATION=frozenset(DEFAULTS)
def resolve_job(job):
    if not isinstance(job,dict):raise ValueError("job must be object")
    j=deepcopy(job)
    if "weather" not in j:return j
    weather=j.pop("weather")
    if not isinstance(weather,str) or weather not in {"auto","clear","snow","rain"}:
        raise ValueError("unknown weather intent")
    recipe=j.get("recipe")
    if not isinstance(recipe,dict):raise ValueError("recipe required for weather")
    if j.get("output",{}).get("artifact")!="video":
        raise ValueError("weather intent is bound to video in VE4B")
    effect={"snow":"snowfall","rain":"rainfall","clear":None,"auto":"snowfall" if recipe.get("season")=="winter" else None}[weather]
    effects=j.setdefault("effects",{});required=j.setdefault("requires",[])
    if not isinstance(effects,dict) or not isinstance(required,list):raise ValueError("invalid effect declarations")
    existing=set(effects)&PRECIPITATION
    declared=set(x for x in required if isinstance(x,str))&PRECIPITATION
    permitted={effect} if effect else set()
    if (existing|declared)-permitted:raise ValueError("explicit precipitation conflicts with weather intent")
    if effect:
        effects.setdefault(effect,deepcopy(DEFAULTS[effect]))
        for name in (effect,"environment_dynamics"):
            if name not in required:required.append(name)
    return j

def precipitation_pose(t,origin,speed,drift,phase,kind):
    x,y,z=origin
    if kind=="snowfall":
        return (x+drift*t+.08*(sin(2*t+phase)-sin(phase)),
                y+.06*(cos(1.6*t+phase)-cos(phase)),z-speed*t)
    if kind=="rainfall":return (x+drift*t,y,z-speed*t)
    raise ValueError("unsupported precipitation")
