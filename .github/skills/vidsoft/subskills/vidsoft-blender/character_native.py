"""Renderer-side fixture binding. The provided samples are the sole motion source."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from core.character_binding import PARENTS,digest
from native.geometry import box,uv
from native.materials import material

def bind(scene,binding,linear):
    # Native original test robot, not a production character asset or rig generator.
    offsets={"charRoot":(0,0,0),"pelvis":(0,0,.80),"torso":(0,0,.07),"head":(0,0,.87),
             "arm.L":(-.32,0,.63),"arm.R":(.32,0,.63),"elbow.L":(0,0,-.36),"elbow.R":(0,0,-.36),
             "leg.L":(-.20,0,0),"leg.R":(.20,0,0),"knee.L":(0,0,-.36),"knee.R":(0,0,-.36)}
    nodes={}
    for name,parent in PARENTS.items():
        ob=bpy.data.objects.new("VE5A "+name,None);scene.collection.objects.link(ob);nodes[name]=ob
        if parent:ob.parent=nodes[parent]
        ob.location=offsets[name];ob.rotation_mode="XYZ"
    copper=material("VE5A copper enamel",(.77,.23,.055),.36)
    blue=material("VE5A teal enamel",(.045,.32,.32),.34)
    dark=material("VE5A joints",(.035,.045,.055),.45)
    glow=material("VE5A indicator",(.85,.72,.18),.4,None,1.2)
    def part(node,name,loc,dim,mat):
        o=box("VE5A "+name,loc,dim,mat,.035);o.parent=nodes[node];o.location=loc;return o
    part("pelvis","hip shell",(0,0,0),(.54,.34,.18),dark)
    part("torso","chest",(0,0,.42),(.59,.36,.65),copper)
    part("head","head",(0,0,.14),(.48,.39,.33),blue)
    for x in (-.12,.12):
        part("head","eye",(x,-.207,.17),(.07,.025,.08),glow)
    for side in ("L","R"):
        part("arm."+side,"upper arm",(0,0,-.16),(.16,.18,.32),blue)
        part("elbow."+side,"forearm",(0,0,-.16),(.15,.16,.32),copper)
        part("elbow."+side,"hand",(0,0,-.34),(.17,.17,.15),dark)
        part("leg."+side,"thigh",(0,0,-.17),(.20,.23,.34),blue)
        part("knee."+side,"shin",(0,0,-.17),(.18,.21,.33),copper)
        part("knee."+side,"foot",(0,-.07,-.38),(.26,.35,.12),dark)
    for sample in binding["samples"]:
        f=sample["frame"]+1
        nodes["charRoot"].location=sample["root"];nodes["charRoot"].keyframe_insert(data_path="location",frame=f)
        for name,rotation in sample["rotations"].items():
            nodes[name].rotation_euler=rotation;nodes[name].keyframe_insert(data_path="rotation_euler",frame=f)
    for node in nodes.values():linear(node)
    # Raycast actual terrain mesh, NOT an analytic floor or ground clamp. Never repair input.
    terrain=bpy.data.objects["VE4C continuous river valley"]
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(terrain,bpy.context.evaluated_depsgraph_get())
    max_error=0.; max_pose_error=0.; checks=0
    tol=.04 # fixture terrain world units only; not universal character tolerance.
    for sample in binding["samples"]:
        scene.frame_set(sample["frame"]+1)
        for name,angles in sample["rotations"].items():
            max_pose_error=max(max_pose_error,max(abs(a-b) for a,b in zip(nodes[name].rotation_euler,angles)))
        max_pose_error=max(max_pose_error,max(abs(a-b) for a,b in zip(nodes["charRoot"].location,sample["root"])))
        for side in ("L","R"):
            for x in (-.13,0,.13):
                for y in (-.245,-.07,.105):
                    sole=nodes["knee."+side].matrix_world@Vector((x,y,-.44))
                    hit,*_=tree.ray_cast(Vector((sole.x,sole.y,sole.z+5)),Vector((0,0,-1)),10)
                    if hit is None:raise RuntimeError("fixture ground support missing")
                    max_error=max(max_error,abs(sole.z-hit.z));checks+=1
    if max_error>tol:raise RuntimeError(f"fixture ground contact failed: {max_error}")
    if max_pose_error>1e-5:raise RuntimeError("fixture pose fidelity failed")
    return {"binding_sha256":digest(binding),"source":"synthetic_fixture","motion_generated_by_vidsoft":False,
            "pose_frames":len(binding["samples"]),"max_pose_component_error":max_pose_error,"ground_samples":checks,
            "max_ground_error":max_error,"ground_tolerance":tol,"hierarchy":{k:(v.parent.name[5:] if v.parent else None) for k,v in nodes.items()}}
