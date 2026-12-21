"""Child river construction and lighting; parent supplies temporal semantics."""
import bpy,math,random
from mathutils import Vector,Matrix
from native.geometry import mesh,box,uv
from native.materials import material
from native.architecture import cottage
from native.vegetation import oak,fir
from native.landscape import trail,rocks
from native.lighting import apply as base_lighting
from river_profile import center,halfwidth,water_height,ground
from core.dynamics import frame_time
from core.environment_intent import daylight,flow_distance

def build(recipe,timing,effects,linear):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;rng=random.Random(recipe["seed"]);season=recipe["season"]
    palette={}
    for name,c,rough,noise,em,stone in [
      ("snow",(.83,.89,.98),.9,5,0,False),("slate",(.13,.15,.18),.8,13,0,False),("wood",(.11,.06,.035),.82,7,0,False),
      ("trim",(.52,.46,.35),.93,8,0,False),("iron",(.04,.045,.05),.5,None,0,False),("glass",(.95,.48,.16),.4,None,1.8,False),
      ("glass2",(.8,.3,.09),.5,None,.7,False),("door",(.09,.18,.15),.76,5,0,False),("paint",(.78,.76,.63),.84,8,0,False),
      ("red",(.37,.062,.034),.8,8,0,False),("stone",(.48,.39,.28),.95,None,0,True),("bark",(.14,.08,.05),.94,9,0,False),
      ("pine",(.075,.16,.084),.9,8,0,False),("rock",(.25,.23,.20),.91,5,0,False),("ground",(.23,.32,.09),.91,4,0,False),("trail",(.44,.35,.23),.94,11,0,False)]:
        palette[name]=material(name,c,rough,noise,em,stone)
    colors=[(.52,.20,.034),(.72,.37,.045),(.34,.105,.025),(.22,.32,.08)] if season=="autumn" else [(.13,.30,.06),(.19,.35,.09),(.11,.19,.04)]
    palette["foliage"]=[material("foliage "+str(i),c,.85,8) for i,c in enumerate(colors)]
    # Fixed terrain and curved, sloped water ribbon share the same bank profile.
    nx,ny=201,241
    verts=[(-42+i*.42,-35+j*.42,ground(-42+i*.42,-35+j*.42)) for j in range(ny) for i in range(nx)]
    faces=[(k,k+1,k+nx+1,k+nx) for j in range(ny-1) for i in range(nx-1) for k in [j*nx+i]]
    o=mesh("VE4C continuous river valley",verts,faces,palette["ground"])
    for p in o.data.polygons:p.use_smooth=True
    mat=material("VE4C flowing water",(.038,.19,.24),.23)
    n=mat.node_tree.nodes;l=mat.node_tree.links;bs=n.get("Principled BSDF");bs.inputs["Metallic"].default_value=.17;bs.inputs["IOR"].default_value=1.333
    tc=n.new("ShaderNodeTexCoord");mapping=n.new("ShaderNodeVectorMath");mapping.operation="ADD";mapping.name="VE4C downstream phase"
    scale=n.new("ShaderNodeVectorMath");scale.operation="MULTIPLY";scale.inputs[1].default_value=(3,.72,1)
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=2.2;noise.inputs["Detail"].default_value=2.5
    l.new(tc.outputs["Object"],mapping.inputs[0]);l.new(mapping.outputs[0],scale.inputs[0]);l.new(scale.outputs[0],noise.inputs[0])
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[0].color=(.017,.085,.11,1);ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(.12,.32,.37,1)
    l.new(noise.outputs["Fac"],ramp.inputs[0]);l.new(ramp.outputs[0],bs.inputs["Base Color"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.32;bump.inputs["Distance"].default_value=.09;l.new(noise.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs[0],bs.inputs["Normal"])
    nx,ny=17,251
    verts=[(center(y)+(2*i/(nx-1)-1)*(halfwidth(y)+1),y,water_height(y)) for j in range(ny) for y in [-35+j*.4] for i in range(nx)]
    faces=[(k,k+1,k+nx+1,k+nx) for j in range(ny-1) for i in range(nx-1) for k in [j*nx+i]]
    w=mesh("VE4C river ribbon",verts,faces,mat)
    for p in w.data.polygons:p.use_smooth=True
    for side in (-1,1):
        trail([(center(y)+side*(halfwidth(y)+2.4),y) for y in range(-29,35)],.9,ground,palette["trail"])
        for i in range(24):
            y=rng.uniform(-22,39);x=center(y)+side*(halfwidth(y)+rng.uniform(.5,1.3))
            rocks(x,y,ground(x,y),(.42,rng.uniform(.4,.8),.28),palette["rock"],rng)
    for idx,c in enumerate(recipe["components"]):
        x,y=c["xy"];z=ground(x,y);kind=c["kind"]
        if kind=="cottage":
            w,d,h,roof=c["dimensions"];yaw=math.radians(c.get("yaw",0))
            heights=[ground(x+u*math.cos(yaw)-v*math.sin(yaw),y+u*math.sin(yaw)+v*math.cos(yaw)) for u in [-w/2,0,w/2] for v in [-d/2,0,d/2]]
            base=max(heights);before=set(s.objects)
            box("VE4C cottage foundation",(x,y,(base+min(heights)-.15)/2),(w,d,base-min(heights)+.15),palette["stone"],.03)
            cottage(x,y,base,w,d,h,roof,palette["stone"],idx,palette)
            bpy.context.view_layer.update();rot=Matrix.Translation(Vector((x,y,0)))@Matrix.Rotation(yaw,4,"Z")@Matrix.Translation(Vector((-x,-y,0)))
            for ob in set(s.objects)-before:ob.matrix_world=rot@ob.matrix_world
        elif kind in ("oak","fir"):(oak if kind=="oak" else fir)(x,y,z,c["height"],palette,rng,season)
        else:rocks(x,y,z,(.8,.65,.5),palette["rock"],rng)
    for i in range(38):
        y=rng.uniform(20,60);x=rng.choice([-1,1])*rng.uniform(9,35);fir(x,y,ground(x,y),rng.uniform(3,6),palette,rng,season)
    base_lighting(recipe["camera"],recipe["size"],recipe["time"])
    s=bpy.context.scene;fps=timing["fps"];num=timing["frames"];end=(num-1)/fps
    metrics={"river_surface_objects":1}
    if "flowing_river" in effects:
        speed=effects["flowing_river"]["speed"]
        for f in range(num):
            mapping.inputs[1].default_value=(0,flow_distance(frame_time(f,fps),speed),0);mapping.inputs[1].keyframe_insert(data_path="default_value",frame=f+1)
        linear(mat.node_tree)
        # Short low-contrast native streaks trace the downstream direction, not entire water mesh translation.
        foam=material("VE4C surface streak",(.35,.55,.57),.43,None,.12)
        count=75
        for i in range(count):
            y0=rng.uniform(-24,40);offset=rng.uniform(-.82,.82);ln=rng.uniform(.22,.85);wid=rng.uniform(.022,.055)
            ob=mesh("VE4C downstream streak",[(-wid,0,.0),(0,-ln/2,0),(wid,0,0),(0,ln/2,0)],[(0,1,2,3)],foam)
            for f in range(num):
                y=y0-flow_distance(frame_time(f,fps),speed);x=center(y)+offset*halfwidth(y)
                ob.location=(x,y,water_height(y)+.018);ob.rotation_euler.z=-math.atan((center(y+.02)-center(y-.02))/.04)
                ob.keyframe_insert(data_path="location",frame=f+1);ob.keyframe_insert(data_path="rotation_euler",frame=f+1)
            linear(ob)
        metrics["flow_streaks"]=count
    if "dynamic_time_of_day" in effects:
        e=effects["dynamic_time_of_day"];sun=next(o for o in s.objects if o.type=="LIGHT" and o.data.type=="SUN")
        nodes=s.world.node_tree.nodes;sky=next(n for n in nodes if n.bl_idname=="ShaderNodeTexSky")
        ramp=next(n for n in nodes if n.bl_idname=="ShaderNodeValToRGB" and len(n.color_ramp.elements)==3)
        initial=[tuple(c.color) for c in ramp.color_ramp.elements];target=[(.95,.55,.31,1),(.52,.46,.52,1),(.12,.28,.53,1)]
        for f in range(num):
            t=daylight(frame_time(f,fps),end,**e);u=t["warmth"];a=math.radians(t["elevation"])
            sun.rotation_euler=Vector((math.cos(a)*math.cos(.18),math.cos(a)*math.sin(.18),-math.sin(a))).to_track_quat("-Z","Y").to_euler();sun.keyframe_insert(data_path="rotation_euler",frame=f+1)
            sun.data.energy=t["energy"];sun.data.color=(1,.91-.26*u,.77-.43*u);sun.data.keyframe_insert(data_path="energy",frame=f+1);sun.data.keyframe_insert(data_path="color",frame=f+1)
            sky.sun_elevation=a;sky.keyframe_insert(data_path="sun_elevation",frame=f+1)
            for el,st,ed in zip(ramp.color_ramp.elements,initial,target):
                el.color=tuple(a+(b-a)*u for a,b in zip(st,ed));el.keyframe_insert(data_path="color",frame=f+1)
        for o in (sun,sun.data,s.world.node_tree):linear(o)
        metrics["animated_sun"]=1
    return metrics
