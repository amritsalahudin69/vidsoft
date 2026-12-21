"""Child-only geometry profile; no Blender dependency."""
from math import sin,cos,exp
def center(y):return 2.5*sin(y*.12)
def halfwidth(y):return 2.6+.35*sin(y*.17)
def water_height(y):return .016*y
def ground(x,y):
    d=abs(x-center(y))-halfwidth(y)
    bank= min(1.0,max(0.0,d/1.5));bank=bank*bank*(3-2*bank)
    outer=max(0,d-2)
    return water_height(y)-.48+1.65*bank+.14*sin(y*.22)*sin(x*.3)*bank+min(1,outer/19)**2*(2+1.4*cos(y*.14))+max(0,min(1,(y-25)/25))*(3+2*cos(x*.19))*bank
def validate_river(recipe):
    from math import radians,sin,cos
    if recipe["season"] not in ("autumn","summer"):raise ValueError("unsupported river season")
    for c in recipe["components"]:
        if c["kind"] not in ("cottage","oak","fir","rock"):raise ValueError("unsupported river component")
        x,y=c["xy"]
        points=[(x,y)]
        if c["kind"]=="cottage":
            w,d,_,_=c["dimensions"];a=radians(c.get("yaw",0))
            for u in [-w/2-.4,0,w/2+.4]:
                for v in [-d/2-.6,0,d/2+.6]:
                    points.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)))
        if any(abs(xx-center(yy))<halfwidth(yy)+1.6 or abs(xx)>39 or not -29<=yy<=61 for xx,yy in points):raise ValueError("river component footprint crosses bank/extent")
    return recipe
