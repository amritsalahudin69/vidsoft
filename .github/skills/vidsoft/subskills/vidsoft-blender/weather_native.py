"""Native precipitation implementation; parent owns semantics and trajectories."""
import bpy, random, math
from mathutils import Vector
from native.geometry import mesh
from native.landscape import profile
from native.materials import material
from core.weather import precipitation_pose
from core.dynamics import frame_time
from core.temporal_quality import cyclic_pose

def apply(scene,recipe,timing,effects,linear,stable=False):
    metrics={}
    fps,n=timing["fps"],timing["frames"]
    end=(n-1)/fps
    bpy.context.view_layer.update()
    camera=scene.camera
    forward=(Vector(recipe["camera"]["target"])-camera.location).normalized()
    right=camera.matrix_world.to_quaternion()@Vector((1,0,0))
    up=camera.matrix_world.to_quaternion()@Vector((0,1,0))
    for kind in ("snowfall","rainfall"):
        if kind not in effects:continue
        e=effects[kind];rng=random.Random(recipe["seed"]+(42 if kind=="snowfall" else 43))
        if kind=="snowfall":
            mat=material("VE4B snowflake",(.94,.97,1),.6,None,.55)
        else:
            mat=material("VE4B rain streak",(.46,.63,.76),.26,None,.22)
            # Muted cloudy look and wet ground response; no sky texture or rain overlay.
            for node in scene.world.node_tree.nodes:
                if node.bl_idname=="ShaderNodeBackground":node.inputs["Strength"].default_value*=.65
                if node.bl_idname=="ShaderNodeValToRGB" and len(node.color_ramp.elements)==3:
                    for el,c in zip(node.color_ramp.elements,[(.45,.51,.58,1),(.31,.39,.48,1),(.22,.30,.43,1)]):el.color=c
            for light in bpy.data.lights:
                if light.type=="SUN":light.energy*=.25;light.color=(.72,.82,1)
            for name in ("ground","trail","stone","slate"):
                target=bpy.data.materials.get(name)
                if target:
                    bs=target.node_tree.nodes.get("Principled BSDF")
                    if bs:bs.inputs["Roughness"].default_value=.31
        for i in range(e["count"]):
            depth=rng.uniform(5,26); origin=camera.location+forward*depth+right*rng.uniform(-.42,.42)*depth+up*rng.uniform(-.23,.23)*depth
            speed=e["fall_speed"]*rng.uniform(.8,1.15); phase=rng.uniform(0,math.tau)
            if stable:
                lifetime=rng.uniform(2.2,3.4) if kind=="rainfall" else rng.uniform(8,14)
                period=round(lifetime*fps);fade_frames=max(3,round(fps*.23))
                offset=int((i+.5)/e["count"]*period)
                floor=max(-.2,max(profile(recipe["terrain"],origin.x+e["drift"]*k/fps,origin.y+dy) for k in range(period) for dy in (-.08,0,.08)))
                origin.z=floor+.65+speed*(period-1)/fps
            elif kind=="rainfall":origin.z+=rng.uniform(0,speed*end)
            else:origin.z+=rng.uniform(-.2,.8)
            r=e["radius"]*rng.uniform(.66,1.45)
            length=r if kind=="snowfall" else e["length"]*rng.uniform(.7,1.25)
            # Octahedron: finite 3D volume; rain tilted along drift vector.
            obj=mesh("VE4B "+kind,[(r,0,0),(-r,0,0),(0,r,0),(0,-r,0),(0,0,length),(0,0,-length)],[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)],mat)
            if kind=="rainfall":obj.rotation_euler.y=-math.atan2(e["drift"],speed)
            for f in range(n):
                t=frame_time(f,fps)
                if stable:
                    pos,cycle_scale,_=cyclic_pose(f,offset,period,fade_frames,fps,origin,speed,e["drift"],phase,kind)
                else:
                    pos=precipitation_pose(t,origin,speed,e["drift"],phase,kind);cycle_scale=1

                floor=max(-.2,profile(recipe["terrain"],pos[0],pos[1]))
                # Disappear smoothly before crossing modeled terrain/sea; geometry handles view occlusion.
                fade=max(0,min(1,(pos[2]-floor-length)/.30))
                obj.location=pos;obj.scale=(fade*cycle_scale,)*3
                obj.keyframe_insert(data_path="location",frame=f+1);obj.keyframe_insert(data_path="scale",frame=f+1)
            linear(obj)
        metrics[kind+"_objects"]=e["count"]
    if stable and any(k in effects for k in ("snowfall","rainfall")):metrics["lifecycle"]="staggered_faded_recycle"
    return metrics
