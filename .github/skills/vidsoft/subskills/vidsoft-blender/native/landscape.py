from math import sin,cos,exp,sqrt
import random
from .geometry import mesh,uv,rod,box
from .materials import material
def profile(name,x,y):
    if name=="coast":
        edge=2.2+2.5*sin(y*.079)+.9*sin(y*.29)
        u=max(-20,min(20,(edge-x)*1.8))
        return -2.8+5.2/(1+exp(-u))+.25*sin(x*.35+y*.19)+.23*cos(y*.37)
    # lake depression with variable slopes and layered mountains behind it
    basin=(x-3)**2/12**2+(y-15)**2/23**2
    shore=-1.55+2.65*min(2.2,max(0,basin))
    far=max(0,y-26)
    peaks=(9+4*cos(x*.19)+2.1*sin(x*.49+y*.12))
    return shore+.17*sin(x*.7)*cos(y*.3)+min(1,far/23)*peaks
def terrain_grid(name,mat,extent=(-42,42,-32,64),step=.6):
    a,b,c,d=extent;nx=round((b-a)/step)+1;ny=round((d-c)/step)+1
    verts=[(a+i*step,c+j*step,profile(name,a+i*step,c+j*step)) for j in range(ny) for i in range(nx)]
    faces=[(k,k+1,k+nx+1,k+nx) for j in range(ny-1) for i in range(nx-1) for k in [j*nx+i]]
    o=mesh("continuous terrain",verts,faces,mat)
    for p in o.data.polygons:p.use_smooth=True
    return o
def water_surface(name,z,mat):
    # True mesh with small natural static surface undulation; temporal dynamics deferred.
    nx=111;ny=111;verts=[]
    for j in range(ny):
        for i in range(nx):
            x=-65+i*1.2;y=-45+j*1.2
            zz=z+.035*sin(x*1.8+y*.9)+.024*sin(x*.6-y*1.8)
            verts.append((x,y,zz))
    faces=[(k,k+1,k+nx+1,k+nx) for j in range(ny-1) for i in range(nx-1) for k in [j*nx+i]]
    o=mesh(name,verts,faces,mat)
    for p in o.data.polygons:p.use_smooth=True
    return o
def trail(points,width,height,mat):
    from mathutils import Vector
    v=[];f=[]
    for i,(x,y) in enumerate(points):
        prev=Vector(points[max(i-1,0)]);nxt=Vector(points[min(i+1,len(points)-1)])
        d=(nxt-prev).normalized();p=Vector((-d.y,d.x))
        for side in [-1,1]:
            xx=x+side*p.x*width/2;yy=y+side*p.y*width/2
            v.append((xx,yy,height(xx,yy)+.035))
    for i in range(len(points)-1):
        k=i*2;f.append((k,k+1,k+3,k+2))
    return mesh("gravel path",v,f,mat)
def rocks(x,y,z,scale,mat,rng):
    # Low-resolution mesh subdivided by irregular radial silhouette, not external assets.
    import bpy
    from math import pi
    v=[];faces=[];N=11
    for j in range(5):
        a=pi*j/4
        for i in range(N):
            b=2*pi*i/N;r=rng.uniform(.78,1.12)
            v.append((x+scale[0]*r*sin(a)*cos(b),y+scale[1]*r*sin(a)*sin(b),z+scale[2]*r*cos(a)))
    for j in range(4):
        for i in range(N):
            k=j*N+i;l=j*N+(i+1)%N;faces.append((k,l,l+N,k+N))
    o=mesh("irregular shore rock",v,faces,mat)
    md=o.modifiers.new("rounded weathering","BEVEL");md.width=.055;md.segments=2
    for p in o.data.polygons:p.use_smooth=True
    return o
