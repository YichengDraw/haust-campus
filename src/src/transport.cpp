// Multi-source diffuse transport. Each sample stores unit sky, emitted lights,
// five collimated solar directions and the switchable part of the lighting.
// Linear radiance is never clamped to the display range in the solver.
#include "radiance.cpp"
#include <vector>
#include <array>
#include <string>
#include <utility>
#include <limits>
#include <cstring>
#include <atomic>
#include <cassert>
namespace transfer {
using std::vector;
constexpr int S=4096, AREA=S*S;
constexpr float PI=3.141592654f;
struct alignas(32) Spectrum {
 float v[24];
 void add(const Spectrum &s){
  #pragma omp simd
  for(int c=0;c<24;c++)v[c]+=s.v[c];
 }
 void illuminate(int band,V3 intensity){
  v[band]+=intensity.x;v[band+1]+=intensity.y;v[band+2]+=intensity.z;
 }
 float luminance(int band) const {
  return v[band]*.2126f+v[band+1]*.7152f+v[band+2]*.0722f;
 }
};
struct PackedVertex{
 int x,y,z,u,v;
 uint8_t nx,ny;
 uint16_t mat,lx,ly;
 uint32_t old;
 V3 coord()const{return {x/8192.f,y/8192.f,z/8192.f};}
 V3 norm()const{
  float x=nx/127.5f-1.f,y=ny/127.5f-1.f,z=1-fabsf(x)-fabsf(y);
  return normal({x-copysignf(fmaxf(-z,0.f),x),y-copysignf(fmaxf(-z,0.f),y),z});
 }
 int i()const{return int(lx*(S/65535.f)+.5f);}
 int j()const{return int(ly*(S/65535.f)+.5f);}
};
static_assert(sizeof(PackedVertex)==32);
struct Luminaire{
 V3 p,a,b,n,intensity;
 float range,point,sw;
};
struct Sample {V3 p,n;int mat;u32 ref;};
struct PatchMap{int start,w,h,i,j;};
struct ABC{u32 a,b,c;};
struct Target{u32 a,b,c;};
struct Tag{int m;float i,j;};
struct Draw{
 V3 p,r0,r1,r2;
 int offset,nv,ni,mode; // position and transformation. offset in 4-byte words
 V3 rot(V3 v)const{return r0*v.x+r1*v.y+r2*v.z;}
 V3 dir(V3 v)const{return normal(r0*(v.x/dot(r0,r0))+r1*(v.y/dot(r1,r1))+r2*(v.z/dot(r2,r2)));}
};
struct Domain{
 vector<Sample> points;
 vector<V3> vertices;
 vector<ABC> triangles;
 vector<u32> surface;
 vector<PatchMap> charts;
 vector<int> index;
 vector<int> vertex;
 vector<int> owners;
 vector<V3> rho;
 vector<Luminaire> lamps;
 vector<vector<int>> grid;
 vector<Tag> tags;
 int ntex=0,nv=0;
 V3 suns[5];
 // 4 metre light bins. Each emitter covers all intersecting bins.
 int cell(V3 p)const{
  int x=std::clamp(int((p.x+128.f)*.25f),0,63),y=std::clamp(int((p.y+96.f)*.25f),0,63);
  int z=std::clamp(int((p.z+1)*.25f),0,7);
  return (z*64+y)*64+x;
 }
 void initLights(Luminaire* l,int n){
  lamps.assign(l,l+n);
  grid.resize(8*64*64);
  for(int i=0;i<n;i++){
   auto& s=lamps[i];
   for(int k=0;k<8;k++)for(int j=0;j<64;j++)for(int h=0;h<64;h++){
    V3 p={4.f*h-126,4.f*j-94,4.f*k+1};
    V3 r=p-s.p;float extent=s.range+3.47f;
    if(dot(r,r)<extent*extent)grid[(k*64+j)*64+h].push_back(i);
   }
  }
 }
 void assemble(void *raw,Draw* draws,int count){
  points.reserve(13100000);vertices.reserve(10000000);triangles.reserve(7000000);surface.reserve(7000000);
  index.assign(AREA,-1);charts.reserve(32000);
  // Every face needs coordinates for interpolated lookups in the radiosity pass.
  for(int g=0;g<count;g++){
   Draw k=draws[g];
   PackedVertex *v=(PackedVertex*)((uint32_t*)raw+k.offset);
   ABC* tris=(ABC*)(v+k.nv);
   const int start=vertices.size();
   bool staticObj=k.mode==1,tree=k.mode>=3;
   bool occluder=staticObj||tree,receiver=k.mode==1||k.mode==2;
   const int prior=nv;
   if(!tree){nv+=k.nv;vertex.resize(nv,-1);}
   if(!occluder&&!receiver)continue;
   if(occluder){vertices.resize(start+k.nv);tags.resize(start+k.nv);}
   int rect=-1;
   if(receiver||occluder)for(int i=0;i<k.nv;i++){
    const PackedVertex& u=v[i];
    V3 p=k.rot(u.coord())+k.p,n=k.dir(u.norm());
    if(occluder)vertices[start+i]=p;
    if(tree){tags[start+i]={-1,0,0};continue;}
    if(u.lx>0&&staticObj){
     if(i>=rect){
      assert(i+3<k.nv&&v[i+3].lx>0);
      int a=u.i(),b=u.j(),w=v[i+3].i()-a,h=v[i+3].j()-b;
      assert(w>0&&h>0&&a+w<S-1&&b+h<S-1);
      charts.push_back({int(points.size()),w,h,a,b});
      V3 ax=k.rot(v[i+1].coord()-u.coord()),ay=k.rot(v[i+2].coord()-u.coord());
      if(v[i+1].i()==a)std::swap(ax,ay);
      for(int y=0;y<h;y++)for(int x=0;x<w;x++){
       int id=(b+y)*S+a+x;
       assert(index[id]==-1);
       index[id]=points.size();
       V3 c=p+ax*((x+.5f)/w)+ay*((y+.5f)/h);
       points.push_back({c,n,int(u.mat),u32(id)});
       ntex++;
      }
      rect=i+4;
     }
     // Positive index means the hit belongs to an atlas chart.
     const auto &c=charts.back();
     tags[start+i]={int(charts.size()),float(u.i()-c.i),float(u.j()-c.j)};
    }else{
     if(occluder)tags[start+i]={-int(points.size())-2,0,0};
     vertex[prior+i]=points.size();
     points.push_back({p,n,int(u.mat),u32(AREA+prior+i)});
    }
   }
   if(occluder)for(int j=0;j<k.ni/3;j++){
    ABC t=tris[j];
    if(k.mode==4&&rand01(j+start*77u)>.39f)continue;
    // Cull internal and degenerate triangles only if their area is truly zero.
    t.a+=start;t.b+=start;t.c+=start;
    V3 d=cross(vertices[t.b]-vertices[t.a],vertices[t.c]-vertices[t.a]);
    if(dot(d,d)<1.e-19f)continue;
    triangles.push_back(t);surface.push_back(tags[t.a].m==-1?1u:0u);
   }
  }
  // Pull unwrapped-free edge samples towards the centre of the adjoining triangles.
  vector<V3> dir(points.size());
  for(int i=0;i<int(triangles.size());i++){
   ABC t=triangles[i];
   if(tags[t.a].m>=-1)continue;
   V3 c=(vertices[t.a]+vertices[t.b]+vertices[t.c])*(1.f/3);
   for(u32 v:{t.a,t.b,t.c}){
    const auto a=tags[v].m;if(a>=-1)continue;int h=-a-2;
    dir[h]=dir[h]+normal(c-points[h].p);
   }
  }
  for(int h=0;h<int(points.size());h++){
   if(points[h].ref>=AREA)points[h].p=points[h].p+normal(dir[h])*.0027f;
  }
  printf("Transport grid: %d charts (%d texels), %d other samples, %ld triangles\n",int(charts.size()),ntex,int(points.size())-ntex,triangles.size());fflush(stdout);
 }
 int resolve(const Ray& r,float coin)const{
  const ABC t=triangles[r.prim];auto a=tags[t.a];
  if(a.m==-1)return -1;
  if(a.m<0){
   int val=coin<r.u?tags[t.b].m:coin<r.u+r.v?tags[t.c].m:a.m;
   return val< -1?-val-2:-1;
  }
  const auto b=tags[t.b],c=tags[t.c];
  const PatchMap& s=charts[a.m-1];
  int i=std::clamp(int(a.i+(b.i-a.i)*r.u+(c.i-a.i)*r.v),0,s.w-1);
  int j=std::clamp(int(a.j+(b.j-a.j)*r.u+(c.j-a.j)*r.v),0,s.h-1);
  return s.start+j*s.w+i;
 }
 void direct(const Sample &q,Spectrum &s,u32 seed,int la)const{
  V3 p=q.p+q.n*.0035f,n=q.n;
  Ray r;
  for(int j=0;j<5;j++){
   float cosA=dot(n,suns[j]);
   if(cosA>.0001f&&!hit(r,p,suns[j],243.f))s.illuminate(6+3*j,{cosA,cosA,cosA});
  }
  for(auto j:grid[cell(p)]){
   auto L=lamps[j];
   V3 c=L.p-p;
   float d2=dot(c,c);
   if(d2>L.range*L.range)continue;
   float cosS=dot(n,c),cosE=-dot(L.n,c);
   if((cosS<-.9f)||(!L.point&&cosE<.002f))continue;
   float l0=fmaxf(0,cosS)/sqrtf(.015f+d2);
   float le=L.point?1:cosE/sqrtf(.015f+d2);
   // Stratified sampling directly on the rectangular diffuser. Uniform-radiance
   // rectangle: power / pi times both cosines, divided by squared distance.
   int ns=std::clamp(int(la*(.14f+1.78f/(1.f+.285f*d2))+.6f),1,2*la);
   if(d2>9.f&&l0*le<.05f)ns=1;
   float rx=rand01(seed*721u+j*3121u),ry=rand01(seed*99u+j*7367u);
   float value=0.f;
   for(int h=0;h<ns;h++){
    float a=(h+rx)/ns-.5f,b=ry+.61803399f*h;b-=floorf(b)+.5f;
    V3 disp=c+L.a*a+L.b*b;
    float k=dot(n,disp);
    if(k<=.00001f)continue;
    float r2=dot(disp,disp),d=sqrtf(r2);
    float z=L.point?.25f:cosE/d;
    float end=L.point?.297f:.015f;
    if(d>.0035f&&(d<=end||!hit(r,p,disp*(1.f/d),d-end))){
     value+=(k/d)*z/fmaxf(r2,.024f);
    }
   }
   if(value>0){
    float fade=sat((1.f-d2/(L.range*L.range))*3.f);
    V3 energy=L.intensity*(value*fade/(PI*ns));
    s.illuminate(3,energy);
    if(L.sw>.5f)s.illuminate(21,energy);
   }
  }
 }
};
static float square(float f){return f*f;}
static uint8_t encode(float x){return uint8_t(255.f*sqrtf(sat(x))+.5f);}
static void encodeLight(const Spectrum &s,const Spectrum &direct,uint8_t* out){
 for(int k=0;k<3;k++){
  out[k]=encode(s.v[k]*.97f);
  out[3+k]=encode(s.v[3+k]*.284f);
 }
 // Primary directional illumination remains dynamic for moving geometry.
 for(int k=0;k<5;k++)out[6+k]=encode((s.luminance(6+3*k)-direct.luminance(6+3*k))*1.68f);
 float e=s.luminance(3);out[11]=uint8_t(255.f*sat(s.luminance(21)/fmaxf(e,.0001f))+.5f);
}
void show(const Domain& d,const Spectrum* s,int pass){
 double stats[4][6]={};int n[4]={};
 for(int i=0;i<int(d.points.size());i+=33){
  V3 a=d.points[i].p;
  int k=a.z<.3f?0:(a.y>58.2f&&a.y<65.6f&&a.z<7.46f?(a.z<4?1:2):3);
  n[k]++;
  for(int j=0;j<6;j++)stats[k][j]+=s[i].luminance(j*3);
 }
 printf("Step %d: ",pass);
 for(int k=0;k<4;k++)printf(" [%d] sky %.4f, lamps %.4f, sun %.4f ",k,stats[k][0]/(n[k]+1),stats[k][1]/(n[k]+1),stats[k][2]/(n[k]+1));
 fflush(stdout);
}
extern "C" int transport(void* raw,Draw* draw,int count,V3* rho,int matCount,Luminaire* lamps,int nlamps,V3* suns,
 int nthreads,int rays,int small,int lampSamples,int steps,char* atlas,char* vertex){
 double t=omp_get_wtime();
 Domain d;
 d.rho.assign(rho,rho+matCount);memcpy(d.suns,suns,sizeof(d.suns));
 d.initLights(lamps,nlamps);
 d.assemble(raw,draw,count);
 int err=prepare((float*)d.vertices.data(),d.vertices.size(),(int*)d.triangles.data(),d.triangles.size(),nthreads);
 if(err)return err;
 vector<V3>().swap(d.vertices);
 int n=d.points.size();
 vector<Spectrum> source(n),a(n),b(n);
 vector<size_t> offset(n+1,0);
 for(int i=0;i<n;i++)offset[i+1]=offset[i]+((d.points[i].ref>=AREA)?small:rays);
 vector<u32> links(offset[n],0);
 printf("Emitter count %d, %ld cosine samples, BVH and arrays ready %.1fs\n",nlamps,offset[n],omp_get_wtime()-t);fflush(stdout);
 std::atomic<int> finished{0};int group=std::max(1,n/1800);
 #pragma omp parallel for schedule(dynamic,1) num_threads(nthreads)
 for(int at=0;at<n;at+=group){
  for(int i=at;i<std::min(n,at+group);i++){
   Sample q=d.points[i];u32 seed=hash32(i);
   Spectrum &s=source[i];
   d.direct(q,s,seed,lampSamples);
   int ns=offset[i+1]-offset[i];V3 p=q.p+q.n*.0035f;
   V3 x,y;basis(q.n,x,y);float aq=rand01(seed),rx=rand01(seed*601u);
   float sky=0;V3 foliage{};
   for(int j=0;j<ns;j++){
    V3 w=vectorCosine(q.n,x,y,(j+rx)/ns,aq+.61803399f*j);
    Ray r;
    if(hit(r,p,w,250.f)){
     int value=d.resolve(r,rand01(seed*733u+j*473u));
     if(value>=0)links[offset[i]+j]=u32(value)+1u;
     else foliage=foliage+V3{.066f,.108f,.048f};
    }else if(w.z>0.f)sky+=.622f+.567f*w.z;
    else sky+=.065f;
   }
   s.illuminate(0,(foliage+V3{sky,sky,sky})*(1.f/ns));
   a[i]=s;
  }
  int current=++finished;
  if(current%180==0){printf("Directions %d / %d %.1fs\n",current*group,n,omp_get_wtime()-t);fflush(stdout);}
 }
 releaseScene();vector<Tag>().swap(d.tags);vector<ABC>().swap(d.triangles);
 show(d,a.data(),0);printf("%.1fs\n",omp_get_wtime()-t);fflush(stdout);
 for(int pass=1;pass<=steps;pass++){
  #pragma omp parallel for schedule(static) num_threads(nthreads)
  for(int i=0;i<n;i++){
   V3 albedo=rho[d.points[i].mat];
   for(int k=0;k<24;k+=3){
    a[i].v[k]*=albedo.x;a[i].v[k+1]*=albedo.y;a[i].v[k+2]*=albedo.z;
   }
  }
  #pragma omp parallel for schedule(dynamic,512) num_threads(nthreads)
  for(int i=0;i<n;i++){
   Spectrum c{};
   size_t st=offset[i],en=offset[i+1];
   for(size_t j=st;j<en;j++){
    if(links[j])c.add(a[links[j]-1]);
   }
   float inv=1.f/(en-st);
   for(int k=0;k<24;k++)b[i].v[k]=source[i].v[k]+inv*c.v[k];
  }
  a.swap(b);
  show(d,a.data(),pass);printf("%.1fs\n",omp_get_wtime()-t);fflush(stdout);
 }
 vector<u32>().swap(links);
 vector<Spectrum>().swap(b);
 vector<uint8_t> atlasResult(12ull*AREA),vertexResult(12ull*d.nv);
 #pragma omp parallel for schedule(dynamic,32) num_threads(nthreads)
 for(int h=0;h<int(d.charts.size());h++){
  auto chart=d.charts[h];
  int w=chart.w,ht=chart.h;
  for(int j=-2;j<ht+2;j++)for(int i=-2;i<w+2;i++){
   int x=std::clamp(i,0,w-1),y=std::clamp(j,0,ht-1),id=chart.start+y*w+x;
   // Preserve lamp shadow edges during spatial denoising. Filter the indirect
   // collimated component independently of the primary visibility discontinuity.
   Spectrum sum{};float weight=0.f;
   for(int l=-2;l<=2;l++)for(int m=-2;m<=2;m++){
    if(x+m<0||x+m>=w||y+l<0||y+l>=ht)continue;
    int si=id+l*w+m;
    float u=a[si].luminance(0),v=a[id].luminance(0);
    float du=a[si].luminance(3),dv=a[id].luminance(3);
    float factor=1.f/(1.f+.41f*(l*l+m*m)+8.f*square((u-v)/(.09f+u+v))+21.f*square((du-dv)/(.16f+du+dv)));
    weight+=factor;
    for(int c=0;c<24;c++){
     float col=a[si].v[c];if(c>=6&&c<21)col-=source[si].v[c];
     sum.v[c]+=col*factor;
    }
   }
   for(float &v:sum.v)v/=weight;
   encodeLight(sum,Spectrum{},atlasResult.data()+12ll*((chart.j+j)*S+chart.i+i));
  }
 }
 #pragma omp parallel for schedule(static) num_threads(nthreads)
 for(int i=0;i<d.nv;i++){
  int h=d.vertex[i];if(h<0)continue;
  encodeLight(a[h],source[h],vertexResult.data()+12ll*i);
 }
 FILE *f=fopen(atlas,"wb");size_t len=fwrite(atlasResult.data(),1,atlasResult.size(),f);fclose(f);
 if(len!=atlasResult.size())return -26;
 f=fopen(vertex,"wb");len=fwrite(vertexResult.data(),1,vertexResult.size(),f);fclose(f);
 printf("Transport complete %.1fs\n",omp_get_wtime()-t);fflush(stdout);
 return len==vertexResult.size()?0:-27;
}
}
