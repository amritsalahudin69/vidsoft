#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <limits>
#include <numeric>
#include <string>
#include <thread>
#include <vector>
#include <filesystem>
using namespace std;
constexpr float PI=3.14159265358979f, INF=1e20f;
struct V { float x=0,y=0,z=0; V()=default; V(float a,float b,float c):x(a),y(b),z(c){} float operator[](int i)const{return i==0?x:i==1?y:z;} V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};} V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};} V operator-()const{return {-x,-y,-z};} V operator*(float a)const{return {x*a,y*a,z*a};} V operator/(float a)const{return *this*(1/a);} V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};} V& operator+=(V b){*this=*this+b;return *this;} };
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} V norm(V a){return a/sqrtf(max(1e-16f,dot(a,a)));} V mix(V a,V b,float t){return a*(1-t)+b*t;} float sat(float t){return clamp(t,0.f,1.f);} float smooth(float a,float b,float x){float f=sat((x-a)/(b-a));return f*f*(3-2*f);} V reflect(V d,V n){return d-n*(2*dot(d,n));}
V minv(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};} V maxv(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
uint32_t hash32(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
float randf(uint32_t &s){s=hash32(s+0x9e3779b9u);return (s>>8)*(1.f/16777216.f);}
float lattice(int x,int y,int z){return (hash32(uint32_t(x)*73856093u^uint32_t(y)*19349663u^uint32_t(z)*83492791u)>>8)*(1.f/16777216.f);}
float noise(V p){int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z);float u=p.x-x,v=p.y-y,w=p.z-z;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);float r=0;for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++)r+=lattice(x+a,y+b,z+c)*(a?u:1-u)*(b?v:1-v)*(c?w:1-w);return r;}
float fbm(V p,int oct=4){float a=.5f,r=0;for(int i=0;i<oct;i++){r+=a*noise(p);p=p*2.07f+V(17.1,5.3,9.7);a*=.5f;}return r;}
struct Ray{V o,d;}; struct B{V lo={INF,INF,INF},hi={-INF,-INF,-INF};void add(V p){lo=minv(lo,p);hi=maxv(hi,p);}void add(B b){add(b.lo);add(b.hi);} bool hit(Ray r,float top)const{float low=.0001;for(int i=0;i<3;i++){float d=r.d[i],o=r.o[i];if(abs(d)<1e-12){if(o<lo[i]||o>hi[i])return false;continue;}float a=(lo[i]-o)/d,b=(hi[i]-o)/d;if(a>b)swap(a,b);low=max(a,low);top=min(top,b);if(top<low)return false;}return true;}};
struct Mat{V color;float rough,metal,emission;int kind;}; // generic, terrain, timber, foliage, water, roof, glass, rock, snow
struct Motion{int type=0;V origin;float amp=0,freq=0,phase=0;};
struct Prim{V a,b,c,na,nb,nc;int material=0,motion=0,type=0;float rad=0;B box;};
struct Node{B b;int l=-1,r=-1,start=0,num=0;};
struct Hit{float t=INF;V n,p;int m=-1;};
struct Cam{float time;V pos,target;float fov;};
vector<Mat> mats;vector<Motion> motions(1);vector<Prim> prims;vector<int> ids;vector<Node> nodes;vector<Cam> cams;
V sun=norm(V(-.60,.43,-.64)),sunColor={3.05,2.50,1.85};float haze=.009,waterLevel=0;V fog={.51,.66,.76};float skyScale=1; int waterMat=-1; bool underwater=false;
V transform(V p,int mi,float t){if(mi==0)return p;auto m=motions[mi];float a=m.amp*sinf(t*m.freq+m.phase);if(m.type==1){float h=max(0.f,p.y-m.origin.y);return p+V(a*h,.0f,a*.45f*h);}if(m.type==2)return p+V(.15f*a,.65f*a,.25f*a);if(m.type==3)return p+m.origin*a;if(m.type==4){V q=p-m.origin;float c=cosf(a),s=sinf(a);return m.origin+V(q.x*c-q.z*s,q.y,q.x*s+q.z*c);}
if(m.type==6){V q=p-m.origin;float pulse=sinf(t*m.freq+m.phase);float d=max(0.f,-q.y);float radius=1+abs(m.amp)*.15f*pulse;return m.origin+V(q.x*radius+.18f*m.amp*d*sinf(t*m.freq-d*1.65f+m.phase),q.y+.45f*m.amp*pulse,q.z*radius+.14f*m.amp*d*cosf(t*m.freq-d*1.5f));}return p;}
int build(int s,int e){int k=nodes.size();nodes.push_back({});B b,cent;for(int i=s;i<e;i++){auto p=prims[ids[i]].box;b.add(p);cent.add((p.lo+p.hi)*.5f);}nodes[k].b=b;if(e-s<=6){nodes[k].start=s;nodes[k].num=e-s;return k;}V sz=cent.hi-cent.lo;int ax=sz.y>sz.x?1:0;if(sz.z>sz[ax])ax=2;int mid=(s+e)/2;nth_element(ids.begin()+s,ids.begin()+mid,ids.begin()+e,[ax](int i,int j){auto a=prims[i].box,b=prims[j].box;return a.lo[ax]+a.hi[ax]<b.lo[ax]+b.hi[ax];});int l=build(s,mid),r=build(mid,e);nodes[k].l=l;nodes[k].r=r;return k;}
void addPrim(Prim p){p.box.add(p.a);if(p.type){p.box.add(p.a+V(p.rad,p.rad,p.rad));p.box.add(p.a-V(p.rad,p.rad,p.rad));}else{p.box.add(p.b);p.box.add(p.c);}float eps=.002; if(p.motion){auto m=motions[p.motion];if(m.type==3)eps+=abs(m.amp)*sqrtf(dot(m.origin,m.origin));else if(m.type==4){V a=p.box.lo-m.origin,b=p.box.hi-m.origin;eps+=2*max(sqrtf(dot(a,a)),sqrtf(dot(b,b)));}else if(m.type==6){V a=p.box.lo-m.origin,b=p.box.hi-m.origin;float d=max(0.f,-a.y),amp=abs(m.amp);V q(amp*(.15f*max(abs(a.x),abs(b.x))+.18f*d),amp*.45f,amp*(.15f*max(abs(a.z),abs(b.z))+.14f*d));p.box.lo=p.box.lo-q;p.box.hi=p.box.hi+q;}else eps+=abs(m.amp)*(m.type==1?max(0.f,p.box.hi.y-m.origin.y):1.f);}p.box.lo=p.box.lo-V(eps,eps,eps);p.box.hi=p.box.hi+V(eps,eps,eps);prims.push_back(p);}
bool intersectPrim(Prim const&p,Ray r,float time,Hit&h){V a=transform(p.a,p.motion,time);if(p.type){V oc=r.o-a;float bb=dot(oc,r.d),cc=dot(oc,oc)-p.rad*p.rad,ds=bb*bb-cc;if(ds<0)return false;float t=-bb-sqrtf(ds);if(t<.001)t=-bb+sqrtf(ds);if(t<.001||t>=h.t)return false;h.t=t;h.p=r.o+r.d*t;h.n=norm(h.p-a);h.m=p.material;return true;}V b=transform(p.b,p.motion,time),c=transform(p.c,p.motion,time),e1=b-a,e2=c-a,pv=cross(r.d,e2);float det=dot(e1,pv);if(abs(det)<1e-8)return false;float inv=1/det;V tv=r.o-a;float u=dot(tv,pv)*inv;if(u<0||u>1)return false;V q=cross(tv,e1);float v=dot(r.d,q)*inv;if(v<0||u+v>1)return false;float t=dot(e2,q)*inv;if(t<.001||t>=h.t)return false;h.t=t;h.p=r.o+r.d*t;h.n=norm(p.na*(1-u-v)+p.nb*u+p.nc*v);if(p.motion&&motions[p.motion].type==4){auto m=motions[p.motion];float a=m.amp*sinf(time*m.freq+m.phase),cc=cosf(a),ss=sinf(a);h.n=V(h.n.x*cc-h.n.z*ss,h.n.y,h.n.x*ss+h.n.z*cc);}if(dot(h.n,h.n)<.1)h.n=norm(cross(e1,e2));h.m=p.material;return true;}
bool trace(Ray r,float time,Hit&h,bool any=false,bool water=true){bool result=false;int stack[96],sp=0;if(!nodes.empty())stack[sp++]=0;while(sp){auto &n=nodes[stack[--sp]];if(!n.b.hit(r,h.t))continue;if(n.num){for(int i=n.start;i<n.start+n.num;i++)if(intersectPrim(prims[ids[i]],r,time,h)){result=true;if(any)return true;}}else{stack[sp++]=n.l;stack[sp++]=n.r;}}if(water&&waterMat>=0&&abs(r.d.y)>.00001){float t=(waterLevel-r.o.y)/r.d.y;if(t>.002&&t<h.t){V p=r.o+r.d*t;if(abs(p.x)<250&&abs(p.z)<250){h.t=t;h.p=p;h.n={0,1,0};h.m=waterMat;result=true;}}}return result;}
V sky(Ray r,float time){if(underwater){float h=sat(r.d.y*.9f+.35f);float w=powf(max(0.f,dot(r.d,sun)),14.f);return mix(V(.0015,.006,.018),V(.013,.095,.145),h*h)+V(.032,.14,.20)*w;}float y=max(0.f,r.d.y);V c=mix(V(.50,.64,.79),V(.025,.12,.32),powf(y,.48f))*skyScale;float s=max(0.f,dot(r.d,sun));c+=V(1,.69,.34)*(powf(s,14)*.55f+powf(s,140)*.7f+powf(s,2100)*35.f);if(r.d.y>.015){V q=r.d*(2.5f/(r.d.y+.25f));q.x+=time*.035f;float f=fbm(q*2.4f,5);float cloud=smooth(.48,.72,f)*smooth(.02,.2,y);V cl=mix(V(.31,.37,.48),V(.98,.84,.68),smooth(.48,.7,f));c=mix(c,cl,cloud*.88f);}return c;}
V localColor(Mat m,V p,V n){float f=fbm(p*2.f,3);V c=m.color;if(m.kind==1){float slope=1-abs(n.y);float rock=smooth(.22,.65,slope);float h=fbm(p*.32f,4);V soil=mix(V(.024,.046,.013),V(.13,.19,.041),smooth(.22,.68,h));V stone=mix(V(.08,.09,.09),V(.24,.23,.21),f);c=mix(soil,stone,rock);float snow=smooth(18,29,p.y+(h-.45)*7)*smooth(.25,.8,abs(n.y));c=mix(c,V(.68,.73,.78),snow);c=c*(.58f+.72f*fbm(p*8,4));}
else if(m.kind==2){float grain=fbm(V(p.x*19,p.y*8,p.z*29),4);c=c*(.44f+grain*1.12f);}
else if(m.kind==3){c=c*(.35f+1.2f*fbm(p*13,4));}
else if(m.kind==5){c=c*(.75f+.45f*f);}
else if(m.kind==7){c=c*(.57f+.8f*f);}
return c;}
V volume(Ray r,float distance,float t){
    if(!underwater)return V();float integral=0.f;float L=min(distance,55.f);
    for(int i=0;i<6;i++){float d=(i+.5f)*L/6;V p=r.o+r.d*d;
      float a=p.x-p.y*sun.x/max(.1f,sun.y),b=p.z-p.y*sun.z/max(.1f,sun.y);
      float beam=powf(sat((.58f+.42f*sinf(a*1.42f+b*.22f+t*.27f))* (.64f+.36f*cosf(b*.71f-a*.12f))),8.f);
      integral+=beam*expf(-d*.055f)*expf(-max(0.f,4.f-p.y)*.039f)*L/6;
    }return V(.005,.028,.052)*integral;
}
V shade(Ray ray,float time,uint32_t &rng,int depth=0){Hit h;if(!trace(ray,time,h))return sky(ray,time)+(depth==0?volume(ray,55,time):V());Mat m=mats[h.m];V p=h.p,n=h.n;if(dot(n,ray.d)>0)n=-n;V c=localColor(m,p,n);V out;
if(m.kind==1||m.kind==2||m.kind==3||m.kind==7){float scale=m.kind==3?22.f:(m.kind==2?18.f:8.f);V q=p*scale;float b=fbm(q,3);V g=V(fbm(q+V(.13,0,0),3)-b,fbm(q+V(0,.13,0),3)-b,fbm(q+V(0,0,.13),3)-b);n=norm(n-g*(m.kind==3?1.5f:1.15f));}
if(m.kind==4){float a=p.x*.9f+p.z*.53f-time*1.35f,b=p.z*2.6f-p.x*.32f+time*1.65f,d=p.x*4.7f+p.z*3.4f-time*2.2f;V wn=norm(V(.012f*cosf(a)+.009f*cosf(d),1,.018f*cosf(b)+.009f*sinf(d)+.009f*cosf(a)));if(dot(wn,ray.d)>0)wn=-wn;float F=.035f+.965f*powf(1-sat(-dot(ray.d,wn)),5);Ray rr={p+V(0,.004,0),norm(reflect(ray.d,wn))};V ref=depth<1?shade(rr,time,rng,depth+1):sky(rr,time);float sparkle=powf(max(0.f,dot(rr.d,sun)),440)*4.5f;out=mix(m.color*(.60f+.35f*fbm(p*.8f,3)),ref,F)+sunColor*sparkle*.12f;}
else if(m.kind==9){
    float fres=powf(1-sat(-dot(n,ray.d)),3);
    V behind=depth<2?shade({p+ray.d*.012f,ray.d},time,rng,depth+1):sky(ray,time);
    float fil=fbm(p*8,3);
    out=behind*V(.70f,.86f,.91f)*(1-fres*.65f)+c*(.065f+m.emission*(.10f+fres*2.4f+fil*.43f))+V(.16,.35,.43)*(fres*fres*.75f);
}
else{float ndl=max(0.f,dot(n,sun));V j=norm(sun+V((randf(rng)-.5f)*.022f,(randf(rng)-.5f)*.022f,(randf(rng)-.5f)*.022f));Hit sh;bool shadow=ndl>0&&trace({p+n*.008f,j},time,sh,true,false);float vis=shadow?.035f:1.f;float ao=1.f;if(depth==0){V tang=norm(cross(n,abs(n.y)>.9f?V(1,0,0):V(0,1,0)));V bt=cross(n,tang);float u=randf(rng),v=randf(rng)*2*PI;V ad=norm(tang*(sqrtf(u)*cosf(v))+bt*(sqrtf(u)*sinf(v))+n*sqrtf(1-u));Hit ah;ah.t=2.2f;if(trace({p+n*.008f,ad},time,ah,true,false))ao=.38f;}
V ambient=mix(V(.043,.037,.030),V(.14,.20,.30),sat(n.y*.5f+.5f))*ao;
float spec=powf(max(0.f,dot(n,norm(sun-ray.d))),max(3.f,2.f/(m.rough*m.rough+.002f)))*(.035f+m.metal*.32f);
out=c*(ambient+sunColor*(ndl*vis*.50f)) + sunColor*(spec*vis) + c*m.emission;
if((m.metal>.2||m.kind==6)&&depth<1){V rd=norm(reflect(ray.d,n));float f=powf(1-sat(-dot(ray.d,n)),5);V reflected=shade({p+n*.009f,rd},time,rng,depth+1);out=mix(out,reflected,clamp(m.metal*.4f+f*.6f,0.f,.88f));}}
float trans=expf(-haze*h.t*(underwater?1.f:expf(-max(0.f,p.y)*.025f)));return mix(fog,out,trans)+(depth==0?volume(ray,h.t,time):V());}
Cam camera(float t){if(cams.size()==1||t<=cams.front().time)return cams.front();for(size_t i=1;i<cams.size();i++)if(t<=cams[i].time){auto a=cams[i-1],b=cams[i];float f=sat((t-a.time)/(b.time-a.time));f=f*f*(3-2*f);return {t,mix(a.pos,b.pos,f),mix(a.target,b.target,f),a.fov+(b.fov-a.fov)*f};}return cams.back();}
float tonemap(float x){x=max(0.f,x);return powf(sat((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f)),1/2.2f);}
int main(int argc,char**argv){if(argc!=7){cerr<<"scene.txt width height spp fps frames.txt\n";return 2;}ifstream f(argv[1]);if(!f)return 2;string k;while(f>>k){if(k=="mat"){Mat m;f>>m.color.x>>m.color.y>>m.color.z>>m.rough>>m.metal>>m.emission>>m.kind;mats.push_back(m);}else if(k=="motion"){Motion m;f>>m.type>>m.origin.x>>m.origin.y>>m.origin.z>>m.amp>>m.freq>>m.phase;motions.push_back(m);}else if(k=="tri"){Prim p;f>>p.material>>p.motion;for(V* v:{&p.a,&p.b,&p.c,&p.na,&p.nb,&p.nc})f>>v->x>>v->y>>v->z;addPrim(p);}else if(k=="sphere"){Prim p;p.type=1;f>>p.material>>p.motion>>p.a.x>>p.a.y>>p.a.z>>p.rad;addPrim(p);}else if(k=="camera"){Cam c;f>>c.time>>c.pos.x>>c.pos.y>>c.pos.z>>c.target.x>>c.target.y>>c.target.z>>c.fov;cams.push_back(c);}else if(k=="sun"){f>>sun.x>>sun.y>>sun.z>>sunColor.x>>sunColor.y>>sunColor.z;sun=norm(sun);}else if(k=="atmosphere"){f>>haze>>fog.x>>fog.y>>fog.z>>skyScale;}else if(k=="water"){f>>waterLevel>>waterMat;}else if(k=="medium"){int x;f>>x;underwater=x==1;}else{cerr<<"unknown "<<k<<"\n";return 3;}if(!f){cerr<<"malformed scene\n";return 3;}}
if(cams.empty()||mats.empty())return 3;ids.resize(prims.size());iota(ids.begin(),ids.end(),0);if(!ids.empty())build(0,ids.size());cerr<<"Native geometry: "<<prims.size()<<" primitives, "<<nodes.size()<<" BVH nodes\n";int W=stoi(argv[2]),H=stoi(argv[3]),spp=stoi(argv[4]);float fps=stof(argv[5]);ifstream jobs(argv[6]);int frame;string path;while(jobs>>frame>>quoted(path)){float time=frame/fps;Cam cam=camera(time);V forward=norm(cam.target-cam.pos),right=norm(cross(forward,V(0,1,0))),up=cross(right,forward);float scale=tanf(cam.fov*PI/360);vector<unsigned char> img(size_t(W)*H*3);atomic<int> row{0};auto work=[&](){int y;while((y=row.fetch_add(1))<H){for(int x=0;x<W;x++){V col;uint32_t rng=hash32(uint32_t(y*W+x)+134572u);for(int s=0;s<spp;s++){float ox=spp==1?.5f:randf(rng),oy=spp==1?.5f:randf(rng);V d=norm(forward+right*((2*(x+ox)/W-1)*scale*W/H)+up*((1-2*(y+oy)/H)*scale));col+=shade({cam.pos,d},time,rng);}col=col/float(spp);size_t i=(size_t(y)*W+x)*3;img[i]=lroundf(tonemap(col.x)*255);img[i+1]=lroundf(tonemap(col.y)*255);img[i+2]=lroundf(tonemap(col.z)*255);}}};vector<thread> ts;int count=max(1u,min(12u,thread::hardware_concurrency()));for(int i=0;i<count;i++)ts.emplace_back(work);for(auto &t:ts)t.join();ofstream o(path,ios::binary);o<<"P6\n"<<W<<" "<<H<<"\n255\n";o.write((char*)img.data(),img.size());if(!o)return 4;cerr<<"frame "<<frame<<" done\n";}return 0;}
