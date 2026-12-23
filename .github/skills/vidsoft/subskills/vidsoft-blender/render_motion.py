"""Native animation, child implementation. Base scene generation is reused unchanged."""
import bpy, json, sys, runpy, tempfile, random, math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from core.dynamics import validate, frame_time, wave_weights, wind_offset, leaf_pose
from native.landscape import profile
from native.geometry import mesh
from native.materials import material
config_path,destination=sys.argv[sys.argv.index("--")+1:]
job=json.loads(Path(config_path).read_text(encoding="utf-8"))
recipe=job["recipe"]; timing,effects=validate(job["timing"],job["effects"])
out=Path(destination).resolve()
if job.get("_peo03_request"):
    from render_motion_reuse import execute as execute_reuse
    execute_reuse(job["_peo03_request"])
    raise SystemExit(0)
out.mkdir(parents=True,exist_ok=False)
frames=out/"frames";frames.mkdir()
# Execute unchanged VE3.3 native builder, then animate actual scene; intermediate still stays temporary.
# river is a separate child-native profile, preserving all legacy still construction.
def linear(o):
    a=o.animation_data
    if a and a.action:
        action=a.action
        if hasattr(action,"fcurves"):
            curves=action.fcurves
        else:
            curves=(fc for layer in action.layers for strip in layer.strips
                    for bag in strip.channelbags for fc in bag.fcurves)
        for fc in curves:
            for k in fc.keyframe_points:k.interpolation="LINEAR"
river_metrics={}
if recipe["terrain"]=="river":
    from river_native import build
    river_metrics=build(recipe,timing,effects,linear)
else:
    with tempfile.TemporaryDirectory() as td:
        rp=Path(td)/"recipe.json";rp.write_text(json.dumps(recipe),encoding="utf-8")
        prev=sys.argv[:];sys.argv=["blender","--",str(rp),str(Path(td)/"base")]
        runpy.run_path(str(HERE/"render_scene.py"),run_name="__main__")
        sys.argv=prev
s=bpy.context.scene; fps=timing["fps"]; n=timing["frames"]
s.render.fps=fps;s.render.fps_base=1;s.frame_start=1;s.frame_end=n
s.cycles.samples=8;s.cycles.use_animated_seed=False;s.cycles.seed=123
s.render.use_file_extension=True
rng=random.Random(recipe["seed"]+400)
metrics=dict(river_metrics)
if recipe["terrain"]=="river":
    s.cycles.samples=12;s.cycles.use_denoising=False
if "water_ripples" in effects:
    e=effects["water_ripples"];w=bpy.data.objects.get("sea surface" if recipe["terrain"]=="coast" else "lake surface")
    if w is None:raise RuntimeError("water target missing")
    base=w.shape_key_add(name="Basis"); level=-.2 if recipe["terrain"]=="coast" else 0
    for v in base.data:v.co.z=level
    keys=[w.shape_key_add(name=x) for x in ("wave_sin_a","wave_cos_a","wave_sin_b","wave_cos_b")]
    for k in keys:k.slider_min=-1;k.slider_max=1
    for i,v in enumerate(base.data):
        x,y,_=v.co
        phases=(1.8*x+.9*y,.6*x-1.8*y)
        dz=(e["amplitude"]*.65*math.cos(phases[0]),e["amplitude"]*.65*math.sin(phases[0]),e["amplitude"]*.35*math.cos(phases[1]),e["amplitude"]*.35*math.sin(phases[1]))
        for k,h in zip(keys,dz):k.data[i].co=v.co+Vector((0,0,h))
    for f in range(n):
        for k,value in zip(keys,wave_weights(frame_time(f,fps),e["frequency_hz"])):
            k.value=value;k.keyframe_insert(data_path="value",frame=f+1)
    linear(w.data.shape_keys)
    metrics["water_shape_keys"]=len(keys)
