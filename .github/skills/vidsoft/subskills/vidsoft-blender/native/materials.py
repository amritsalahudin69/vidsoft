"""Reusable procedural materials extracted from VE3.2."""
import bpy
def material(name,color,rough=.8,noise=None, emission=0,stone=False):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nodes=m.node_tree.nodes; links=m.node_tree.links; bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    if emission:
        bs.inputs['Emission Color'].default_value=(*color,1);bs.inputs['Emission Strength'].default_value=emission
    if noise or stone:
        coord=nodes.new('ShaderNodeTexCoord')
        tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value= noise or 10;tex.inputs['Detail'].default_value=4
        links.new(coord.outputs['Object'],tex.inputs['Vector'])
        ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*(v*.52 for v in color),1)
        ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*(min(1,v*1.28) for v in color),1)
        links.new(tex.outputs['Fac'],ramp.inputs[0])
        if stone:
            brick=nodes.new('ShaderNodeTexBrick');brick.offset=.5;brick.offset_frequency=2
            # Generated coords projected in X/Z for vertical front walls.
            sep=nodes.new('ShaderNodeSeparateXYZ');comb=nodes.new('ShaderNodeCombineXYZ')
            links.new(coord.outputs['Generated'],sep.inputs[0]);links.new(sep.outputs['X'],comb.inputs['X']);links.new(sep.outputs['Z'],comb.inputs['Y']);links.new(sep.outputs['Y'],comb.inputs['Z'])
            comb2=nodes.new('ShaderNodeCombineXYZ');links.new(sep.outputs['Y'],comb2.inputs['X']);links.new(sep.outputs['Z'],comb2.inputs['Y']);links.new(sep.outputs['X'],comb2.inputs['Z'])
            geo=nodes.new('ShaderNodeNewGeometry');ns=nodes.new('ShaderNodeSeparateXYZ');absx=nodes.new('ShaderNodeMath');absx.operation='ABSOLUTE';links.new(geo.outputs['Normal'],ns.inputs[0]);links.new(ns.outputs['X'],absx.inputs[0])
            mix=nodes.new('ShaderNodeMixRGB');links.new(absx.outputs[0],mix.inputs[0]);links.new(comb.outputs[0],mix.inputs[1]);links.new(comb2.outputs[0],mix.inputs[2])
            warp=nodes.new('ShaderNodeTexNoise');warp.inputs['Scale'].default_value=30;warp.inputs['Detail'].default_value=2;links.new(mix.outputs[0],warp.inputs['Vector'])
            bias=nodes.new('ShaderNodeVectorMath');bias.operation='SUBTRACT';links.new(warp.outputs['Color'],bias.inputs[0]);bias.inputs[1].default_value=(.5,.5,.5)
            scale=nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.017;links.new(bias.outputs[0],scale.inputs[0])
            add=nodes.new('ShaderNodeVectorMath');add.operation='ADD';links.new(mix.outputs[0],add.inputs[0]);links.new(scale.outputs[0],add.inputs[1]);links.new(add.outputs[0],brick.inputs['Vector'])
            brick.inputs['Scale'].default_value=9;brick.inputs['Brick Width'].default_value=.48;brick.inputs['Row Height'].default_value=.28;brick.inputs['Mortar Size'].default_value=.014
            brick.inputs['Color1'].default_value=(*(v*.72 for v in color),1);brick.inputs['Color2'].default_value=(*(min(v*1.3,1) for v in color),1);brick.inputs['Mortar'].default_value=(.19,.17,.15,1)
            mul=nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=.30;links.new(brick.outputs['Color'],mul.inputs[1]);links.new(tex.outputs['Fac'],mul.inputs[2]);links.new(mul.outputs[0],bs.inputs['Base Color'])
            bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.075;bump.invert=True;links.new(brick.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        else:
            links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
            bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.055;links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m
