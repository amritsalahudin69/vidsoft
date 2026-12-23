import bpy,math
from mathutils import Vector
def set_camera(camera):
    s=bpy.context.scene
    c=s.camera
    if c is None:
        bpy.ops.object.camera_add(location=camera["position"])
        c=bpy.context.object
        s.camera=c
    c.location=camera["position"]
    c.rotation_euler=(Vector(camera["target"])-c.location).to_track_quat("-Z","Y").to_euler()
    c.data.lens=camera["lens"];c.data.clip_end=250
    return c
def apply(camera,size,time):
    s=bpy.context.scene
    set_camera(camera)
    world=bpy.data.worlds.new("procedural atmosphere");world.use_nodes=True;s.world=world
    n=world.node_tree.nodes;l=world.node_tree.links
    sky=n.new("ShaderNodeTexSky")
    sky_models={item.identifier for item in sky.bl_rna.properties["sky_type"].enum_items}
    if "NISHITA" in sky_models:
        sky.sky_type="NISHITA"
    elif "MULTIPLE_SCATTERING" in sky_models:
        sky.sky_type="MULTIPLE_SCATTERING"
    else:
        raise RuntimeError(f"Unsupported Blender sky models: {sorted(sky_models)}")
    sky.sun_elevation=math.radians(9 if time=="golden_hour" else 35);sky.sun_disc=False
    l.new(sky.outputs[0],n.get("Background").inputs[0]);n.get("Background").inputs["Strength"].default_value=.24
    tc=n.new("ShaderNodeTexCoord");sep=n.new("ShaderNodeSeparateXYZ");l.new(tc.outputs["Normal"],sep.inputs[0])
    ab=n.new("ShaderNodeMath");ab.operation="ABSOLUTE";l.new(sep.outputs["Z"],ab.inputs[0]);scale=n.new("ShaderNodeMath");scale.operation="MULTIPLY";scale.inputs[1].default_value=3.4;l.new(ab.outputs[0],scale.inputs[0])
    ramp=n.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].color=(.95,.55,.31,1) if time=="golden_hour" else (.64,.78,.91,1);ramp.color_ramp.elements[1].color=(.12,.28,.53,1);ramp.color_ramp.elements.new(.35).color=(.52,.46,.52,1);l.new(scale.outputs[0],ramp.inputs[0])
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=10;noise.inputs["Detail"].default_value=4
    vm=n.new("ShaderNodeVectorMath");vm.operation="MULTIPLY";vm.inputs[1].default_value=(2,2,12);l.new(tc.outputs["Normal"],vm.inputs[0]);l.new(vm.outputs[0],noise.inputs[0])
    cr=n.new("ShaderNodeValToRGB");cr.color_ramp.elements[0].position=.51;cr.color_ramp.elements[0].color=(0,0,0,1);cr.color_ramp.elements[1].position=.76;cr.color_ramp.elements[1].color=(.52,.52,.52,1);l.new(noise.outputs["Fac"],cr.inputs[0])
    mixc=n.new("ShaderNodeMixRGB");l.new(cr.outputs[0],mixc.inputs[0]);l.new(ramp.outputs[0],mixc.inputs[1]);mixc.inputs[2].default_value=(.80,.57,.48,1)
    bg=n.new("ShaderNodeBackground");l.new(mixc.outputs[0],bg.inputs[0]);bg.inputs["Strength"].default_value=.75
    lp=n.new("ShaderNodeLightPath");mix=n.new("ShaderNodeMixShader");l.new(lp.outputs["Is Camera Ray"],mix.inputs[0]);l.new(n.get("Background").outputs[0],mix.inputs[1]);l.new(bg.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],n.get("World Output").inputs[0])
    bpy.ops.object.light_add(type="SUN",location=(-17,-3,9 if time=="golden_hour" else 22));sun=bpy.context.object;sun.rotation_euler=(-sun.location).to_track_quat("-Z","Y").to_euler();sun.data.energy=2.1;sun.data.color=(1,.65,.34) if time=="golden_hour" else (1,.91,.77);sun.data.angle=.12
    s.render.engine="CYCLES";s.cycles.samples=40;s.cycles.use_denoising=False;s.cycles.max_bounces=4
    s.render.resolution_x,s.render.resolution_y=size;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB";s.view_settings.view_transform="AgX";s.view_settings.look="AgX - Medium High Contrast";s.view_settings.exposure=.05
    s.world.mist_settings.start=12;s.world.mist_settings.depth=85;s.world.mist_settings.falloff="QUADRATIC";s.view_layers[0].use_pass_mist=True
    if hasattr(s,"node_tree"):
        s.use_nodes=True
        nt=s.node_tree;nt.nodes.clear();r=nt.nodes.new("CompositorNodeRLayers");fac=nt.nodes.new("CompositorNodeMath");fac.operation="MULTIPLY";fac.inputs[1].default_value=.24
        m=nt.nodes.new("CompositorNodeMixRGB");nt.links.new(r.outputs["Mist"],fac.inputs[0]);nt.links.new(fac.outputs[0],m.inputs[0]);nt.links.new(r.outputs["Image"],m.inputs[1]);m.inputs[2].default_value=(.37,.45,.55,1)
        o=nt.nodes.new("CompositorNodeComposite");nt.links.new(m.outputs[0],o.inputs[0])
    elif hasattr(s,"compositing_node_group"):
        nt=s.compositing_node_group
        if nt is None:
            nt=bpy.data.node_groups.new("VIDSOFT compositor","CompositorNodeTree")
            s.compositing_node_group=nt
        if not any(item.name=="Image" and item.in_out=="OUTPUT" for item in nt.interface.items_tree):
            nt.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
        nt.nodes.clear();r=nt.nodes.new("CompositorNodeRLayers")
        color=nt.nodes.new("CompositorNodeRGB");color.outputs["Color"].default_value=(.37,.45,.55,1)
        mask=nt.nodes.new("CompositorNodeSetAlpha");mask.inputs["Type"].default_value="Apply Mask"
        nt.links.new(color.outputs["Color"],mask.inputs["Image"]);nt.links.new(r.outputs["Mist"],mask.inputs["Alpha"])
        over=nt.nodes.new("CompositorNodeAlphaOver");over.inputs["Factor"].default_value=.24
        nt.links.new(r.outputs["Image"],over.inputs["Background"]);nt.links.new(mask.outputs["Image"],over.inputs["Foreground"])
        output=nt.nodes.new("NodeGroupOutput");nt.links.new(over.outputs["Image"],output.inputs["Image"])
    else:
        raise RuntimeError("Blender compositor node group API is unavailable")