if "vegetation_wind" in effects:
    e=effects["vegetation_wind"]
    # Only foliage cluster meshes move; fixed trunks and small amplitudes preserve contacts.
    targets=[o for o in s.objects if o.name.startswith("irregular foliage cluster") and o.location.y<24]
    if not targets:raise RuntimeError("no foliage clusters")
    for o in targets:
        origin=o.location.copy();phase=origin.x*.17+origin.y*.11
        for f in range(n):
            t=frame_time(f,fps);x,y=wind_offset(t,phase,e["amplitude"],e["frequency_hz"])
            o.location=origin+Vector((x,y,0));o.keyframe_insert(data_path="location",frame=f+1)
        linear(o)
    metrics["wind_clusters"]=len(targets)
if "falling_leaves" in effects:
    e=effects["falling_leaves"]; mats=[material("VE4A leaf amber",(.72,.24,.025),.76,5),material("VE4A leaf copper",(.47,.075,.025),.8,5)]
    # Near/mid camera volume and conservative vertical margin. No respawn or wrap.
    direction=(Vector(recipe["camera"]["target"])-s.camera.location).normalized()
    right=s.camera.matrix_world.to_quaternion()@Vector((1,0,0))
    up=s.camera.matrix_world.to_quaternion()@Vector((0,1,0))
    bpy.context.view_layer.update()
    end=(n-1)/fps
    for i in range(e["count"]):
        depth=rng.uniform(8,24)
        origin=s.camera.location+direction*depth+right*rng.uniform(-.36,.36)*depth+up*rng.uniform(-.13,.20)*depth
        origin.z=max(origin.z,profile(recipe["terrain"],origin.x,origin.y)+e["fall_speed"]*end+1.2)
        # Prevent contact with terrain at the end including horizontal drift; geometry occludes naturally.
        origin.z=max(origin.z,profile(recipe["terrain"],origin.x+e["drift"]*end,origin.y)+e["fall_speed"]*end+1.2)
        a=rng.uniform(.055,.13);b=a*rng.uniform(.42,.65)
        leaf=mesh("VE4A falling leaf",[(0,-a,0),(-b,-a*.15,0),(-b*.75,a*.55,0),(0,a,0),(b*.75,a*.55,0),(b,-a*.15,0),(0,0,a*.17)],[(k,(k+1)%6,6) for k in range(6)],mats[i%2])
        phase=rng.uniform(0,math.tau);speed=e["fall_speed"]*rng.uniform(.82,1)
        for f in range(n):
            pos,rot=leaf_pose(frame_time(f,fps),origin,phase,speed,e["drift"])
            leaf.location=pos;leaf.rotation_euler=rot
            leaf.keyframe_insert(data_path="location",frame=f+1);leaf.keyframe_insert(data_path="rotation_euler",frame=f+1)
        linear(leaf)
    metrics["leaf_objects"]=e["count"]
from weather_native import apply as apply_weather
metrics.update(apply_weather(s,recipe,timing,effects,linear,stable=job.get("quality")=="stable_preview"))
if job.get("character_binding"):
    from character_native import bind
    metrics["character_binding"]=bind(s,job["character_binding"],linear)
s.frame_set(1)
ext=[i.filepath for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE") and i.filepath]
assert not ext
s.render.filepath=str(frames/"000000.png");bpy.ops.wm.save_as_mainfile(filepath=str(out/"native.blend"))
# Render every frame, not interpolation or duplication.
for i in range(n):
    s.frame_set(i+1);s.render.filepath=str(frames/f"{i:06d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"VE4A_FRAME {i+1}/{n}",flush=True)
(out/"source_evidence.json").write_text(json.dumps({"engine":s.render.engine,"renderer":bpy.app.version_string,"rendered":True,"dimensions":recipe["size"],"fps":fps,"frames":n,"external_image_sources":ext,"effects":sorted(effects),"animated_targets":metrics,"source_frames":len(list(frames.glob("*.png"))),"visual_acceptance":"PENDING"},indent=2),encoding="utf-8")
