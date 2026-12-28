// Local incompressible free surface simulator. SI units. One instance per fixture.
// MAC staggered grid in sparse 4x4x4 bricks. The time-slab transfer follows
// Braun et al., ACM TOG 45(4), 2026, eqs. 11,14–19 and algorithm 1. This is
// an independent implementation. Boundary, emission, volume and capillary
// treatment below are specific to these small ceramic basins and vessels.
#ifdef __wasm__
#define API extern "C" __attribute__((visibility("default")))
#else
#define API extern "C"
#endif
#ifndef REST
#define REST 1.f
#define STIFF .23f
#define ADV 1.f
#endif
#ifndef CAP
#define CAP 32768
#endif
#ifndef SLOTS
#define SLOTS 83200
#endif
using U=unsigned;
struct V{
 float x,y,z;
 float& operator[](int i){return i==0?x:i==1?y:z;}
 float operator[](int i)const{return i==0?x:i==1?y:z;}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return {x*s,y*s,z*s};}
 V &operator+=(V b){x+=b.x;y+=b.y;z+=b.z;return *this;}
 V &operator-=(V b){x-=b.x;y-=b.y;z-=b.z;return *this;}
};
inline float minv(float a,float b){return __builtin_fminf(a,b);}
inline float maxv(float a,float b){return __builtin_fmaxf(a,b);}
inline float clamp(float a,float b,float c){return minv(c,maxv(a,b));}
inline float sq(float x){return x*x;}
inline float norm2(V v){return v.x*v.x+v.y*v.y+v.z*v.z;}
inline float dot(V v,V w){return v.x*w.x+v.y*w.y+v.z*w.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float root(float a){return __builtin_sqrtf(a);}
inline V unit(V a){return a*(1.f/root(norm2(a)+1e-16f));}
inline float len(V a){return root(norm2(a));}
inline float absf(float a){return __builtin_fabsf(a);}
inline int floori(float x){int i=int(x);return i-(i>x);}
inline float smooth(float x){return x*x*(3-2*x);}
inline float ker(float x){float g=maxv(0.f,1.f-x*x);return g*g*g;}
static constexpr float PI=3.14159265358979f,G=9.80665f;
static U seed=1;
inline float random01(){seed=seed*1664525u+1013904223u;return float(seed>>8)*(1.f/16777216.f);}
inline float shake(){return random01()-.5f;}
struct Particle{V pos,vel;float time;int vessel;float gamma;};
struct Cell{
 int xyz[3], nb[6]; // x+, x-, y+, y-, z+, z-
 V sum,weight,vel,old,beta,normal;
 float fraction,smooth,diag,pressure,rhs,div,cap;
 float pcg_r,pcg_q,pcg_v,pcg_z;
 int wall; // solid wall, moving vessel or free
};
static constexpr int MAXB=SLOTS/4+768;
#ifdef HIRES
static constexpr int BITS=8;
#else
static constexpr int BITS=7;
#endif
static constexpr int STRIDE=1<<BITS,MASK=STRIDE-1;
static int brick[STRIDE*STRIDE*STRIDE],keys[MAXB],ids[MAXB][64],used=0,ncell=0;
static Cell cells[SLOTS+3];
static int active[SLOTS+2],total=0;
static Particle part[CAP];
static V output[CAP],speeds[CAP];
static int np=0;
static float h,inv,vol,pmin,tPrev,surface,nu,blend;
static float radius,rate,density=998.2f;
static V breeze;
static float airDensity=1.204f,ground=-1.f;
static int sentAway=0,completed=0;

static int takeMask[CAP];
API int* getMask(){return takeMask;}
API void environment(float _density,float u,float v,float w,float rho_air,float floor){
 density=_density;breeze={u,v,w};airDensity=rho_air;ground=floor;
}
static V src;
static int shape,timing=1,iterLimit=20,solveIterations;
static const int dir[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
static int clipped=0,drained=0,spill=0,emitted=0,caught=0,saturated=0;
static float carry=0,clockT=0,aeroTemp=20.f,worst=0,errIn,errOut,maxCFL;
static V ang={1,0,0},transfer;
struct Bowl {float x,y,z;};
static Bowl bowl;
struct Cup{ V a,axis,du,w;float r,r0,height;int enabled; };
static Cup cup;
static V blocker,blockV;
static float br=-1;
static float stats[32];
// One-way boundary exchange with the shallow receiving sheet. A moving cup
// has no source, so a batch of outgoing particles cannot exceed CAP.
#ifdef __wasm__
static V contacts[2*CAP];
static int depositCount=0;
API V* wetData(){return contacts;}
API int wetTake(){int n=depositCount;depositCount=0;return n;}
#endif
API V* getP(){return output;}
API V* getV(){return speeds;}
API float* metrics(){return stats;}
API int sizeNow(){return np;}
API int sizeCap(){return CAP;}
API void contact(float x,float y,float z,float nx,float ny,float nz,float radiusTop,float radiusBottom,float height,
                 float u,float v,float w,float rx,float ry,float rz){
 cup={ {x,y,z}, unit({nx,ny,nz}),{u,v,w},{rx,ry,rz},radiusTop,radiusBottom,height,radiusTop>0.f};
}
API void obstacle(float x,float y,float z,float r,float vx,float vy,float vz){
 blocker={x,y,z};br=r;blockV={vx,vy,vz};
}
API void config(int kind,float dx,float tension,float viscKinematic,float pic,int steps,int jitter,U sequence){
 shape=kind;h=dx;inv=1/h;vol=h*h*h*.125f;pmin=.325f*h;surface=tension;nu=viscKinematic;
 blend=pic;iterLimit=steps;timing=jitter;seed=sequence;
 bowl=kind==1?Bowl{.192f,.1645f,.145f}:kind==2?Bowl{.229f,.165f,.133f}:kind==3?Bowl{.345f,.203f,.043f}:Bowl{.3f,.1195f,.001f};
 #ifdef __wasm__
 depositCount=0;
#endif
 np=0;rate=0;carry=clockT=worst=0;clipped=spill=drained=emitted=caught=saturated=0;
 tPrev=.004166667f;sentAway=completed=0;environment(998.2f,0,0,0,1.204f,-1.f);cup.enabled=0;br=-1.f;ang={1,0,0};transfer={};
}
API void nozzle(float x,float y,float z,float rad,float m3s,float temp){
 src={x,y,z};radius=rad;rate=m3s;aeroTemp=temp;
}
API int insert(float x,float y,float z,float vx,float vy,float vz){
 if(np>=CAP)return -1;
 part[np++]={{x,y,z},{vx,vy,vz},0,0};emitted++;return np;
}
// Spawn at the exact continuous release time within a completed pressure step.
// Avoid advancing a newborn droplet by a second, spurious full step.
inline void inject(float dt){
 if(rate<=1e-12f)return;
 const float sp=rate/(PI*radius*radius);
 float request=dt*rate/vol;
 carry+=request;
 int budget=int(carry);
 carry-=budget;
 // The golden-angle disk and continuous injection ages avoid periodic rings.
 for(int j=0;j<budget;j++){
  if(np>=CAP){saturated+=budget-j;break;}
  float age=dt*(carry+float(j))/request;
  // Low discrepancy release coordinates remove the clusters from drawing
  // independent radii at the inlet. Disk area is proportional to radius^2.
  #ifdef HIRES
  float sample=float((U(emitted)*3242174889u)>>8)*(1.f/16777216.f);
  float rr=radius*root(clamp(sample+.002f*shake(),.0001f,1.f));
  #else
  float rr=radius*root(random01());
  #endif
  ang={-.737368878f*ang.x-.675490294f*ang.y,.675490294f*ang.x-.737368878f*ang.y,0};
  if(!(emitted&255))ang=unit(ang);
  V pos=src+ang*rr;
  float speed=sp*(1.f+.038f*shake()+.045f*(.5f-sq(rr/radius)));
  pos.z-=(speed+.5f*G*age)*age;
  V vel={.019f*shake(),.019f*shake(),-speed-G*age};
  part[np++]={pos,vel,0,0};emitted++;
 }
}
inline U slotOf(int x,int y,int z){
 return U((x>>2)&MASK)+(U((y>>2)&MASK)<<BITS)+(U((z>>2)&MASK)<<(2*BITS));
}
inline int &lookup(int x,int y,int z){
 U slot=slotOf(x,y,z);
 int b=brick[slot];
 if(!b){
  if(used>=MAXB-2){clipped=1;return ids[0][0];}
  b=++used;
  keys[b]=int(slot);brick[slot]=b;
  for(int j=0;j<64;j++)ids[b][j]=0;
 }
 return ids[b][(x&3)+((y&3)<<2)+((z&3)<<4)];
}
inline int find(int x,int y,int z){
 const int b=brick[slotOf(x,y,z)];
 return b?ids[b][(x&3)+((y&3)<<2)+((z&3)<<4)]:0;
}
inline int allocate(int x,int y,int z){
 int &i=lookup(x,y,z);
 if(!i){
  if(ncell>=SLOTS-1){clipped=1;return 0;}
  i=++ncell;
  Cell &c=cells[i];
  c.xyz[0]=x;c.xyz[1]=y;c.xyz[2]=z;
  c.sum=c.weight=c.vel=c.old=c.normal=c.beta={};
  c.fraction=c.smooth=c.diag=c.pressure=c.cap=c.div=c.rhs=0;
  c.wall=0;c.pcg_v=0;
 }
 return i;
}
struct Weights {
 int origin[3];
 float W[3][3],F[3][3];
 // Each face uses only the two nonzero basis functions of each dimension.
 int loose[3];
 Weights(V pos){
  for(int d=0;d<3;d++){
   float q=pos[d]*inv;
   int b=floori(q);q-=b;
   int start=(q>=.5f)?1:0;
   origin[d]=b-1;loose[d]=start;
   W[d][0]=ker(q+.5f);W[d][1]=ker(q-.5f);W[d][2]=ker(q-1.5f);
   F[d][0]=0.f;F[d][1]=ker(q);F[d][2]=ker(q-1.f);
  }
 }
};
inline void p2g(const Particle& p){
 Weights w(p.pos);
 // The support shrinks with CFL. Divide by the exact integral of Poly6
 // over the current sampling interval. Using the full-interval factor here
 // would under-estimate the volume by 7.71% for quiescent markers.
 const float g=p.gamma*p.gamma;
 const float integral=.421875f+g*(.046875f+g*(-.009375f-g/448.f));
 float timeWeight=timing?ker(clamp(-p.time/tPrev,-.5f,.5f)-.5f)/integral:1.f;
 const float amp=.125f*1.308441162109375f*timeWeight;
 int x0=w.origin[0],y0=w.origin[1],z0=w.origin[2];
 for(int z=w.loose[2];z<3;z++)for(int y=w.loose[1];y<3;y++)for(int x=w.loose[0];x<3;x++){
  const float mx=w.W[0][x],my=w.W[1][y],mz=w.W[2][z],mxy=mx*my;
  V weight={w.F[0][x]*my*mz*amp,w.F[1][y]*mx*mz*amp,w.F[2][z]*mxy*amp};
  float density=mxy*mz*amp;
  if(density+weight.x+weight.y+weight.z<1e-10f)continue;
  Cell& c=cells[allocate(x0+x,y0+y,z0+z)];
  c.fraction+=density;c.weight+=weight;
  c.sum+={p.vel.x*weight.x,p.vel.y*weight.y,p.vel.z*weight.z};
 }
}
// Piecewise linear height through measured modelling rings, coordinates local to strainer.
inline float bed(V p,V& n){
 n={0,0,1};
 if(!shape)return 0;
 if(shape==5)return ground;
 const float x=absf(p.x),y=absf(p.y);
 if(shape==2){
  float d=root(x*x+y*y*1.81f+1.e-12f);
  if(d<.030f)return 0.f;
  float v,sl;
  if(d<.103f){sl=.151f;v=(d-.03f)*sl;}
  else if(d<.16f){sl=.4736842f;v=.011f+(d-.103f)*sl;}
  else if(d<.208f){sl=.97916666f;v=.038f+(d-.16f)*sl;}
  else if(d<.229f){sl=2.19f;v=.085f+(d-.208f)*sl;}
  else return .133f;
  n=unit({-sl*p.x/d,-sl*p.y*1.81f/d,1});return v;
 }
 if(shape==4)return -.92f;  // calibration flight in still air
 if(x>=bowl.x||y>=bowl.y)return bowl.z;
 float r=root(x*x+y*y+1e-12f),slope=(shape==3?.008f:.011f);
 if(r<.024f)return 0;
 n=unit({-slope*p.x/r,-slope*p.y/r,1});return (r-.024f)*slope;
}
inline bool drain(V p){
 if(shape>=4)return false;
 if(shape==0)return true;
 return (p.x*p.x+p.y*p.y)<sq(shape==3?.0305f:shape==1?.0255f:.021f);
}
inline V nodePoint(const Cell& c){
 return {(c.xyz[0]+.5f)*h,(c.xyz[1]+.5f)*h,(c.xyz[2]+.5f)*h};
}
inline V cupVel(V p){return cup.du+cross(cup.w,p-cup.a);}
inline V wallVel(int kind,V p){return kind==2?cupVel(p):kind==3?blockV:V{};}
inline int boundary(V p){
 if(cup.enabled){
  V d=p-cup.a;
  float z=dot(d,cup.axis);
  if(z>-.005f&&z<cup.height){
   float r=cup.r0+(cup.r-cup.r0)*maxv(z,0.f)/cup.height;
   float r2=norm2(d)-z*z;
   const float th=maxv(.0036f,h*.78f);
   if(r2<sq(r+th)&&(r2>sq(r)||z<-.0005f))return 2;
  }
 }
 if(br>0&&norm2(p-blocker)<br*br)return 3;
 if(shape==5)return p.z<ground?1:0;
 if(p.z>bowl.z+.005f||shape==4||drain(p))return 0;
 V n;return p.z<bed(p,n)?1:0;
}
inline void neighbors(int i){
 Cell &c=cells[i];int a=c.xyz[0],b=c.xyz[1],d=c.xyz[2];
 for(int k=0;k<6;k++)c.nb[k]=find(a+dir[k][0],b+dir[k][1],d+dir[k][2]);
}
static constexpr float MIN_W=1.e-6f;
inline void grid(float dt){
 for(int i=1;i<=used;i++)brick[keys[i]]=0;
 used=ncell=total=0;clipped=0;
 for(int i=0;i<np;i++)p2g(part[i]);
 for(int i=1;i<=ncell;i++){
  Cell& c=cells[i];
  c.wall=boundary(nodePoint(c));
  if(c.fraction>=.50f&&!c.wall)active[total++]=i;
 }
 for(int j=0;j<total;j++){
  Cell &c=cells[active[j]];
  for(int k=0;k<6;k++)allocate(c.xyz[0]+dir[k][0],c.xyz[1]+dir[k][1],c.xyz[2]+dir[k][2]);
 }
 for(int i=1;i<=ncell;i++){
  Cell &c=cells[i];neighbors(i);
  float f=minv(c.fraction,1.f)*2.0f;
  for(int k=0;k<6;k++)f+=minv(cells[c.nb[k]].fraction,1.f);
  c.smooth=f*.125f;
  for(int k=0;k<3;k++){
   if(c.weight[k]>=MIN_W)c.old[k]=c.sum[k]/c.weight[k];
   c.vel[k]=c.old[k]-(k==2?G*dt:0.f);
  }
 }
 // A smoothed continuum surface force, with surface tension adjusted for temperature.
 const float ratio=surface*dt*inv*inv/density;
 for(int i=1;i<=ncell;i++){
  Cell &c=cells[i];V grad;
  for(int k=0;k<3;k++)grad[k]=(cells[c.nb[2*k]].smooth-cells[c.nb[2*k+1]].smooth)*.5f;
  c.normal=grad*(1/root(norm2(grad)+.00064f));
 }
 for(int i=1;i<=ncell;i++){
  Cell &c=cells[i];V mp=nodePoint(c);
  if(!c.fraction)c.wall=boundary(mp);
  float curvature=0;
  for(int k=0;k<3;k++)
   curvature+=(cells[c.nb[2*k+1]].normal[k]-cells[c.nb[2*k]].normal[k])*.5f;
  c.cap=ratio*clamp(curvature,-1.42f,1.42f);
 }
 for(int i=1;i<=ncell;i++){
  Cell &c=cells[i];
  for(int k=0;k<3;k++){
   Cell &adj=cells[c.nb[2*k+1]];
   int w=c.wall?c.wall:adj.wall;
   if(w){
    V p=nodePoint(c);p[k]-=h*.5f;
    c.vel[k]=wallVel(w,p)[k];c.beta[k]=0.f;
   }else{
    c.beta[k]=1.f/clamp(c.weight[k],.081f,1.f);
    if(c.weight[k]>MIN_W){
     float du=0;
     for(int t=0;t<6;t++){
      Cell &v=cells[c.nb[t]];
      if(v.weight[k]>MIN_W)du+=v.old[k]-c.old[k];
     }
     c.vel[k]+=clamp(nu*dt*inv*inv,0.f,.113f)*du;
    }
    if(c.smooth<.985f&&adj.smooth<.985f){
     c.vel[k]+=clamp((c.cap+adj.cap)*.5f*(c.smooth-adj.smooth),-.06f,.06f);
    }
   }
  }
 }
}
inline float edge(Cell &c,int k){
 return k&1?c.beta[k/2]:cells[c.nb[k]].beta[k/2];
}
inline float divAt(Cell &c){
 return (cells[c.nb[0]].vel.x-c.vel.x)+(cells[c.nb[2]].vel.y-c.vel.y)+(cells[c.nb[4]].vel.z-c.vel.z);
}
inline void project(float dt){
 double rho=0,res0=0;
 for(int j=0;j<total;j++){
  Cell& c=cells[active[j]];
  float divergence=divAt(c);
  // Apply a local density-drift correction. Filter particle quadrature
  // noise only here, never smooth the projected velocity field in time.
  float rhoMean=4.f*c.fraction,weight=4.f;
  for(int k=0;k<6;k++){
   Cell& near=cells[c.nb[k]];
   if(!near.wall){rhoMean+=near.fraction;weight+=1.f;}
  }
  float expansion=clamp((rhoMean/weight-REST)*STIFF,0.f,.365f)*h/dt;
  c.div=divergence;c.rhs=-divergence+expansion;
  float diag=0;for(int k=0;k<6;k++)diag+=edge(c,k);
  c.diag=diag<.001f?0.f:1.f/diag;
  c.pcg_r=diag<.001f?0.f:c.rhs;c.pcg_v=c.pcg_z=c.pcg_r*c.diag;
  rho+=double(c.pcg_r)*c.pcg_z;
  res0+=double(c.pcg_r)*c.pcg_r;
 }
 errIn=total?float(root(float(res0/total))*inv):0.f;
 solveIterations=0;
 for(int n=0;n<iterLimit&&rho>1e-18;n++){
  double d=0;
  for(int j=0;j<total;j++){
   Cell &c=cells[active[j]];
   float s=0;
   for(int k=0;k<6;k++){Cell &b=cells[c.nb[k]];s+=edge(c,k)*(c.pcg_v-b.pcg_v);}
   c.pcg_q=s;d+=double(s)*c.pcg_v;
  }
  if(d<1e-18)break;
  const float a=float(rho/d);
  double next=0,res=0;
  for(int j=0;j<total;j++){
   Cell& c=cells[active[j]];
   c.pressure+=a*c.pcg_v;c.pcg_r-=a*c.pcg_q;c.pcg_z=c.pcg_r*c.diag;
   next+=double(c.pcg_z)*c.pcg_r;res+=double(c.pcg_r)*c.pcg_r;
  }
  solveIterations=n+1;
  if(res<.000004*res0)break;
  const float beta=float(next/rho);
  for(int j=0;j<total;j++){Cell& c=cells[active[j]];c.pcg_v=c.pcg_z+beta*c.pcg_v;}
  rho=next;
 }
 for(int i=1;i<=ncell;i++){
  Cell &c=cells[i];
  for(int k=0;k<3;k++)c.vel[k]+=c.beta[k]*(cells[c.nb[2*k+1]].pressure-c.pressure);
 }
 double e=0;
 for(int j=0;j<total;j++){
  Cell& c=cells[active[j]];float d=divAt(c)-c.rhs-c.div;e+=double(d)*d;
 }
 errOut=total?root(float(e/total))*inv:0.f;
}
inline V transferFields(const Particle &p,V& pic){
 Weights w(p.pos);
 V norm={},dif={};pic={};
 const int x0=w.origin[0],y0=w.origin[1],z0=w.origin[2];
 for(int z=w.loose[2];z<3;z++)for(int y=w.loose[1];y<3;y++)for(int x=w.loose[0];x<3;x++){
  const float mx=w.W[0][x],my=w.W[1][y],mz=w.W[2][z];
  V weight={w.F[0][x]*my*mz,w.F[1][y]*mx*mz,w.F[2][z]*mx*my};
  Cell &c=cells[find(x0+x,y0+y,z0+z)];
  for(int k=0;k<3;k++){
   if(c.weight[k]>MIN_W){
    pic[k]+=weight[k]*c.vel[k];dif[k]+=weight[k]*(c.vel[k]-c.old[k]);norm[k]+=weight[k];
   }
  }
 }
 for(int d=0;d<3;d++)if(norm[d]>1.e-8f){
  pic[d]/=norm[d];dif[d]/=norm[d];
 }else{pic[d]=p.vel[d]-(d==2?G*tPrev:0.f);dif[d]=pic[d]-p.vel[d];}
 return dif;
}
inline void slide(V& vel,V normal,V bound,float friction,float bounce){
 V dv=vel-bound;
 float vn=dot(dv,normal);
 if(vn<0.f){
  V along=dv-normal*vn;
  vel=bound+along*friction-normal*(bounce*vn);
 }
}
inline void obstacleHit(V& p,V& v){
 if(br<=0)return;
 V d=p-blocker;
 if(norm2(d)<sq(br+pmin)){
  V n=unit(d);p=blocker+n*(br+pmin);V old=v;
  slide(v,n,blockV,.93f,.13f);transfer+=(old-v)*(vol*density);
 }
}
inline void vesselHit(V& p,V& v,int& capture){
 if(!cup.enabled){capture=0;return;}
 V d=p-cup.a;float a=dot(d,cup.axis);
 if(a>cup.height+pmin){capture=0;return;}
 if(a<-.017f&&!capture)return;
 V rad=d-cup.axis*a;float r2=norm2(rad);
 if(r2>sq(cup.r+.012f)&&!capture)return;
 float r=root(r2+1.e-14f);
 float f=(cup.r-cup.r0)/cup.height;
 float rim=cup.r0+clamp(a,0,cup.height)*f;
 V n=rad*(1.f/r),before=v;
 if(!capture&&r<rim&&a>cup.height)return;
 if(!capture&&r<rim&&a>=0&&a<=cup.height)capture=1;
 if(capture){
  if(a<pmin){
   p+=cup.axis*(pmin-a);slide(v,cup.axis,cupVel(p),.957f,.026f);
  }
  if(r>rim-pmin){
   V nn=unit(cup.axis*f-n);p+=nn*(r-rim+pmin);
   slide(v,nn,cupVel(p),.968f,.035f);
  }
  if(a>cup.height){capture=0;}
 }else if(r<rim+pmin+.0026f&&a>-.004f-pmin){
  if(a>cup.height-pmin){
   p+=cup.axis*(cup.height+pmin-a);slide(v,cup.axis,cupVel(p),.95f,.074f);
  }else if(a<0&&r<rim){
   p-=cup.axis*(a+pmin+.004f);slide(v,cup.axis*(-1),cupVel(p),.963f,.03f);
  }else{
   V nn=unit(n-cup.axis*f);p+=nn*(rim+pmin+.0026f-r);
   slide(v,nn,cupVel(p),.97f,.039f);
  }
 }
 transfer+=(before-v)*(vol*density);
}
inline int collide(V &p,V& v,int& captured){
 obstacleHit(p,v);vesselHit(p,v,captured);
 if(captured)return 0;
 if(shape==4)return p.z<-.82f?2:0;
 if(shape==5){
  // Outgoing droplets from a held vessel. The free jet is terminated at the
  // local contact sheet; its outgoing volume is counted for the surface model.
  if(p.z<ground+pmin||len(p-cup.a)>2.12f)return 2;
  return 0;
 }
 if(drain(p)&&p.z<pmin){
  if(shape==0||p.z<0.f)return 1;
  if(p.z<pmin)v.z=minv(v.z,-.243f);
  return 0;
 }
 if(p.z<bowl.z+pmin&&shape!=2){
  for(int k=0;k<2;k++){
   float lim=(k?bowl.y:bowl.x)-pmin,dist=absf(p[k]);
   if(dist>=lim){
    if(dist-lim>.024f)return 2;
    V n={};n[k]=p[k]>0?-1.f:1.f;
    p[k]=-n[k]*lim;slide(v,n,{},.93f,.07f);
   }
  }
 }else if(shape==2&&(absf(p.x)>.268f||absf(p.y)>.204f))return 2;
 V normal;
 const float bottom=bed(p,normal);
 if(p.z<bottom+pmin){
  float e=(bottom+pmin-p.z)*normal.z;
  p+=normal*e;
  // Angular redirection of the incident jet at the stagnation patch.
  float s=dot(v,normal);
  if(s<-.42f&&sq(p.x-src.x)+sq(p.y-src.y)<sq(radius*2.2f)){
   V rad=unit({p.x-src.x,p.y-src.y,0});
   V tangent=rad-normal*dot(rad,normal);
   v+=tangent*((-.37f+.091f*shake())*s);
  }
  slide(v,normal,{},shape==2?.964f:.986f,.067f);
 }
 if(!drain(p)&&p.z<bottom+1.6f*pmin){
  float d=root(p.x*p.x+p.y*p.y+1e-9f);
  if(d<.056f){
   const float sink=(1-d/.056f)*.059f;
   v.x-=p.x/d*sink;v.y-=p.y/d*sink;
  }
 }
 if(absf(p.x)>bowl.x+.092f||absf(p.y)>bowl.y+.12f||p.z>.8f||p.z<-.24f)return 2;
 return 0;
}
inline void advect(float dt){
 caught=0;maxCFL=0;
 for(int i=0;i<np;){
  Particle& p=part[i];V pic;
  V d=transferFields(p,pic);
  V nextV=(p.vel+d)*(1.f-blend)+pic*blend;
  // Relative air flow. Surface cells expose drops, while submerged markers
  // and particles in a vessel are screened by the surrounding water.
  if(!p.vessel&&norm2(breeze)>.0001f){
   int j=find(floori(p.pos.x*inv),floori(p.pos.y*inv),floori(p.pos.z*inv));
   float exposed=clamp(1.f-1.18f*cells[j].smooth,0.f,1.f);
   V rel=breeze-nextV;
   float area=0.75f*airDensity*.47f/(density*maxv(.62035f*h,radius));
   nextV+=rel*minv(.21f,area*len(rel)*dt*exposed);
  }
  float v2=norm2(nextV);
  if(v2>64.f){nextV=nextV*(8/root(v2));clipped++;}
  const float speed=len(nextV);
  const float cfl=speed*dt*inv;maxCFL=maxv(maxCFL,cfl);
  float gamma=timing?smooth(minv(1,cfl)):0.f;
  p.gamma=gamma;float delta=dt*gamma*shake();
  float actual=clamp(dt+p.time-delta,0,2*dt);
  p.time+=dt-actual;
  // Small geometric substeps resolve moving-wall and opening crossings even when the
  // global pressure step spans several grid cells. Midpoint gravitational acceleration.
  V vc=nextV+(pic-nextV)*ADV;
  vc.z+=.5f*G*dt;
  int m=int(1+maxv(speed,len(cup.du))*actual*inv*2.42f);
  if(m>35)m=35;
  float step=actual/m;int status=0;
  for(int j=0;j<m;j++){
   p.pos+=vc*step;
   V old=nextV;
   status=collide(p.pos,nextV,p.vessel);
   if(status)break;
   vc+=nextV-old;
  }
  if(status){
   if(status==1)drained++;
   else{
    spill++;
#ifdef __wasm__
    if(shape==5&&depositCount<CAP){
     contacts[2*depositCount]=p.pos;
     contacts[2*depositCount+1]=nextV;
     depositCount++;
    }
#endif
   }
   part[i]=part[--np];continue;
  }
  p.vel=nextV;
  if(p.vessel)caught++;
  i++;
 }
 tPrev=dt;clockT+=dt;
}
API int advance(float dt){
 transfer={};
 if(np){grid(dt);project(dt);advect(dt);}else{tPrev=dt;clockT+=dt;caught=0;}
 inject(dt);worst=maxv(maxCFL,worst);
 return np;
}
API int snapshot(){
 float high=-9999.f,low=9999.f,top=-9999.f;V cm={};
 for(int i=0;i<np;i++){
  Particle &p=part[i];V x=p.pos+p.vel*p.time;
  if(p.vessel){
   V d=x-cup.a;
   float z=dot(d,cup.axis);V r=d-cup.axis*z;
   float radius=cup.r0+(cup.r-cup.r0)*clamp(z/cup.height,0,1);
   if(z<pmin)x+=cup.axis*(pmin-z);
   if(norm2(r)>sq(radius-pmin*.48f))x+=unit(r)*(radius-pmin*.48f-len(r));
   top=maxv(top,z);cm+=x;
  }
  output[i]=x;speeds[i]=p.vel;takeMask[i]=p.vessel;
  high=maxv(high,x.z);low=minv(low,x.z);
 }
 stats[0]=clockT;stats[1]=float(np);stats[2]=float(emitted);stats[3]=float(drained);stats[4]=float(spill);
 stats[5]=float(caught);stats[6]=float(ncell);stats[7]=float(total);stats[8]=float(solveIterations);
 stats[9]=errIn;stats[10]=errOut;stats[11]=maxCFL;stats[12]=worst;
 stats[13]=high;stats[14]=low;stats[15]=top;stats[16]=vol;stats[17]=float(clipped);stats[18]=float(saturated);
 stats[19]=transfer.x;stats[20]=transfer.y;stats[21]=transfer.z;
 stats[22]=cm.x/maxv(1.f,caught);stats[23]=cm.y/maxv(1.f,caught);stats[24]=cm.z/maxv(1.f,caught);
 stats[25]=carry;stats[26]=float(sentAway);
 stats[27]=float(completed);stats[28]=density;
 return np;
}
// Move captured particles to an independent moving domain without changing
// their mass or impulses. Transported arrays are in this solver's local frame.
API int take(){
 int n=0;
 for(int i=0;i<np;){
  const Particle p=part[i];
  if(!p.vessel){i++;continue;}
  output[n]=p.pos+p.vel*p.time;speeds[n++]=p.vel;
  part[i]=part[--np];
 }
 sentAway+=n;caught=0;
 return n;
}
API int put(int n){
 int used=0;
 for(int i=0;i<n&&np<CAP;i++){
   part[np++]={output[i],speeds[i],0,1};
   completed++;caught++;used++;
 }
 return used;
}
