from math import sin,cos
PROFILES={"legacy","stable_preview"}
def quality(job):
    p=job.get("quality","legacy")
    if not isinstance(p,str) or p not in PROFILES:raise ValueError("unsupported quality profile")
    if p!="legacy" and job.get("output",{}).get("artifact")!="video":raise ValueError("quality profile is video only")
    return p
def smoothstep(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
def cycle_sample(frame,offset,period,fade_frames):
    if type(frame) is not int or type(offset) is not int or type(period) is not int or type(fade_frames) is not int or fade_frames<2 or period<2*fade_frames+2:raise ValueError("invalid lifecycle parameters")
    k=(frame+offset)%period
    return k,smoothstep(min(k,period-1-k)/fade_frames)
def cyclic_pose(frame,offset,period,fade_frames,fps,origin,speed,drift,phase,kind):
    k,scale=cycle_sample(frame,offset,period,fade_frames)
    t=k/fps;x,y,top=origin
    if kind=="snowfall":
        x+=drift*t+.08*(sin(2*t+phase)-sin(phase));y+=.06*(cos(1.6*t+phase)-cos(phase))
    elif kind=="rainfall":x+=drift*t
    else:raise ValueError("unsupported particle")
    return (x,y,top-speed*t),scale,k
