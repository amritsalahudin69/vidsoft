"""Read actual saved .blend; sample native flow and daylight at out-of-order times."""
import bpy,math,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from river_profile import center,halfwidth,water_height
from mathutils import Vector
s=bpy.context.scene
streaks=sorted([o for o in s.objects if o.name.startswith("VE4C downstream streak")],key=lambda o:o.name)
w=bpy.data.objects["VE4C river ribbon"];mat=w.data.materials[0];phase=mat.node_tree.nodes["VE4C downstream phase"]
sun=next(o for o in s.objects if o.type=="LIGHT" and o.data.type=="SUN")
sky=next(n for n in s.world.node_tree.nodes if n.bl_idname=="ShaderNodeTexSky")
ramp=next(n for n in s.world.node_tree.nodes if n.bl_idname=="ShaderNodeValToRGB" and len(n.color_ramp.elements)==3)
assert len(streaks)==75
def sample(f):
    s.frame_set(f);bpy.context.view_layer.update()
    direction=sun.rotation_euler.to_matrix()@Vector((0,0,-1))
    return {"positions":[list(o.location) for o in streaks],"phase":float(phase.inputs[1].default_value[1]),"sun_elevation_deg":math.degrees(math.asin(-direction.z)),"sky_elevation_deg":math.degrees(sky.sun_elevation),"sun_energy":sun.data.energy,"sun_color":list(sun.data.color),"sky_colors":[list(el.color) for el in ramp.color_ramp.elements],"water_matrix":[list(x) for x in w.matrix_world],"camera_matrix":[list(x) for x in s.camera.matrix_world]}
a=sample(s.frame_start);m=sample((s.frame_start+s.frame_end)//2);b=sample(s.frame_end);again=sample(s.frame_start)
assert a==again
for k in ("water_matrix","camera_matrix"):assert a[k]==m[k]==b[k]
assert a["phase"]<m["phase"]<b["phase"]
assert a["sun_elevation_deg"]>m["sun_elevation_deg"]>b["sun_elevation_deg"]
assert abs(a["sun_elevation_deg"]-35)<.001 and abs(b["sun_elevation_deg"]-9)<.001
assert abs(a["sky_elevation_deg"]-35)<.001 and abs(b["sky_elevation_deg"]-9)<.001
assert a["sun_energy"]>m["sun_energy"]>b["sun_energy"] and a["sky_colors"]!=b["sky_colors"]
dist=1.25*(s.frame_end-s.frame_start)/s.render.fps
for x,y,z in zip(a["positions"],m["positions"],b["positions"]):
    assert x[1]>y[1]>z[1] and abs(x[1]-z[1]-dist)<.00002
for sampledata in (a,m,b):
    assert all(abs(x-center(y))<halfwidth(y) and abs(z-water_height(y)-.018)<.00001 for x,y,z in sampledata["positions"])
assert abs(b["phase"]-dist)<.00002
external=[i.filepath for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE") and i.filepath];assert not external
for x in (a,m,b):x["sample_streak"]=x.pop("positions")[0]
print("VE4C_AUDIT "+json.dumps({"start":a,"mid":m,"end":b,"streaks":len(streaks),"downstream_distance":dist,"seek_reset_equal":True,"camera_and_water_transform_fixed":True,"external_images":external,"frames":s.frame_end-s.frame_start+1,"fps":s.render.fps}))
