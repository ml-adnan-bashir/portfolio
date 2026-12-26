#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return{x*b.x,y*b.y,z*b.z};}
 V operator*(float b)const{return{x*b,y*b,z*b};}
 float dot(V b) const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return (*this)*(1/sqrtf(max(1e-18f,dot(*this))));}
};
// Embree 4 scalar ray layout for the Debian x86-64 runtime.
struct alignas(16) Ray{V org;float tn;V dir;float time,tf;unsigned mask,id,flags;};
struct alignas(16) Hit{Ray ray;V ng;float u,v;unsigned prim,geom,inst[8];};
struct Tri{V p[3],n[3],c;float kind;};
extern "C" {
void* rtcNewDevice(const char*);void* rtcNewScene(void*);void* rtcNewGeometry(void*,int);
void* rtcSetNewGeometryBuffer(void*,int,unsigned,int,size_t,size_t);
void rtcCommitGeometry(void*);unsigned rtcAttachGeometry(void*,void*);void rtcCommitScene(void*);
void rtcIntersect1(void*,Hit*,const void*);void rtcOccluded1(void*,Ray*,const void*);int rtcGetDeviceError(void*);
size_t WebPEncodeRGBA(const uint8_t*,int,int,int,float,uint8_t**);void WebPFree(void*);
}
static_assert(sizeof(Ray) == 48 && sizeof(Tri) == 88);
V one{1,1,1},up{0,0,1};
void *scene; vector<Tri> ts;
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float ramp(float x,float a,float b){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
struct Frame{
 V right,front,top,eye,light;
 V local(V d)const{return {right.dot(d),front.dot(d),d.z};}
 V world(V d)const{return right*d.x+front*d.y+up*d.z;}
 Frame(float a,float b):right{cosf(a),sinf(a),0},front{sinf(a),-cosf(a),0}{
    top=up*cosf(b)-front*sinf(b); eye=front*cosf(b)+up*sinf(b);light=world({-.55f,.45f,.86f}).unit();
 }
};
V env(V d,float w){
 float z=d.z;
 V c=V{.012f,.021f,.052f}+V{.28f,.34f,.45f}*sq(sat(z+.24f))+V{.22f,.22f,.24f}*ramp(-z,.07f,.62f);
 auto rect=[&](V l,float width,float height,float blur){
    l=l.unit(); V u=up.cross(l).unit(),v=l.cross(u); float t=d.dot(l);
    if(t<.15f)return 0.f;
    return ramp(width-fabsf(d.dot(u)/t),-blur,blur)*ramp(height-fabsf(d.dot(v)/t),-blur,blur);
 };
 c=c+V{4.2f,4.0f,3.8f}*rect({-.65f,.55f,1.1f},.52,.215,w);
 c=c+V{1.95f,2.2f,2.8f}*rect({.94f,.06f,.32f},.165,.92,w);
 c=c+V{1.75f,2.12f,2.6f}*rect({-.96f,-.55f,.16f},.16,.95,w);
 c=c+V{3.f,3.65f,4.6f}*rect({.22f,-1,.85f},.98,.18,w);
 c=c+V{.7f,.66f,.58f}*rect({-.06f,.74f,-.67f},.78,.09,w);
 return c;
}
bool trace(V o,V dir,Hit &h){
 h.ray={o,0.00012f,dir,0,100.f,~0u,0,0};h.geom=~0u;h.inst[0]=~0u;
 rtcIntersect1(scene,&h,nullptr);return h.geom!=~0u;
}
bool shadow(V o,V d,float limit){Ray r{o,.00012f,d,0,limit,~0u,0,0};rtcOccluded1(scene,&r,nullptr);return r.tf<0;}
V normal(Hit &h){
 Tri &t=ts[h.prim];V n=(t.n[0]*(1-h.u-h.v)+t.n[1]*h.u+t.n[2]*h.v).unit();
 return n.dot(h.ray.dir)>0?n*(-1):n;
}
float fract(float a){return a-floorf(a);}
V shade(Hit &h, const Frame &f,int samples,float shift){
 Tri &t=ts[h.prim];V n=normal(h), p=h.ray.org+h.ray.dir*h.ray.tf+n*.00032f;
 V axis=(fabsf(n.z)>.9f?V{0,1,0}:up).cross(n).unit(),axis2=n.cross(axis);
 float ao=0,sun=0;
 for(int j=0;j<samples;j++){
    float s=(j+.48f)/samples,ang=6.2831853f*fract(j*.61803399f+shift);
    float dx=sqrtf(s)*cosf(ang),dy=sqrtf(s)*sinf(ang);
    V d=axis*dx+axis2*dy+n*sqrtf(1-s);
    ao+=!shadow(p,d,.43f);
    V l=f.light+f.right*(dx*.52f)+f.top*(dy*.52f);
    if(n.dot(l)>0&&!shadow(p,l,3))sun+=n.dot(l);
 }
 ao/=samples;sun/=samples;
 V ln=f.local(n);
 float fres=powf(1-sat(n.dot(f.eye)),4.f);
 V r=(n*(2*n.dot(f.eye))-f.eye).unit();
 int k=t.kind; bool metal=k>0&&k<6;
 float b=k==6?.55f:k==2?.056f:k==3?.19f:k==5?.22f:k==1?.124f:.077f;
 V refl=env(f.local(r),b);
 Hit hh;
 if(trace(p,r,hh)){
    Tri &other=ts[hh.prim];V n2=normal(hh);
    V col=other.c*(.33f+.55f*sat(n2.dot(f.light))+.16f*n2.z)+one*.017f;
    if(metal)col=col+env(f.local(r-n2*(2*r.dot(n2))),.26f)*.16f;
    refl=col*.81f+refl*(metal?.09f:.02f);
 }
 float occ=(.13f+.87f*ao);
 V light=(V{.105f,.116f,.142f}+V{.20f,.219f,.24f}*n.z+V{.113f,.107f,.10f}*sat(-n.z)*1.67f+V{.16f,.21f,.31f}*sat(ln.dot({.84f,.3f,.25f})))*occ+V{1.04f,.99f,.92f}*sun;
 float height=sat(.58f+.49f*p.z+.13f*p.x);
 V col=t.c*light*(.76f+.34f*height);
 col=col+V{.085f,.11f,.15f}*(.5f+.5f*ln.z)*sq(1-sat(n.dot(f.eye)))*occ;
 if(metal){
    float m=k==5?.58f:k==3?.74f:k==2?.98f:.87f;
    col=col*(1.f-m*.79f)+(t.c*(1-fres)+one*fres)*refl*(m*(.58f+.42f*ao));
 }else{
    col=col*(1.f-.4f*fres)+refl*((k==6?.016f:.088f)+.66f*fres)*occ;
    float l=sat(f.local(r).dot(V{-.65f,.52f,1.1f}.unit()));
    if(k!=6)col=col+one*(powf(l,149)*.78f*occ);
 }
 return col;
}
unsigned char channel(float x){
 x=max(0.f,x);if(x>.74f)x=.74f+.26f*(1-expf(-3.846f*(x-.74f)));
 return (unsigned char)(255*sat(1.055f*powf(x,1/2.4f)-.055f)+.5f);
}
int main(int argc,char **argv){
 if(argc<9) return 1;
 int id=atoi(argv[1]),S=atoi(argv[2]),N=atoi(argv[3]),AA=atoi(argv[4]),samples=atoi(argv[5]);float start=atof(argv[6]),pitch=atof(argv[7]);
 string dir=argv[8];float quality=argc>9?atof(argv[9]):92;
 ifstream in("meshes/"+to_string(id)+".bin",ios::binary|ios::ate);if(!in)return 1;
 if(in.tellg()<=0 || in.tellg()%sizeof(Tri))return 1;
 ts.resize(in.tellg()/sizeof(Tri));in.seekg(0);in.read((char*)ts.data(),ts.size()*sizeof(Tri));
 V lo=one*10000,hi=lo*(-1);
 for(auto &t:ts)for(auto p:t.p){lo={min(p.x,lo.x),min(p.y,lo.y),min(p.z,lo.z)};hi={max(p.x,hi.x),max(p.y,hi.y),max(p.z,hi.z)};}
 V center=(lo+hi)*.5f;
 float radius=0,vertical=0;
 for(auto &t:ts)for(auto &p:t.p){p=p-center;radius=max(radius,hypotf(p.x,p.y));vertical=max(vertical,abs(p.z)*cosf(pitch*M_PI/180)+hypotf(p.x,p.y)*sinf(pitch*M_PI/180));}
 float scale=.936f/max(radius,vertical);
 for(auto &t:ts){for(auto &p:t.p)p=p*scale;t.c={powf(t.c.x,2.2),powf(t.c.y,2.2),powf(t.c.z,2.2)};}
 auto dev=rtcNewDevice("threads=4");scene=rtcNewScene(dev);auto g=rtcNewGeometry(dev,0);
 auto pos=(V*)rtcSetNewGeometryBuffer(g,1,0,0x9003,sizeof(V),ts.size()*3);
 auto idx=(unsigned*)rtcSetNewGeometryBuffer(g,0,0,0x5003,12,ts.size());
 if(!pos||!idx){cerr<<"Error "<<rtcGetDeviceError(dev)<<endl;return 2;}
 for(int i=0;i<ts.size()*3;i++){pos[i]=ts[i/3].p[i%3];idx[i]=i;}
 rtcCommitGeometry(g);rtcAttachGeometry(scene,g);rtcCommitScene(scene);
 double t0=omp_get_wtime();
 #pragma omp parallel for schedule(dynamic)
 for(int j=0;j<N;j++){
    float t=float(j)/N;float yaw=start*M_PI/180.f+(N>4?t*2*M_PI-.76f*(sin(t*2*M_PI+.32f)-sin(.32f)):t*2*M_PI);
    Frame f(yaw,pitch*M_PI/180.f);
    vector<unsigned char> img(S*S*4);
    for(int y=0;y<S;y++)for(int x=0;x<S;x++){
       int hits=0;V sum{};
       for(int a=0;a<AA;a++)for(int b=0;b<AA;b++){
          float u=((x+(a+.5f)/AA)/S-.5f)*2,v=(.5f-(y+(b+.5f)/AA)/S)*2;
          V orig=f.right*u+f.top*v+f.eye*4;
          Hit h;
          if(trace(orig,f.eye*(-1),h)){
             hits++;float sh=fract(.754877666f*(x*AA+a)+.569840296f*(y*AA+b));
             sum=sum+shade(h,f,samples,sh);
          }
       }
       int off=(y*S+x)*4;
       if(hits){V c=sum*(1.f/hits);img[off]=channel(c.x);img[off+1]=channel(c.y);img[off+2]=channel(c.z);img[off+3]=roundf(255.f*hits/(AA*AA));}
    }
    uint8_t *encoded=nullptr;size_t size=WebPEncodeRGBA(img.data(),S,S,S*4,quality,&encoded);
    if(!size)abort();
    char name[256];snprintf(name,sizeof(name),"%s/%02d_%03d.webp",dir.c_str(),id,j);ofstream out(name,ios::binary);out.write((char*)encoded,size);WebPFree(encoded);
 }
 cerr<<"Rendered "<<id<<" ("<<N<<") in "<<omp_get_wtime()-t0<<"s"<<endl;
}
