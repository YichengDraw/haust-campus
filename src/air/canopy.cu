/* Campus-scale wind response. D3Q19 pull streaming, half-way bounce-back.
 * Populations are stored relative to w_i to improve FP32 accuracy at low Mach.
 * Latt & Chopard's regularisation (arXiv:physics/0506157) retains the local
 * non-equilibrium stress. Local Smagorinsky relaxation and an implicit canopy
 * drag step follow the ideas in doi references listed in air/README.md.
 * All code here is original. Build on the rendering host (CUDA 12.6, sm_89).
 */
#include <cuda_runtime.h>
#include <cstdlib>
#include <vector>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <chrono>
#include <string>

#define OK(stmt) do{auto err=(stmt);if(err!=cudaSuccess){fprintf(stderr,"CUDA error %s (%d)\n",cudaGetErrorString(err),__LINE__);exit(4);}}while(0)
using Clock=std::chrono::steady_clock;
#ifdef VERIFY
constexpr int NX=64,NY=64,NZ=8;
#else
constexpr int NX=384,NY=352,NZ=80;
#endif
constexpr int N=NX*NY*NZ,XY=NX*NY;
constexpr float DX=.625f, U10=.047f,PI=3.14159265358979f;
constexpr int BS=128,NB=(N+BS-1)/BS;
using Byte=unsigned char;
struct L {
 float ex,ey,ez;
};
__device__ __forceinline__ L direction(int i) {
 switch(i) {
 case 1:return {1,0,0}; case 2:return {-1,0,0};
 case 3:return {0,1,0}; case 4:return {0,-1,0};
 case 5:return {0,0,1}; case 6:return {0,0,-1};
 case 7:return {1,1,0}; case 8:return {-1,-1,0};
 case 9:return {1,-1,0}; case 10:return {-1,1,0};
 case 11:return {1,0,1}; case 12:return {-1,0,-1};
 case 13:return {1,0,-1}; case 14:return {-1,0,1};
 case 15:return {0,1,1}; case 16:return {0,-1,-1};
 case 17:return {0,1,-1}; case 18:return {0,-1,1};
 default:return {0,0,0};
 }
}
__device__ __forceinline__ float weight(int i){return i==0?1.f/3:(i<7?1.f/18:1.f/36);}
__device__ __forceinline__ float eq(int i,float dr,float vx,float vy,float vz){
 L l=direction(i);
 float du=l.ex*vx+l.ey*vy+l.ez*vz;
 return weight(i)*(dr+(1.f+dr)*(du*(3.f+4.5f*du)-1.5f*(vx*vx+vy*vy+vz*vz)));
}
__device__ __forceinline__ void profile(int y,int z,float tx,float ty,float &vx,float &vy){
 #ifdef VERIFY
 vx=.016f*sinf(2.f*PI*y/32);vy=0;
 #else
 const float h=DX*(z+.5f),u=U10*log1pf(h/.24f)/3.753417975f;
 vx=u*tx;vy=u*ty;
 #endif
}
__global__ void seed(float* f,const Byte* mask,float tx,float ty){
 int k=blockIdx.x*blockDim.x+threadIdx.x;if(k>=N)return;
 int z=k/XY,y=(k/NX)%NY;
 float u,v;profile(y,z,tx,ty,u,v);
 #pragma unroll
 for(int i=0;i<19;i++)f[k+i*N]=mask[k]==255?0:eq(i,0,u,v,0);
}
__device__ __forceinline__ float decay(int n,int cap){
 float t=fmaxf(0.f,1.f-float(n)/cap);return t*t;
}
__global__ void evolve(const float* __restrict__ prev,float* __restrict__ next,
 const Byte* __restrict__ mask,float4* __restrict__ moment, float* __restrict__ pressure,
 float tx,float ty,int measure,int *alarm){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>=N)return;
 const Byte b=mask[k];
 if(b==255)return;
 int x=k%NX,y=(k/NX)%NY,z=k/XY;
 #ifndef VERIFY
 if(!x||!y||x==NX-1||y==NY-1||z==NZ-1){
  float u,v;profile(y,z,tx,ty,u,v);
  #pragma unroll
  for(int i=0;i<19;i++)next[k+i*N]=eq(i,0,u,v,0.f);
  return;
 }
 #endif
 float d=0,ux=0,uy=0,uz=0,pxx=0,pyy=0,pzz=0,pxy=0,pxz=0,pyz=0;
 #pragma unroll
 for(int i=0;i<19;i++){
  L l=direction(i);
  int j=k-int(l.ex)-int(l.ey)*NX-int(l.ez)*XY;
  #ifdef VERIFY
  j=(x-int(l.ex)+NX)%NX+NX*((y-int(l.ey)+NY)%NY)+XY*((z-int(l.ez)+NZ)%NZ);
  #endif
  const int opp=i==0?0:((i-1)^1)+1;
  float f=(j<0||mask[j]==255)?prev[k+opp*N]:prev[j+i*N];
  d+=f;ux+=l.ex*f;uy+=l.ey*f;uz+=l.ez*f;
  pxx+=l.ex*l.ex*f;pyy+=l.ey*l.ey*f;pzz+=l.ez*l.ez*f;
  pxy+=l.ex*l.ey*f;pxz+=l.ex*l.ez*f;pyz+=l.ey*l.ez*f;
 }
 float inv=1.f/(1.f+d);
 float u=ux*inv,v=uy*inv,w=uz*inv;
 pxx-=d*(1.f/3)+u*ux;pyy-=d*(1.f/3)+v*uy;pzz-=d*(1.f/3)+w*uz;
 pxy-=u*uy;pxz-=u*uz;pyz-=v*uz;
 // ||Pi^neq||_F before the porosity source term, Cs^2 = .17^2.
 float stress=sqrtf(pxx*pxx+pyy*pyy+pzz*pzz+2.f*(pxy*pxy+pxz*pxz+pyz*pyz));
 #ifdef VERIFY
 float gamma=1.f-1.f/.560f;
 #else
 constexpr float tau=.5035f;
 float gamma=1.f-2.f/(tau+sqrtf(tau*tau+18.f*1.41421356237f*(.17f*.17f)*inv*stress));
 float speed2=u*u+v*v+w*w;
 if(!(speed2<.154f&&fabsf(d)<.32f))atomicCAS(alarm,-1,k);
 if(b){
  // Solve the quadratic implicit momentum sink on velocity, not speed squared.
  float a=b*(1.f/192)*sqrtf(speed2);
  float kdrag=2.f/(1.f+sqrtf(1.f+4.f*a));
  u*=kdrag;v*=kdrag;w*=kdrag;
 }
 int dx=min(x,NX-1-x),dy=min(y,NY-1-y);
 if(min(dx,dy)<22||z>NZ-12){
  // A buffer outside the sampled region damps reflected acoustic modes.
  float su=0,sv=0;profile(y,z,tx,ty,su,sv);
  float relief=.105f*fmaxf(decay(min(dx,dy),22),decay(NZ-1-z,12));
  u+=relief*(su-u);v+=relief*(sv-v);w*=1.f-relief;
  d*=1.f-relief;gamma*=1.f-relief;
 }
 #endif
 #pragma unroll
 for(int i=0;i<19;i++){
  L l=direction(i);
  float hi=(l.ex*l.ex-1.f/3)*pxx+(l.ey*l.ey-1.f/3)*pyy+(l.ez*l.ez-1.f/3)*pzz
          +2.f*(l.ex*l.ey*pxy+l.ex*l.ez*pxz+l.ey*l.ez*pyz);
  next[k+i*N]=eq(i,d,u,v,w)+(4.5f*weight(i)*gamma)*hi;
 }
 if(measure){
  float4 s=moment[k];s.x+=u;s.y+=v;s.z+=w;s.w+=u*u+v*v+w*w;moment[k]=s; pressure[k]+=d;
 }
}
__global__ void normalise(float4* m,int count){
 int k=blockIdx.x*blockDim.x+threadIdx.x;if(k>=N)return;
 float4 s=m[k];float k0=1.f/(count*U10);
 s.x*=k0;s.y*=k0;s.z*=k0;
 s.w=sqrtf(fmaxf(0,s.w*k0/U10-s.x*s.x-s.y*s.y-s.z*s.z));
 m[k]=s;
}
int main(int argc,char**argv){
 #ifndef VERIFY
 if(argc<6){printf("canopy mask.u8 result.f32 heading spinup meanSteps\n");return 2;}
 float theta=(atof(argv[3])-18.25)*PI/180;
 float tx=-sinf(theta),ty=-cosf(theta);
 int warm=atoi(argv[4]),steps=atoi(argv[5]);
 std::vector<Byte> material(N);FILE*in=fopen(argv[1],"rb");
 if(!in||fread(material.data(),1,N,in)!=N){printf("voxel size error\n");return 2;}fclose(in);
 #else
 float tx=0,ty=0;int warm=0,steps=1430;std::vector<Byte> material(N,0);
 #endif
 float *a,*b;float4* mean;float* pressure;int*alarm;
 Byte*mask;
 OK(cudaMalloc(&a,19UL*N*4));OK(cudaMalloc(&b,19UL*N*4));OK(cudaMalloc(&mean,N*sizeof(float4)));
 OK(cudaMalloc(&pressure,N*sizeof(float)));OK(cudaMemset(pressure,0,N*sizeof(float)));
 OK(cudaMemset(mean,0,N*sizeof(float4)));OK(cudaMalloc(&mask,N));OK(cudaMalloc(&alarm,4));
 OK(cudaMemset(alarm,255,4));OK(cudaMemcpy(mask,material.data(),N,cudaMemcpyHostToDevice));
 seed<<<NB,BS>>>(a,mask,tx,ty);OK(cudaDeviceSynchronize());
 auto start=Clock::now();int count=0;
 for(int s=0;s<warm+steps;s++){
  #ifdef VERIFY
  int measure=s==steps-1;
  #else
  int measure=(s>=warm && (s-warm)%12==0);
  #endif
  count+=measure;
  evolve<<<NB,BS>>>(a,b,mask,mean,pressure,tx,ty,measure,alarm);std::swap(a,b);
  #ifndef VERIFY
  if(argc>6 && s>=warm && (s-warm+1)==atoi(argv[6])){
   std::vector<float4> snap(N);
   OK(cudaMemcpy(snap.data(),mean,N*sizeof(float4),cudaMemcpyDeviceToHost));
   float r=1.f/(count*U10);
   for(auto &m:snap){m.x*=r;m.y*=r;m.z*=r;m.w=sqrtf(fmaxf(0.f,m.w*r/U10-m.x*m.x-m.y*m.y-m.z*m.z));}
   std::string p=std::string(argv[2])+".first";
   FILE* fp=fopen(p.c_str(),"wb");
   if(!fp||fwrite(snap.data(),sizeof(float4),N,fp)!=N)return 7;
   fclose(fp);
  }
  #endif
  if(s==99||((s+1)%640)==0||s==warm+steps-1){
   int check;OK(cudaMemcpy(&check,alarm,4,cudaMemcpyDeviceToHost));
   if(check!=-1){fprintf(stderr,"invalid domain %d %d %d by step %d\n",check%NX,check/NX%NY,check/XY,s+1);return 9;}
   double t=std::chrono::duration<double>(Clock::now()-start).count();
   printf("step %d/%d, %.3fs, %.0f MLUPS, ETA %.1fs\n",s+1,warm+steps,t,double(N)*(s+1)*1e-6/t,t*(warm+steps-s-1)/(s+1));fflush(stdout);
  }
 }
 std::vector<float4> values(N);
 #ifndef VERIFY
 normalise<<<NB,BS>>>(mean,count);
 #endif
 OK(cudaMemcpy(values.data(),mean,N*sizeof(float4),cudaMemcpyDeviceToHost));
 #ifdef VERIFY
 double dot=0,nom=0,momentum=0,err=0;
 for(int i=0;i<N;i++){
  double wave=.016*sin(2*3.141592653589793*((i/NX)%NY)/32);
  double target=wave*exp(-double(steps-1)*.02*pow(2*M_PI/32.,2));
  momentum+=values[i].x;dot+=values[i].x*wave;nom+=wave*wave;
  err+=pow(target-values[i].x,2);
 }
 double effective=-log(dot/nom)/((steps-1)*pow(2*M_PI/32,2));
 double rms=sqrt(err/N);
 printf("Shear viscosity %.8f target .02000. L2 error %.8g drift %.5g\n",effective,rms,momentum/N);
 if(fabs(effective-.02)>.0004||fabs(momentum/N)>1.e-6)return 6;
 #else
 FILE* fp=fopen(argv[2],"wb");
 if(!fp||fwrite(values.data(),sizeof(float4),N,fp)!=N)return 7;
 fclose(fp);
 std::vector<float> cp(N);
 OK(cudaMemcpy(cp.data(),pressure,N*sizeof(float),cudaMemcpyDeviceToHost));
 // cs^2=1/3. Pressure / dynamic pressure at 10m. Offset cancels in the
 // indoor pressure balance when all ports use the same pressure reference.
 for(auto &p:cp)p*=(2.f/(3.f*count*U10*U10));
 std::string file=std::string(argv[2])+".cp";
 fp=fopen(file.c_str(),"wb");
 if(!fp||fwrite(cp.data(),sizeof(float),N,fp)!=N)return 7;
 fclose(fp);
 #endif
 OK(cudaFree(pressure));OK(cudaFree(mean));OK(cudaFree(mask));OK(cudaFree(a));OK(cudaFree(b));OK(cudaFree(alarm));return 0;
}
