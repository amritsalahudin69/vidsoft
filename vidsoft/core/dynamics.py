"""VE4A parent-owned, renderer-neutral temporal contract (seconds, world units)."""
from math import sin,cos,pi,isfinite

CAPABILITIES={"water_ripples","falling_leaves","vegetation_wind","snowfall","rainfall","flowing_river","dynamic_time_of_day"}
def number(x,lo,hi):
    return type(x) in (int,float) and isfinite(x) and lo<=x<=hi

def validate(timing,effects):
    if not isinstance(timing,dict) or set(timing)!={"fps","frames"} or type(timing["fps"]) is not int or type(timing["frames"]) is not int:
        raise ValueError("integer fps and frames required")
    if not 12<=timing["fps"]<=30 or not 2<=timing["frames"]<=300:
        raise ValueError("candidate timing bounds exceeded")
    if not isinstance(effects,dict) or not effects or set(effects)-CAPABILITIES:
        raise ValueError("unknown or missing temporal effect")
    for name,props in effects.items():
        schema={
          "water_ripples":{"amplitude":(.01,.15),"frequency_hz":(.1,1.5)},
          "falling_leaves":{"count":(1,150),"fall_speed":(.15,1.2),"drift":(-.7,.7)},
          "vegetation_wind":{"amplitude":(.01,.20),"frequency_hz":(.1,1.5)},
          "snowfall":{"count":(1,400),"fall_speed":(.1,1.2),"drift":(-.7,.7),"radius":(.015,.12)},
          "flowing_river":{"speed":(.25,3)},
          "dynamic_time_of_day":{"start_elevation":(20,50),"end_elevation":(5,15)},
          "rainfall":{"count":(1,600),"fall_speed":(2,10),"drift":(-2,2),"radius":(.006,.04),"length":(.08,.6)}
        }[name]
        if not isinstance(props,dict) or set(props)!=set(schema) or any(not number(props[k],*bounds) for k,bounds in schema.items()):
            raise ValueError("invalid effect parameter: "+name)
        if "count" in props and type(props["count"]) is not int:raise ValueError("particle count must be integer")
    if {"snowfall","rainfall"} <= set(effects):raise ValueError("mixed precipitation not supported")
    return timing,effects

def frame_time(index,fps):
    return index/fps

def wave_weights(t,hz):
    angle=2*pi*hz*t
    return sin(angle),cos(angle),sin(angle*.69),cos(angle*.69)

def wind_offset(t,phase,amplitude,hz):
    return (amplitude*sin(2*pi*hz*t+phase),amplitude*.4*sin(2*pi*hz*t*.7+phase))

def leaf_pose(t,origin,phase,speed,drift):
    x,y,z=origin
    return ((x+drift*t+.18*(sin(2*t+phase)-sin(phase)),
             y+.14*(cos(1.45*t+phase)-cos(phase)),z-speed*t),
            (phase+1.35*t,.7*sin(2.1*t+phase),phase+.7*t))
