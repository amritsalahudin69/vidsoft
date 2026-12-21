"""Bounded declarative scene recipe. Not a natural-language parser or public master prompt."""
from math import isfinite
SUPPORTED_PROFILES={"coast","alpine"}
COMPONENTS={"cottage","lighthouse","oak","fir","rock","pier"}
def validate(spec):
    if not isinstance(spec,dict): raise ValueError("spec object required")
    if spec.get("terrain") not in SUPPORTED_PROFILES: raise ValueError("unsupported terrain profile")
    size=spec.get("size")
    if not isinstance(size,list) or len(size)!=2 or any(type(v)!=int or not 128<=v<=4096 for v in size):
        raise ValueError("invalid dimensions")
    if type(spec.get("seed")) is not int:raise ValueError("seed required")
    if spec.get("season") not in {"autumn","winter","summer"}:raise ValueError("unknown season")
    if spec.get("time") not in {"golden_hour","afternoon"}:raise ValueError("unsupported time")
    camera=spec.get("camera",{})
    if not isinstance(camera,dict):raise ValueError("invalid camera")
    for key in ("position","target"):
        v=camera.get(key)
        if not isinstance(v,list) or len(v)!=3 or any(type(x) not in (int,float) or not isfinite(x) for x in v):
            raise ValueError("invalid camera")
    if camera["position"]==camera["target"]:raise ValueError("degenerate camera")
    lens=camera.get("lens")
    if type(lens) not in (int,float) or not 15<=lens<=120:raise ValueError("invalid focal length")
    components=spec.get("components")
    if not isinstance(components,list) or not components:raise ValueError("no components")
    for c in components:
        if not isinstance(c,dict) or c.get("kind") not in COMPONENTS:raise ValueError("unknown component")
        p=c.get("xy")
        if not isinstance(p,list) or len(p)!=2 or any(type(x) not in (int,float) or not isfinite(x) or abs(x)>100 for x in p):
            raise ValueError("invalid placement")
        if not (-40<=p[0]<=40 and -30<=p[1]<=62):raise ValueError("placement outside terrain mesh")
        if c["kind"]=="pier":
            l=c.get("length",8)
            if type(l) not in (int,float) or not 1<=l<=20 or p[0]+l>42:raise ValueError("invalid pier length")
        if c["kind"]=="cottage":
            d=c.get("dimensions")
            if not isinstance(d,list) or len(d)!=4 or any(type(x) not in (int,float) or not isfinite(x) or not .5<=x<=25 for x in d):
                raise ValueError("invalid cottage dimensions")
            yaw=c.get("yaw",0)
            if type(yaw) not in (int,float) or not isfinite(yaw):raise ValueError("invalid yaw")
        elif c["kind"] in {"oak","fir","lighthouse"}:
            h=c.get("height")
            if type(h) not in (int,float) or not isfinite(h) or not 1<=h<=40:raise ValueError("invalid height")
    return spec
