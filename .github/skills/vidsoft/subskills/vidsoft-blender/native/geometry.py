"""Reusable geometry helpers extracted from VE3.2."""
import bpy
from mathutils import Vector
from math import sin,cos,pi
def mesh(name,verts,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.data.materials.append(mat);return o
def box(name,loc,dim,mat,bevel=0):
    a,b,c=(v/2 for v in dim)
    o=mesh(name,[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    o.location=loc
    if bevel:
        md=o.modifiers.new('soft edge','BEVEL');md.width=bevel;md.segments=2
        md=o.modifiers.new('normals','WEIGHTED_NORMAL')
    return o
sphere_meshes={}
def uv(name,loc,scale,mat,segments=16,rings=8):
    import bmesh
    key=(mat.name,segments,rings)
    if key not in sphere_meshes:
        bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=segments,v_segments=rings,radius=1)
        me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat)
        for p in me.polygons:p.use_smooth=True
        sphere_meshes[key]=me
    o=bpy.data.objects.new(name,sphere_meshes[key]);bpy.context.scene.collection.objects.link(o);o.location=loc;o.scale=scale
    return o
def rod(a,b,r1,r2,mat,name='branch'):
    a,b=Vector(a),Vector(b);d=b-a;L=d.length
    n=10;verts=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n),z) for r,z in [(r1,-L/2),(r2,L/2)] for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,verts,faces,mat);o.location=(a+b)/2;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    for p in o.data.polygons:p.use_smooth=True
    return o
