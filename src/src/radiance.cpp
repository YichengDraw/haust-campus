// CPU light transport for the offline browser build. Embree 4 C ABI.
// Distances in metres. Each texel stores short-range visibility, daylight and upper-hemisphere visibility.
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <omp.h>
using u32=uint32_t;
struct V3{float x,y,z;};
struct alignas(16) Ray{
 V3 p;float lo;
 V3 d;float time;
 float max;u32 mask,id,flags;
 V3 n;float u,v;u32 prim,geom,inst;
 u32 reserve[32];
};
extern "C"{
void* rtcNewDevice(const char*);
void rtcReleaseDevice(void*);
int rtcGetDeviceError(void*);
void* rtcNewScene(void*);
void* rtcNewGeometry(void*,int);
void* rtcSetNewGeometryBuffer(void*,int,unsigned,int,size_t,size_t);
void rtcCommitGeometry(void*);
void rtcReleaseGeometry(void*);
unsigned rtcAttachGeometry(void*,void*);
void rtcCommitScene(void*);
void rtcReleaseScene(void*);
void rtcIntersect1(void*,Ray*,void*);
}
inline V3 operator+(V3 a,V3 b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline V3 operator-(V3 a,V3 b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V3 operator*(V3 a,float x){return {a.x*x,a.y*x,a.z*x};}
inline V3 cross(V3 a,V3 b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 normal(V3 a){return a*(1.0f/sqrtf(std::max(1.e-12f,dot(a,a))));}
inline float sat(float a){return std::min(1.f,std::max(0.f,a));}
inline u32 hash32(u32 x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
inline float rand01(u32 x){return hash32(x)*2.32830643e-10f;}
inline void basis(V3 n,V3& a,V3& b){
 a=normal(fabs(n.z)>.82?V3{n.z,0.f,-n.x}:V3{-n.y,n.x,0.f});b=cross(n,a);
}
inline V3 vectorCosine(V3 n,V3 a,V3 b,float x,float y){
 float u=6.28318531f*y;float d=sqrtf(x);return a*(cosf(u)*d)+b*(sinf(u)*d)+n*sqrtf(1.f-x);
}
static void* dev=nullptr;
static void* scene=nullptr;
static int threads=12;
extern "C" int prepare(float *p,int nv,int *f,int nf,int nc){
 threads=nc;char args[48];snprintf(args,sizeof(args),"threads=%d",threads);
 dev=rtcNewDevice(args);
 if(!dev)return -100;
 scene=rtcNewScene(dev);
 void* mesh=rtcNewGeometry(dev,0);
 void* verts=rtcSetNewGeometryBuffer(mesh,1,0,0x9003,12,nv);
 void* tris=rtcSetNewGeometryBuffer(mesh,0,0,0x5003,12,nf);
 if(!verts||!tris)return rtcGetDeviceError(dev);
 memcpy(verts,p,nv*12ull);memcpy(tris,f,nf*12ull);
 rtcCommitGeometry(mesh);rtcAttachGeometry(scene,mesh);rtcReleaseGeometry(mesh);
 rtcCommitScene(scene);return rtcGetDeviceError(dev);
}
extern "C" void releaseScene(){
 if(scene)rtcReleaseScene(scene);if(dev)rtcReleaseDevice(dev);dev=scene=nullptr;
}
inline bool hit(Ray &r,V3 p,V3 d,float max=99.f){
 r.p=p;r.lo=.0015f;r.d=d;r.time=0.f;r.max=max;r.mask=~0u;r.id=0;r.flags=0;
 r.geom=r.inst=~0u;rtcIntersect1(scene,&r,nullptr);return r.geom!=~0u;
}
inline V3 light(V3 p,V3 n,u32 seed,int ns,int bounce){
 V3 a,b;basis(n,a,b);
 float angle=rand01(seed+149313u);
 float ao=0,sky=0,bulb=0;
 p=p+n*.0044f;
 Ray r;
 float fx=rand01(seed^0x1b83ccca);
 for(int j=0;j<ns;j++){
  V3 d=vectorCosine(n,a,b,(j+.1f+.8f*fx)/ns,angle+.618034f*j);
  bool h=hit(r,p,d);
  // A 30 cm contact scale with a soft tail beyond the first metre.
  float range=r.max;
  float op=h?.31f/(.31f+range):0;
  ao+=1.f-op;
  float up=std::max(0.f,d.z);
  bulb+=(1.f-op)*(.38f+.62f*up)*sat(.12f+range*.87f);
  if(!h)sky+=.65f+.35f*up;
  else if(bounce && range>.016f && range<42.f){
   V3 hnorm=normal(r.n);
   if(dot(hnorm,d)>0)hnorm=hnorm*(-1.f);
   V3 x,y;basis(hnorm,x,y);
   V3 hp=p+d*range+hnorm*.0044f;
   u32 q=seed*41106593u+j*7741u;
   V3 refl=vectorCosine(hnorm,x,y,rand01(q),rand01(q+79));
   if(refl.z>0.f && !hit(r,hp,refl))sky+=.38f*(.64f+.36f*std::max(0.f,refl.z));
  }
 }
 return {sat(ao/ns),sqrtf(sat(sky/ns)),sat(1.37f*bulb/ns)};
}
inline void push(uint8_t* dst,V3 v){
 dst[0]=(uint8_t)(255.f*v.x+.5f);dst[1]=(uint8_t)(255.f*v.y+.5f);dst[2]=(uint8_t)(255.f*v.z+.5f);
}
extern "C" void points(V3* p,V3* n,uint8_t* out,int count,int ns,int bounce){
 #pragma omp parallel for num_threads(threads) schedule(dynamic,256)
 for(int i=0;i<count;i++){
  V3 w=n[i];
  if(dot(w,w)<.1)w={0,0,1};
  push(out+3*i,light(p[i],w,i,ns,bounce));
 }
}
struct Patch{
 V3 p,u,v,n;
 int x,y,w,h;
};
extern "C" void fillCharts(Patch* patches,int count,uint8_t* dst,int size,int ns,int bounce){
 #pragma omp parallel for num_threads(threads) schedule(dynamic,1)
 for(int k=0;k<count;k++){
  auto c=patches[k];V3 n=c.n;
  for(int j=0;j<c.h;j++)for(int i=0;i<c.w;i++){
   const float u=(i+.5f)/c.w,v=(j+.5f)/c.h;
   int offset=(c.y+j)*size+c.x+i;
   V3 p=c.p+c.u*u+c.v*v;
   push(dst+3ll*offset,light(p,n,hash32(offset),ns,bounce));
  }
 }
}
extern "C" void cleanCharts(Patch* patches,int count,uint8_t* source,uint8_t* out,int size,int pad){
 #pragma omp parallel for num_threads(threads) schedule(dynamic,4)
 for(int k=0;k<count;k++){
  auto c=patches[k];int w=c.w,h=c.h;
  for(int j=-pad;j<h+pad;j++)for(int i=-pad;i<w+pad;i++){
   int x=std::clamp(i,0,w-1),y=std::clamp(j,0,h-1);
   int off=(c.y+y)*size+c.x+x;
   uint8_t* center=source+off*3;
   V3 sum{};float weight=0.f;
   for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){
    if(x+a<0||x+a>=w||y+b<0||y+b>=h)continue;
    uint8_t* q=center+3*(b*size+a);
    float d=fabs(q[0]-center[0])*.02f+fabs(q[1]-center[1])*.003f;
    float u=1.f/(1.f+.52f*(a*a+b*b)+d*d);
    sum=sum+V3{float(q[0]),float(q[1]),float(q[2])}*u;weight+=u;
   }
   push(out+3ll*((c.y+j)*size+c.x+i),sum*(1.f/(weight*255.f)));
  }
 }
}
