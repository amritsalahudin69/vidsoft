"""Cottage component adapted from VE3.2; dry/snow cover selected independently."""
import bpy
from math import sin,pi
from .geometry import mesh,box,uv,rod
from .materials import material
def cottage(cx,cy,z,w,d,h,roof,mat,variant,palette,snow_cover=False):
    snow,slate,wood,trim,iron,glass,glass2,door=[palette[k] for k in ("snow","slate","wood","trim","iron","glass","glass2","door")]
    box('limestone cottage',(cx,cy,z+h/2),(w,d,h),mat,.035)
    a=w/2;b=d/2;e=.28
    mesh('gable masonry',[(cx-a,cy-b,z+h),(cx-a,cy+b,z+h),(cx-a,cy,z+h+roof),(cx+a,cy-b,z+h),(cx+a,cy+b,z+h),(cx+a,cy,z+h+roof)],[(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(1,2,5,4)],mat)
    for sign in [-1,1]:
        # roof snow with irregular hanging edges
        vs=[(cx-a-e,cy,z+h+roof+.035),(cx+a+e,cy,z+h+roof+.035),(cx+a+e,cy+sign*(b+e),z+h-.08),(cx-a-e,cy+sign*(b+e),z+h-.08)]
        roofobj=mesh('slate roof',vs,[(0,1,2,3)],slate);mod=roofobj.modifiers.new('roof thickness','SOLIDIFY');mod.thickness=.12
        if snow_cover:
            v=[];f=[];nx=20;ny=8
            for j in range(ny+1):
                t=j/ny
                for i in range(nx+1):
                    xx=cx-a-e+.06+(w+2*e-.12)*i/nx
                    yy=cy+sign*(b+e)*t
                    zz=z+h+roof+.14-(roof+.08)*t+.04*sin(i*1.7+j)*sin(t*pi)
                    if j==ny: zz-=.045*(1+sin(i*.7))
                    v.append((xx,yy,zz))
            for j in range(ny):
                for i in range(nx):
                    k=j*(nx+1)+i;f.append((k,k+1,k+nx+2,k+nx+1))
            o=mesh('snow roof mantle',v,f,snow);md=o.modifiers.new('snow thickness','SOLIDIFY');md.thickness=.10
            for p in o.data.polygons:p.use_smooth=True
        box('wood fascia',(cx,cy+sign*(b+e),z+h-.07),(w+2*e,.13,.18),wood,.02)
    chimx=cx+w*.28;chimy=cy+.25
    box('chimney stack',(chimx,chimy,z+h+roof*.72),( .63,.67,1.62),mat,.04)
    box('chimney cap',(chimx,chimy,z+h+roof*.72+.83),(.81,.85,.14),trim,.025)
    for u in [-.17,.17]:
        rod((chimx+u,chimy,z+h+roof*.72+.9),(chimx+u,chimy,z+h+roof*.72+1.18),.12,.12,iron,'chimney pot')
    # layered eaves, slate strips exposed under uneven snow, snow-covered chimney crown
    if snow_cover: box('chimney snow',(chimx,chimy,z+h+roof*.72+.925),(.79,.83,.06),snow,.025)
    for sign in [-1,1]:
        for j in range(max(6,int(w/.35))):
            xx=cx-a+.16+j*.35
            yy=cy+sign*(b+.21)
            box('slate edge detail',(xx,yy,z+h-.055),(.31,.16,.07),slate,.015)
    # front fenestration, frame and mullions, stone lintel and snowy sill
    y=cy-b-.035
    def window(x,zz,ww,hh,lit):
        box('recess',(x,y,zz),(ww+.16,.13,hh+.16),wood,.025)
        box('window illuminated pane',(x,y-.09,zz),(ww,.045,hh),glass if lit else glass2,.01)
        # offset irregular curtains instead of homogeneous four-square light
        curtain=material('linen curtain',(.42,.26,.13),.93) if not bpy.data.materials.get('linen curtain') else bpy.data.materials['linen curtain']
        for direction in [-1,1]:
            if (variant+int(x*10))%3!=0:
                box('inside curtain',(x+direction*ww*.36,y-.121,zz+.04),(ww*.19,.018,hh*.84),curtain,.008)
        for dx in [-ww/2,0,ww/2]:box('vertical mullion',(x+dx,y-.14,zz),(.045,.07,hh+.06),wood,.007)
        for dz in [-hh/2,0,hh/2]:box('horizontal mullion',(x,y-.14,zz+dz),(ww+.08,.07,.045),wood,.007)
        box('stone lintel',(x,y-.06,zz+hh/2+.11),(ww+.29,.22,.16),trim,.02)
        box('sill',(x,y-.13,zz-hh/2-.08),(ww+.27,.27,.13),trim,.018)
        if snow_cover: box('sill snow',(x,y-.145,zz-hh/2-.001),(ww+.24,.26,.045),snow,.01)
    for x in [cx-w*.28,cx+w*.28]:
        window(x,z+h*.33,.77+(variant%2)*.11,1.02,(variant+int(x))%4!=0)
        if h>2.9:window(x,z+h*.76,.7,.74,variant%3!=0)
    # door, arch suggestion, stone quoins
    box('door opening',(cx,y-.035,z+.97),(.88,.14,1.96),wood,.025)
    box('painted panel door',(cx,y-.115,z+.96),(.76,.085,1.82),door,.025)
    for dx in [-.23,0,.23]:box('door panel bead',(cx+dx,y-.17,z+.92),(.028,.035,1.64),wood,.005)
    uv('brass doorknob',(cx+.27,y-.19,z+1.0),(.055,.055,.055),trim,10,6)
    box('door lintel',(cx,y-.075,z+1.99),(1.08,.24,.18),trim,.025)
    box('threshold',(cx,y-.19,z+.08),(1.14,.56,.16),trim,.025)
    for dx in [-a+.13,a-.13]:
        for k in range(int(h/.34)):
            box('corner quoin',(cx+dx,y+.01,z+.17+k*.34),(.27,.17,.285),trim,.018)
    # entrance lantern
    lx=cx+.68;lz=z+1.74
    box('wall lantern',(lx,y-.19,lz),(.16,.20,.30),glass2,.015)
    box('lantern cap',(lx,y-.19,lz+.18),(.22,.23,.07),iron,.015)
    if cy<15:
        data=bpy.data.lights.new('warm doorway glow','POINT');data.energy=24;data.color=(1,.44,.15);data.shadow_soft_size=.15
        light=bpy.data.objects.new('warm doorway glow',data);bpy.context.scene.collection.objects.link(light);light.location=(lx,y-.43,lz)
    if variant in (0,3):
        # small projecting stone porch and snow-covered lean-to
        box('porch wall left',(cx-.64,y-.48,z+.91),(.21,.73,1.84),mat,.035)
        box('porch wall right',(cx+.64,y-.48,z+.91),(.21,.73,1.84),mat,.035)
        o=box('porch slate roof',(cx,y-.43,z+2.14),(1.63,1.03,.14),slate,.035);o.rotation_euler.x=.17
        if snow_cover: o=box('porch snow',(cx,y-.43,z+2.245),(1.63,1.03,.13),snow,.05);o.rotation_euler.x=.17
    if variant in (1,2,4):
        # central dormer rises from the near roof slope
        xx=cx+w*.12;yy=cy-d*.27;zz=z+h+roof*.46
        box('dormer wall',(xx,yy,zz+.22),(1.18,1.02,.85),mat,.035)
        box('dormer window',(xx,yy-.53,zz+.29),(.62,.045,.57),glass,.018)
        for dx in [-.31,0,.31]:box('dormer trim',(xx+dx,yy-.57,zz+.29),(.045,.09,.64),wood,.01)
        for sg in [-1,1]:
            o=box('dormer snow roof',(xx+sg*.30,yy,zz+.84),(.72,1.36,.14),snow if snow_cover else slate,.035);o.rotation_euler.y=sg*.48
    # end-side windows toward lane (on both gable sides)
    for sign in [-1,1]:
        xx=cx+sign*(a+.045);zz=z+h*.65
        box('side window recess',(xx,cy-.32,zz),(.12,.78,.9),wood,.015)
        box('side warm pane',(xx+sign*.07,cy-.32,zz),(.045,.65,.77),glass2,.01)
        box('side window mullion',(xx+sign*.1,cy-.32,zz),(.06,.045,.79),wood,.005)

def lighthouse(x,y,z,h,p):
    from math import cos, sin, pi
    radius=h*.15
    rod((x,y,z),(x,y,z+h*.76),radius,radius*.65,p["paint"],"tapered coastal tower")
    for k in [0,.04,.40,.72,.76]:
        r=radius*(1-k*.38)+.07
        rod((x,y,z+h*k),(x,y,z+h*k+.13),r,r,p["red"],"tower belt")
    r=radius*.78
    rod((x,y,z+h*.76),(x,y,z+h*.79),r,r,p["trim"],"gallery platform")
    for i in range(20):
        a=i*2*pi/20;xx=x+cos(a)*r*.91;yy=y+sin(a)*r*.91
        rod((xx,yy,z+h*.79),(xx,yy,z+h*.79+.46),.035,.035,p["iron"],"gallery railing")
        b=(i+1)*2*pi/20
        rod((xx,yy,z+h*.79+.44),(x+cos(b)*r*.91,y+sin(b)*r*.91,z+h*.79+.44),.033,.033,p["iron"],"gallery handrail")
    # Glazed lantern facets with separate iron mullions.
    rr=r*.72
    for i in range(12):
        a=i*2*pi/12;b=(i+1)*2*pi/12;x1=x+rr*cos(a);y1=y+rr*sin(a);x2=x+rr*cos(b);y2=y+rr*sin(b)
        mesh("lantern glazing",[(x1,y1,z+h*.79),(x2,y2,z+h*.79),(x2,y2,z+h*.91),(x1,y1,z+h*.91)],[(0,1,2,3)],p["glass"])
        rod((x1,y1,z+h*.79),(x1,y1,z+h*.92),.045,.045,p["iron"],"lantern mullion")
    rod((x,y,z+h*.91),(x,y,z+h*.99),rr*1.26,.11,p["red"],"lantern copper cap")
    rod((x,y,z+h*.99),(x,y,z+h*1.015),.06,.02,p["iron"],"finial")
    for k in [.20,.41,.62]:
        y0=y-radius*(1-k*.44)
        box("tower opening",(x,y0-.04,z+h*k),(.40,.15,.77),p["wood"],.04)
        box("tower lit window",(x,y0-.13,z+h*k),(.28,.04,.62),p["glass2"],.02)
    box("lighthouse entry",(x,y-radius-.035,z+.85),(.71,.12,1.7),p["door"],.06)

def pier(x,y,z,p,length=8):
    for i in range(int(length/.34)):
        xx=x+i*.34
        box("pier plank",(xx,y,z),( .325,1.8,.12),p["wood"],.012)
        if i%7==0:
            for sign in [-1,1]:
                rod((xx,y+sign*.78,z-1.6),(xx,y+sign*.78,z+.73),.10,.085,p["wood"],"pier post")
