"""Readback audit of actual saved animation, including out-of-order seeks."""
import bpy,json
from mathutils import Vector
s=bpy.context.scene
w=bpy.data.objects.get("sea surface")
leaves=sorted((o for o in s.objects if o.name.startswith("VE4A falling leaf")),key=lambda o:o.name)
canopy=sorted((o for o in s.objects if o.name.startswith("irregular foliage cluster") and o.animation_data),key=lambda o:o.name)
assert leaves and canopy and w and w.data.shape_keys
def sample(f):
    s.frame_set(f);bpy.context.view_layer.update()
    return {"leaf":list(leaves[0].location),"canopy":list(canopy[0].location),"wave":[k.value for k in list(w.data.shape_keys.key_blocks)[1:]],"camera":list(s.camera.location)}
a=sample(s.frame_start);m=sample((s.frame_start+s.frame_end)//2);b=sample(s.frame_end);again=sample(s.frame_start)
assert a==again and a["leaf"][2]>m["leaf"][2]>b["leaf"][2] and a["canopy"]!=m["canopy"] and a["wave"]!=m["wave"] and a["camera"]==b["camera"]
ext=[i.filepath for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE") and i.filepath];assert not ext
print("VE4A_AUDIT "+json.dumps({"start":a,"mid":m,"end":b,"seek_reset_equal":a==again,"leaf_count":len(leaves),"animated_canopy_count":len(canopy),"external_images":ext,"frames":s.frame_end-s.frame_start+1,"fps":s.render.fps}))
