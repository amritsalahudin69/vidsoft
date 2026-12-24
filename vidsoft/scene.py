"""Editable 3D scene description compiled to a persistent native geometry stream."""
import math, random, json
from pathlib import Path
from math import sin, cos, pi, sqrt, exp
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a): return mul(a,1/max(1e-12,sqrt(sum(x*x for x in a))))
def fmt(values): return ' '.join(f'{v:.6g}' for v in values)
def noise(x,z):
    a,b=math.floor(x), math.floor(z);u=x-a;v=z-b;u=u*u*(3-2*u);v=v*v*(3-2*v)
    def r(i,j):
        n=(i*73856093 ^ j*19349663)&0xffffffff;n=(n^(n>>16))*0x7feb352d&0xffffffff;n=(n^(n>>15))*0x846ca68b&0xffffffff;return ((n^(n>>16))&0xffffff)/0xffffff
    return (1-v)*((1-u)*r(a,b)+u*r(a+1,b))+v*((1-u)*r(a,b+1)+u*r(a+1,b+1))
def fbm(x,z):
    return sum(noise(x*(2.07**i)+17*i,z*(2.07**i)+29*i)*.5**(i+1) for i in range(5))
class Scene:
    def __init__(self,config):
        self.lines=[];self.materials={};self.motion_count=0;self.rng=random.Random(config.get('seed',19));self.config=config;self.triangles=0
        self.terrain_funcs={}
        for name,m in config['materials'].items(): self.material(name,m)
    def material(self,name,m):
        i=len(self.materials); self.materials[name]=i
        self.lines.append('mat '+fmt([*m['color'],m.get('roughness',.8),m.get('metallic',0),m.get('emission',0),m.get('kind',0)]));return i
    def motion(self,kind,origin,amp,freq,phase=0):
        self.motion_count+=1;self.lines.append('motion '+fmt([kind,*origin,amp,freq,phase]));return self.motion_count
    def tri(self,a,b,c,mat,mi=0,ns=None):
        n=norm(cross(sub(b,a),sub(c,a)));ns=ns or (n,n,n)
        self.lines.append('tri '+fmt([self.materials[mat],mi,*a,*b,*c,*ns[0],*ns[1],*ns[2]]));self.triangles+=1
    def quad(self,a,b,c,d,mat,mi=0): self.tri(a,b,c,mat,mi);self.tri(a,c,d,mat,mi)
    def box(self,pos,size,mat,mi=0):
        x,y,z=pos;a,b,c=(i*.5 for i in size)
        p=[(x+i*a,y+j*b,z+k*c) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        for face in [(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3)]:self.quad(*(p[i] for i in face),mat,mi)
    def sphere(self,pos,r,mat,mi=0):
        self.lines.append('sphere '+fmt([self.materials[mat],mi,*pos,r]))
    def taper(self,a,b,r1,r2,mat,mi=0,sides=9,jitter=0):
        axis=norm(sub(b,a));u=norm(cross(axis,(1,0,0) if abs(axis[0])<.8 else (0,0,1)));v=cross(axis,u)
        p=[];q=[]
        for i in range(sides):
            t=i*2*pi/sides;d=add(mul(u,cos(t)),mul(v,sin(t)));k=1+self.rng.uniform(-jitter,jitter)
            p.append(add(a,mul(d,r1*k)));q.append(add(b,mul(d,r2*k)))
        for i in range(sides):
            j=(i+1)%sides
            ni=norm(add(norm(sub(p[i],a)),mul(axis,(r1-r2)/max(.001,sqrt(sum(v*v for v in sub(b,a)))))))
            nj=norm(add(norm(sub(p[j],a)),mul(axis,(r1-r2)/max(.001,sqrt(sum(v*v for v in sub(b,a)))))))
            self.tri(p[i],p[j],q[j],mat,mi,(ni,nj,nj));self.tri(p[i],q[j],q[i],mat,mi,(ni,nj,ni))
            if mat not in ('pine0','pine1','pine2'):self.tri(a,p[j],p[i],mat,mi);self.tri(b,q[i],q[j],mat,mi)
    def terrain(self,o):
        typ=o.get('profile','mountains');seed=o.get('seed',0);bounds=o['bounds'];x0,x1,z0,z1=bounds
        peaks=o.get('peaks',[]);islands=o.get('islands',[]);base=o.get('base',-.6)
        def height(x,z):
            h=base
            for cx,cz,r,hgt in peaks:
                d=sqrt(((x-cx)/r)**2+((z-cz)/r)**2)
                h+=hgt*exp(-d*d*1.75)*(0.83+.37*fbm(x*.09+seed,z*.09+seed)) 
            for cx,cz,rx,rz,hgt in islands:
                d=((x-cx)/rx)**2+((z-cz)/rz)**2
                h+=hgt*exp(-d*1.8)
            detail=o.get('detail',1)
            h+=detail*(fbm(x*.52+seed,z*.52+seed)-.43)*min(1,max(.12,(h+1)/3))
            return h
        self.terrain_funcs[o['id']]=height
        nx,nz=o.get('resolution',[100,100]);grid=[]
        for j in range(nz+1):
            row=[];z=z0+(z1-z0)*j/nz
            for i in range(nx+1):
                x=x0+(x1-x0)*i/nx;y=height(x,z);e=.12
                n=norm((height(x-e,z)-height(x+e,z),2*e,height(x,z-e)-height(x,z+e)))
                row.append(((x,y,z),n))
            grid.append(row)
        for j in range(nz):
            for i in range(nx):
                a,b,c,d=grid[j][i],grid[j+1][i],grid[j+1][i+1],grid[j][i+1]
                if "water" in self.config and max(a[0][1],b[0][1],c[0][1],d[0][1])<self.config["water"]["level"]-.7:continue
                self.tri(a[0],b[0],c[0],o['material'],ns=(a[1],b[1],c[1]));self.tri(a[0],c[0],d[0],o['material'],ns=(a[1],c[1],d[1]))
    def pine(self,p,h,wind=.02):
        x,y,z=p;r=self.rng;mi=self.motion(1,p,wind,r.uniform(.8,1.5),r.uniform(0,2*pi))
        self.taper(p,(x,y+h,z),h*.026,h*.004,'bark',mi,7)
        # asymmetric layered clusters, branch silhouettes, not single cones
        for j in range(13):
            v=j/13;yy=y+h*(.22+.70*v);rr=h*(.23*(1-v)+.025)*r.uniform(.82,1.15)
            for k in range(7):
                a=k*2*pi/7+j*1.13+r.uniform(-.22,.22);tip=(x+cos(a)*rr,y+h*(.18+.70*v)-r.uniform(0,.12),z+sin(a)*rr)
                mid=(x+cos(a)*rr*.36,yy+.12,z+sin(a)*rr*.36)
                end=add(tip,(cos(a)*rr*.20,-rr*.05,sin(a)*rr*.20))
                self.taper(mid,end,rr*.23,rr*.009,'pine'+str((j+k)%3),mi,6,.30)
                # drooping side branches grow actual geometry off the bough
                for sign in (-1,1):
                    u=a+sign*.65
                    base=add(mid,mul(sub(end,mid),.4))
                    leafend=add(base,(cos(u)*rr*.52,-rr*.18,sin(u)*rr*.52))
                    self.taper(base,leafend,rr*.12,.006,'pine'+str((j+k+1)%3),mi,5,.35)
            self.taper((x,yy-.1,z),(x,yy+h*.27,z),rr*.32,.015,'pine'+str(j%3),mi,9,.22)
    def forest(self,o):
        r=self.rng;f=self.terrain_funcs[o['terrain']];x0,x1,z0,z1=o['bounds'];count=0
        for _ in range(o['count']*20):
            x,z=r.uniform(x0,x1),r.uniform(z0,z1);y=f(x,z)
            if y<o.get('min_height',.35) or y>o.get('max_height',12):continue
            if any((x-a)**2+(z-b)**2<c*c for a,b,c in o.get('exclude',[])):continue
            self.pine((x,y-.04,z),r.uniform(*o.get('height',[2,5])),o.get('wind',.012));count+=1
            if count>=o['count']:break
    def groundcover(self,o):
        r=self.rng;f=self.terrain_funcs[o['terrain']];x0,x1,z0,z1=o['bounds']
        for _ in range(o['count']):
            x,z=r.uniform(x0,x1),r.uniform(z0,z1);y=f(x,z)
            if y<.06 or y>4 or any((x-a)**2+(z-b)**2<c*c for a,b,c in o.get('exclude',[])):continue
            h=r.uniform(.07,.23);w=r.uniform(.016,.055);ang=r.uniform(0,pi);dx,dz=cos(ang)*w,sin(ang)*w
            a=(x-dx,y-.015,z-dz);b=(x+dx,y-.015,z+dz);c=(x+dx*.6,y+h,z+dz*.6)
            self.tri(a,b,c,'grass'+str(r.randrange(3)))
            if r.random()<.035:self.sphere((x,y-.025,z),r.uniform(.055,.18),'stone')
    def object_motion(self,o):
        m=o.get('motion')
        if not m:return 0
        kind={'oscillate':3,'rotate':4,'bob':2,'wind':1}[m['type']]
        return self.motion(kind,m.get('vector',m.get('pivot',o.get('position',[0,0,0]))),m['amplitude'],m['frequency'],m.get('phase',0))
    def cabin(self,o):
        x,y,z=o['position'];w,h,d=o['size'];wall=o.get('wall','wood');roof=o.get('roof','roof');a=w/2;b=d/2;ridge=o.get('ridge',h*.65)
        # foundation and individual siding boards
        self.box((x,y+.12,z),(w+.18,.24,d+.18),'stone')
        self.box((x,y+.24+h/2,z),(w,h,d),wall)
        top=y+.24+h
        for i in range(int(h/.15)):
            yy=y+.31+i*.15
            for side in (-1,1):
                self.box((x,yy,z+side*(b+.015)),(w+.04,.024,.032),'trim_dark')
                self.box((x+side*(a+.015),yy,z),(.032,.024,d+.04),'trim_dark')
        # roof slopes and gabled front; copper/dark slate shingle seams
        dx=a+.28;dz=b+.24;yy=top-.03
        for side in (-1,1):
            A=(x,top+ridge,z-dz);B=(x,top+ridge,z+dz);C=(x+side*dx,yy,z+dz);D=(x+side*dx,yy,z-dz);self.quad(A,B,C,D,roof)
            for i in range(1,10):
                t=i/10;xx=x+side*dx*t;Y=top+ridge*(1-t)+.012
                self.taper((xx,Y,z-dz),(xx,Y,z+dz),.018,.018,'roof_seam',sides=4)
        for side in (-1,1):self.tri((x-a,top,z+side*b),(x+a,top,z+side*b),(x,top+ridge,z+side*b),wall)
        self.taper((x,top+ridge+.02,z-dz),(x,top+ridge+.02,z+dz),.038,.038,'roof_seam',sides=6)
        self.box((x+a*.48,top+ridge*.72,z+b*.52),(.35,.9,.35),'stone')
        self.box((x+a*.48,top+ridge*.72+.47,z+b*.52),(.44,.12,.44),'trim_dark')
        # lake facing front (negative z), windows with muntins and warm interior
        for xx in (x-w*.27,x+w*.27):
            cy=y+.24+h*.59;zz=z-b-.035;ww=w*.19;hh=h*.45
            self.box((xx,cy,zz),(ww+.15,hh+.15,.12),'trim')
            self.box((xx,cy,zz-.067),(ww,hh,.025),'window')
            self.box((xx,cy,zz-.085),(.045,hh,.035),'trim_dark');self.box((xx,cy,zz-.085),(ww,.045,.035),'trim_dark')
        # door and two side windows
        self.box((x,y+.24+h*.37,z-b-.045),(w*.17,h*.74,.12),'door')
        self.sphere((x+w*.057,y+.24+h*.35,z-b-.12),.04,'brass')
        for sign in (-1,1):
            for zz in (z-d*.23,z+d*.23):
                xx=x+sign*(a+.045);cy=y+.24+h*.6
                self.box((xx,cy,zz),(.11,h*.44+.12,d*.23+.12),'trim');self.box((xx+sign*.06,cy,zz),(.026,h*.44,d*.23),'window');self.box((xx+sign*.08,cy,zz),(.035,h*.44,.045),'trim_dark')
        for xx in (x-a,x+a):
            for zz in (z-b,z+b):self.box((xx,y+.24+h/2,zz),(.11,h+.01,.11),'trim')
        self.box((x,y+.15,z-b-.58),(w*.88,.13,1.02),'wood')
        for i in range(4):self.box((x,y+.11-i*.045,z-b-1.05-i*.16),(w*.33,.09,.20),'wood')
    def pier(self,o):
        x,y,z=o['position'];w,l=o['width'],o['length'];n=int(l/.19)
        for i in range(n):self.box((x,y,z+i*l/n),(w,.10,l/n-.015),'wood')
        for i in range(0,n,6):
            for a in (-1,1):self.taper((x+a*w*.42,-.65,z+i*l/n),(x+a*w*.42,y+.13,z+i*l/n),.075,.075,'bark',sides=7)
    def boat(self,o):
        x,y,z=o['position'];width,length=o.get('size',[.9,2.6]);mi=self.motion(2,(x,y,z),.055,1.3)
        rings=[]
        for j in range(13):
            t=j/12;w=width*.5*max(.035,sin(pi*t)**.7);zz=z+(t-.5)*length
            rings.append([(x-w,y+.21,zz),(x-w*.58,y-.05,zz),(x+w*.58,y-.05,zz),(x+w,y+.21,zz)])
        for j in range(12):
            for k in range(3):self.quad(rings[j][k],rings[j+1][k],rings[j+1][k+1],rings[j][k+1],'boat',mi)
            self.quad(rings[j][0],rings[j][3],rings[j+1][3],rings[j+1][0],'wood',mi)
        for j in (4,8):self.box((x,y+.24,rings[j][0][2]),(width*.77,.055,.21),'trim',mi)
    def jellyfish(self,o):
        p=o['position'];R=o['radius'];r=self.rng;mi=self.motion(6,p,o.get('pulse',.40),o.get('frequency',1.7),o.get('phase',0)); N=64;M=18
        verts=[]
        for j in range(M+1):
            a=(pi*.61)*j/M
            row=[]
            for i in range(N):
                u=i*2*pi/N; rr=R*sin(a)*(1+.025*sin(u*12)*sin(a)**4)
                v=add(p,(rr*cos(u),R*.78*cos(a),rr*sin(u)));n=norm((sin(a)*cos(u),cos(a)/.78,sin(a)*sin(u)))
                row.append((v,n))
            verts.append(row)
        for j in range(M):
            for i in range(N):
                k=(i+1)%N;a,b,c,d=verts[j][i],verts[j+1][i],verts[j+1][k],verts[j][k]
                self.tri(a[0],b[0],c[0],o.get('bell','bell'),mi,(a[1],b[1],c[1]));self.tri(a[0],c[0],d[0],o.get('bell','bell'),mi,(a[1],c[1],d[1]))
        # Emissive radial canals and rim, 3D splines sampled to fine tubular mesh.
        for i in range(24):
            u=i*2*pi/24;prev=None
            for j in range(1,23):
                a=pi*.61*j/22;rr=R*sin(a);v=add(p,(rr*cos(u)*1.004,R*.78*cos(a),rr*sin(u)*1.004))
                if prev:self.taper(prev,v,R*.005,R*.005,o.get('vein','vein'),mi,5)
                prev=v
            self.sphere(v,R*.025,o.get('rim','rim'),mi)
        for i in range(24):
            u=i*2*pi/24;length=R*r.uniform(1.5,3.7);prev=None
            for j in range(23):
                t=j/22;rr=R*(.91+.12*sin(t*7+u*2));v=add(p,(rr*cos(u)+R*.22*t*sin(t*9+u),-R*.27-length*t,rr*sin(u)+R*.18*t*cos(t*8+u)))
                if prev:self.taper(prev,v,R*.012*(1-.8*t),R*.012*(1-.8*t),o.get('tentacle','tentacle'),mi,5)
                prev=v
        for i in range(5):
            u=i*2*pi/5;prev=None
            for j in range(34):
                t=j/33;rr=R*(.15+.11*sin(t*20+u));v=add(p,(rr*cos(u+t*3),-R*.20-R*2.7*t,rr*sin(u+t*3)))
                if prev:self.taper(prev,v,R*.055*(1-.7*t),R*.055*(1-.7*t),o.get('rim','rim'),mi,7,.25)
                prev=v
    def particles(self,o):
        r=self.rng;b=o['bounds']
        for i in range(o['count']):
            p=tuple(r.uniform(b[j],b[j+3]) for j in range(3))
            m=self.motion(3,[.12,.6,.12],r.uniform(.2,.45),r.uniform(.35,.65),r.uniform(0,2*pi))
            self.sphere(p,r.uniform(*o['radius']),o['material'],m)
    def mesh(self,o,root):
        vs=[];mat=o['material'];mi=self.object_motion(o);s=o.get('scale',1);pos=o.get('position',[0,0,0]);path=(root/o['path']).resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError('mesh path outside scene directory')
        for row in path.read_text().splitlines():
            t=row.split()
            if not t:continue
            if t[0]=='v':vs.append(add(pos,mul(tuple(map(float,t[1:4])),s)))
            elif t[0]=='f':
                idx=[int(a.split('/')[0]) for a in t[1:]];v=[vs[i-1] if i>0 else vs[i] for i in idx]
                for i in range(1,len(v)-1):self.tri(v[0],v[i],v[i+1],mat,mi)
    def compile(self,path,root):
        c=self.config
        for cam in c['camera']:self.lines.append('camera '+fmt([cam['time'],*cam['position'],*cam['target'],cam['fov']]))
        light=c['sun'];self.lines.append('sun '+fmt([*light['direction'],*light['color']]))
        a=c['atmosphere'];self.lines.append('atmosphere '+fmt([a['density'],*a['color'],a.get('sky_scale',1)]))
        if c.get('medium')=='underwater':self.lines.append('medium 1')
        if 'water' in c:self.lines.append('water '+fmt([c['water']['level'],self.materials[c['water']['material']]]))
        for o in c['objects']:
            typ=o['type']
            if typ=='mesh':self.mesh(o,root)
            elif typ=='box':self.box(o['position'],o['size'],o['material'],self.object_motion(o))
            elif typ=='sphere':self.sphere(o['position'],o['radius'],o['material'],self.object_motion(o))
            elif typ=='pine':self.pine(o['position'],o['height'],o.get('wind',.015))
            elif typ in ('terrain','forest','cabin','pier','boat','groundcover','jellyfish','particles'):getattr(self,typ)(o)
            else:raise ValueError('Unknown object type: '+typ)
        path.write_text('\n'.join(self.lines)+'\n',encoding='ascii')
        return self.triangles
