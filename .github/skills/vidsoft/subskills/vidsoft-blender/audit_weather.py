"""Readback audit of serialized weather animation, not a visual quality certificate."""
import bpy,json
s=bpy.context.scene
kind=next(k for k in ("snowfall","rainfall") if any(o.name.startswith("VE4B "+k) for o in s.objects))
objects=sorted((o for o in s.objects if o.name.startswith("VE4B "+kind)),key=lambda o:o.name)
def sample(f):
    s.frame_set(f);bpy.context.view_layer.update()
    return {"positions":[list(o.location) for o in objects],"scales":[list(o.scale) for o in objects],"camera":list(s.camera.matrix_world)}
start=s.frame_start;mid=(start+s.frame_end)//2
a=sample(start);m=sample(mid);b=sample(s.frame_end);again=sample(start)
assert a["positions"]==again["positions"] and a["scales"]==again["scales"]
assert a["camera"]==m["camera"]==b["camera"]
assert all(x[2]>y[2]>z[2] for x,y,z in zip(a["positions"],m["positions"],b["positions"]))
assert all(o.animation_data for o in objects)
speeds=[(x[2]-z[2])*s.render.fps/(s.frame_end-start) for x,z in zip(a["positions"],b["positions"])]
ext=[i.filepath for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE") and i.filepath];assert not ext
assert len(objects)==(150 if kind=="snowfall" else 280)
assert s.render.fps==20 and s.frame_end-start+1==60
print("VE4B_AUDIT "+json.dumps({"effect":kind,"objects":len(objects),"fall_speed_range": [min(speeds),max(speeds)],"visible_by_scale_at_samples":[sum(v[0]>0 for v in x["scales"]) for x in (a,m,b)],"seek_reset_equal":True,"authored_camera_unchanged":True,"external_images":ext,"frames":s.frame_end-start+1,"fps":s.render.fps}))
