"""Blender entrypoint. Recipes are agent-authored internal inputs, not a user-facing schema."""
import sys,json,random
from pathlib import Path
from time import perf_counter
print("VIDSOFT_SCENE_SCRIPT_READY",flush=True)
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import bpy
from mathutils import Vector, Matrix
from math import radians,sin
from spec import validate
from scene_signature import snapshot_scene
from native.geometry import box,uv,rod
from native.materials import material
from native.architecture import cottage,lighthouse,pier
from native.vegetation import oak,fir
from native.landscape import profile,terrain_grid,water_surface,trail,rocks
from native.lighting import apply
args=sys.argv[sys.argv.index("--")+1:];spec=validate(json.loads(Path(args[0]).read_text(encoding="utf-8")));out=Path(args[1]).resolve();identity_request=json.loads(Path(args[2]).read_text(encoding="utf-8")) if len(args)>2 else None;out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
construction_started=perf_counter()
rng=random.Random(spec["seed"]);s=bpy.context.scene;season=spec["season"];terrain=spec["terrain"]
p={k:material(k,c,rough,noise,em,stone) for k,c,rough,noise,em,stone in [
 ("snow",(.83,.89,.98),.9,5,0,False),("slate",(.13,.15,.18),.85,13,0,False),
 ("wood",(.10,.055,.028),.82,7,0,False),("trim",(.52,.46,.35),.93,8,0,False),("iron",(.037,.042,.048),.5,None,0,False),
 ("glass",(.95,.48,.16),.4,None,1.8,False),("glass2",(.8,.30,.09),.5,None,.7,False),("door",(.09,.18,.15),.76,5,0,False),
 ("paint",(.78,.76,.63),.84,8,0,False),("red",(.37,.062,.034),.8,8,0,False),
 ("stone",(.48,.39,.28),.95,None,0,True),("bark",(.14,.08,.05),.94,9,0,False),("pine",(.075,.16,.084),.9,8,0,False),
 ("rock",(.25,.23,.20),.91,5,0,False),
 ("ground",(.72,.82,.91) if season=="winter" else (.26,.28,.105),.92,3,0,False),
 ("trail",(.38,.31,.23),.94,11,0,False)]}
p["foliage"]=[material("foliage "+str(i),c,.85,8) for i,c in enumerate([(.52,.20,.034),(.72,.37,.045),(.34,.105,.025),(.22,.32,.08)] if season=="autumn" else [(.13,.30,.06),(.19,.35,.09),(.11,.19,.04)])]
water=material("native water",(.055,.18,.225),.19,8)
bs=water.node_tree.nodes.get("Principled BSDF");bs.inputs["Metallic"].default_value=.36;bs.inputs["IOR"].default_value=1.333
height=lambda x,y:profile(terrain,x,y)
terrain_grid(terrain,p["ground"]);water_level=0 if terrain=="alpine" else -.2
water_surface("lake surface" if terrain=="alpine" else "sea surface",water_level,water)
if terrain=="coast":
    trail([(-5+1.1*sin(y*.13),y) for y in range(-21,26)],1.55,height,p["trail"])
    for i in range(65):
        y=rng.uniform(-23,42);x=2.2+2.5*sin(y*.079)+.9*sin(y*.29)+rng.uniform(-.9,1.9)
        z=height(x,y);scale=(rng.uniform(.5,1.3),rng.uniform(.6,1.5),rng.uniform(.45,1.4))
        rocks(x,y,max(water_level-.5,z),scale,p["rock"],rng)
else:
    trail([(-12+1.2*sin(y*.1),y) for y in range(-20,18)],1.4,height,p["trail"])
    for i in range(42):
        x=rng.uniform(-22,21);y=rng.uniform(-16,31);z=height(x,y)
        if z>water_level+.2:rocks(x,y,z,(.52,.7,.38),p["rock"],rng)
for idx,c in enumerate(spec["components"]):
    x,y=c["xy"];z=height(x,y);k=c["kind"]
    if k=="cottage":
        if z<water_level:raise ValueError("cottage base below water")
        before=set(s.objects);cottage(x,y,z,*c["dimensions"],p["stone"],idx,p,season=="winter")
        bpy.context.view_layer.update();rot=Matrix.Translation(Vector((x,y,0)))@Matrix.Rotation(radians(c.get("yaw",0)),4,"Z")@Matrix.Translation(Vector((-x,-y,0)))
        for o in set(s.objects)-before:o.matrix_world=rot@o.matrix_world
    elif k=="lighthouse":
        if z<water_level:raise ValueError("tower base below water")
        lighthouse(x,y,z,c["height"],p)
    elif k in {"oak","fir"}:
        if z<water_level:raise ValueError("tree below water")
        (oak if k=="oak" else fir)(x,y,z,c["height"],p,rng,season)
    elif k=="rock":rocks(x,y,z,(1.1,.8,.6),p["rock"],rng)
    elif k=="pier":pier(x,y,water_level+.35,p,c.get("length",8))
# seeded planting in distance, distinct profile domains; skip below-water surface.
for i in range(44):
    x=rng.uniform(-36,-11) if terrain=="coast" else rng.uniform(-37,37)
    y=rng.uniform(24,61);z=height(x,y)
    if z>water_level+.3:
        (oak if terrain=="coast" else fir)(x,y,z,rng.uniform(3.4,6.2),p,rng,season)
# scattered tiny foliage and rock garden along land, no external images
for i in range(80):
    x=rng.uniform(-20,-3);y=rng.uniform(-20,25);z=height(x,y)
    if z>water_level+.25:
        uv("ground scrub",(x,y,z+.11),(rng.uniform(.15,.45),rng.uniform(.18,.48),rng.uniform(.1,.24)),p["pine"] if season!="autumn" else rng.choice(p["foliage"]),10,6)
apply(spec["camera"],spec["size"],spec["time"])
geometry_build_seconds=perf_counter()-construction_started
s.render.filepath=str(out/"smooth.png")
ext=[i.filepath for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE") and i.filepath];assert not ext
if identity_request:
    embedded={"scene_id":identity_request["scene_id"],"scene_revision":identity_request["scene_revision"],
              "environment_recipe_sha256":identity_request["environment_recipe_sha256"],
              "runtime_version":bpy.app.version_string}
    for key,value in embedded.items():s["vidsoft_"+key]=value
    identity_text=bpy.data.texts.new("VIDSOFT_SCENE_IDENTITY")
else:
    identity_text=None
signature_started=perf_counter()
signatures=snapshot_scene(s,bpy.data)
scene_signature_seconds=perf_counter()-signature_started
if identity_text:
    identity_text.write(json.dumps(
        {"identity":embedded,"signatures":signatures},
        sort_keys=True,
    ))
save_started=perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"native.blend"))
blend_save_seconds=perf_counter()-save_started
render_started=perf_counter()
bpy.ops.render.render(write_still=True)
render_seconds=perf_counter()-render_started
(out/"source_evidence.json").write_text(json.dumps({"terrain":terrain,"season":season,"dimensions":spec["size"],"objects":len(s.objects),"mesh_objects":sum(o.type=="MESH" for o in s.objects),"external_image_sources":ext,"renderer":bpy.app.version_string,"engine":s.render.engine,"rendered":True,"geometry_build_seconds":geometry_build_seconds,"scene_signature_seconds":scene_signature_seconds,"blend_save_seconds":blend_save_seconds,"render_seconds":render_seconds,"signatures":signatures,"visual_acceptance":"PENDING"},indent=2),encoding="utf8")
