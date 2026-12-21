from math import sin,cos,pi
from mathutils import Vector
from .geometry import rod,uv
def oak(x,y,z,h,p,rng,season):
    base=Vector((x,y,z));top=base+Vector((.2,0,h*.83))
    rod(base,top,h*.036,h*.008,p["bark"],"oak trunk")
    for i in range(13):
        angle=i*2.399+rng.uniform(-.2,.2)
        a=base+Vector((0,0,h*(.29+i*.035)))
        b=a+Vector((cos(angle)*h*.30,sin(angle)*h*.30,h*.30))
        mid=a.lerp(b,.54)+Vector((0,0,-h*.035))
        rod(a,mid,h*.014,h*.008,p["bark"]);rod(mid,b,h*.008,h*.0018,p["bark"])
        for j in range(4):
            t=mid.lerp(b,(j+1)/5);ang=angle+(-1)**j*.6
            tip=t+Vector((cos(ang)*h*.13,sin(ang)*h*.13,h*.13))
            rod(t,tip,h*.004,h*.0008,p["bark"])
            if season!="winter":
                r=h*rng.uniform(.075,.13)
                uv("irregular foliage cluster",tip,(r*1.25,r*.95,r*.76),rng.choice(p["foliage"]),12,8)
def fir(x,y,z,h,p,rng,season):
    rod((x,y,z),(x,y,z+h*.97),h*.015,h*.003,p["bark"],"fir trunk")
    # Tapered, needle-shaped boughs rather than spherical tiers.
    from .geometry import mesh
    for j in range(13):
        k=j/13; r=h*.29*(1-k)**1.16; lev=z+h*(.19+.78*k)
        for i in range(9):
            a=i*2*pi/9+j*1.6+rng.uniform(-.19,.19); rr=r*rng.uniform(.78,1.13)
            dx,dy=cos(a),sin(a); px,py=-dy,dx
            b=(x,y,lev); tip=(x+dx*rr,y+dy*rr,lev-r*.12)
            rod(b,tip,h*.0035,h*.0007,p["bark"],"fir branch")
            verts=[b, (x+dx*rr*.49+px*rr*.24,y+dy*rr*.49+py*rr*.24,lev),tip,
                (x+dx*rr*.49-px*rr*.24,y+dy*rr*.49-py*rr*.24,lev),
                (x+dx*rr*.35,y+dy*rr*.35,lev+h*.047),
                (x+dx*rr*.35,y+dy*rr*.35,lev-h*.024)]
            mesh("tapered fir needles",verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,5,1),(1,5,2),(2,5,3),(3,5,0)],p["pine"])
            if season=="winter":
                vv=[(a,b,c+.045) for a,b,c in verts[:5]]
                mesh("snow on needle tips",vv,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],p["snow"])
