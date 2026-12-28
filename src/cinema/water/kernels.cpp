// Compact local covariance and anisotropic poly6 rasterization, SI units.
// The two loops over particle centres operate on grid-local displacements.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
extern "C" void neighbors(int n,const float *x,float h,float *mean,float *cov,float *wt){
 float lo[3]={x[0],x[1],x[2]},hi[3]={x[0],x[1],x[2]};
 for(int i=0;i<3*n;++i){lo[i%3]=min(lo[i%3],x[i]);hi[i%3]=max(hi[i%3],x[i]);}
 int a=3+(int)((hi[0]-lo[0])/h),b=3+(int)((hi[1]-lo[1])/h),c=3+(int)((hi[2]-lo[2])/h);
 vector<int> nodes(a*b*c,-1),next(n),bin(n);
 for(int i=0;i<n;i++){
  auto p=x+3*i;
  int j=1+int((p[0]-lo[0])/h)+a*(1+int((p[1]-lo[1])/h)+b*(1+int((p[2]-lo[2])/h)));
  next[i]=nodes[j];bin[i]=j;nodes[j]=i;
 }
 #pragma omp parallel for schedule(static)
 for(int i=0;i<n;i++){
  auto p=x+3*i;
  float total=0,t[3]={},m[9]={};
  for(int l=-1;l<=1;++l)for(int k=-1;k<=1;++k)for(int j=-1;j<=1;++j){
   int start=nodes[bin[i]+j+a*(k+b*l)];
   for(int q=start;q>=0;q=next[q]){
    const float *s=x+3*q;
    float d[3]={s[0]-p[0],s[1]-p[1],s[2]-p[2]};
    float f=1-(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])/(h*h);
    if(f<=0)continue;
    float w=f*f;total+=w;
    for(int u=0;u<3;u++){t[u]+=w*d[u];for(int v=0;v<3;v++)m[3*u+v]+=w*d[u]*d[v];}
   }
  }
  wt[i]=total;
  for(int u=0;u<3;u++){
   mean[3*i+u]=t[u]/total;
   for(int v=0;v<3;v++)cov[9*i+3*u+v]=(m[3*u+v]-t[u]*t[v]/total)/total;
  }
 }
}
extern "C" void splat(int n,const float *x,const float *tensor,const float *extent,
                       const float *scale,int nx,int ny,int nz,float *dst){
 // For each z plane use a deterministic list of intersecting ellipsoids.
 vector<vector<int>> bins(nz);
 for(int i=0;i<n;i++){
  int z0=max(0,(int)ceilf(x[i*3+2]-extent[i*3+2])),z1=min(nz-1,(int)floorf(x[i*3+2]+extent[i*3+2]));
  for(int k=z0;k<=z1;k++)bins[k].push_back(i);
 }
 #pragma omp parallel for schedule(dynamic,3)
 for(int z=0;z<nz;z++){
  float* slab=dst+(long)z*nx*ny;
  for(int i:bins[z]){
   const float *p=x+i*3,*e=extent+i*3,*a=tensor+i*9;
   float v=z-p[2],vp=a[8]*v*v;
   int x0=max(0,(int)ceilf(p[0]-e[0])),x1=min(nx-1,(int)floorf(p[0]+e[0]));
   int y0=max(0,(int)ceilf(p[1]-e[1])),y1=min(ny-1,(int)floorf(p[1]+e[1]));
   for(int y=y0;y<=y1;y++){
    float w=y-p[1],b=2*(a[1]*w+a[2]*v),c=1-(vp+w*(2*a[5]*v+a[4]*w));
    float* row=slab+y*nx;
    #pragma omp simd
    for(int j=x0;j<=x1;j++){
     float u=j-p[0];
     float t=max(0.f,c-u*(b+a[0]*u));
     row[j]+=scale[i]*t*t*t;
    }
   }
  }
 }
}
extern "C" void smooth(int n,int faces,const int *f,float *v,int loops){
 vector<float> d(n*3);vector<int> count(n);
 for(int i=0;i<faces*3;i++)++count[f[i]];
 for(int pass=0;pass<loops*2;pass++){
  float delta=pass%2?-.515f:.575f;
  fill(d.begin(),d.end(),0.f);
  for(int i=0;i<faces*3;i+=3)for(int u=0;u<3;u++){
   int a=3*f[i+u],b=3*f[i+(u+1)%3];
   for(int k=0;k<3;k++)d[a+k]+=v[b+k]-v[a+k];
  }
  for(int i=0;i<n;i++)if(count[i])for(int k=0;k<3;k++)v[3*i+k]+=delta*d[3*i+k]/count[i];
 }
}
extern "C" void diffuse(int n,int faces,const int *f,float *v,int passes){
 // Smooth temporal corrections in the tangent mesh connectivity.
 // Opposite winding on adjacent faces covers both directions of an edge.
 vector<float> d(n*3);vector<int> count(n);
 for(int i=0;i<faces*3;i++)++count[f[i]];
 for(int pass=0;pass<passes;pass++){
  fill(d.begin(),d.end(),0.f);
  for(int i=0;i<faces*3;i+=3)for(int j=0;j<3;j++){
   int a=3*f[i+j],b=3*f[i+(j+1)%3];
   for(int k=0;k<3;k++)d[a+k]+=v[b+k]-v[a+k];
  }
  for(int i=0;i<n;i++)if(count[i])for(int k=0;k<3;k++)v[3*i+k]+=.66f*d[3*i+k]/count[i];
 }
}
