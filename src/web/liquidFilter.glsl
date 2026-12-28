// Symmetric narrow-range filtering. Reject near occluders as a pair, and
// bound the far side to retain curved silhouettes beside depth breaks.
uniform sampler2D raw;
uniform vec2 direction;
uniform float focal,raster,reach;
out vec4 color;
void main(){
 ivec2 at=ivec2(gl_FragCoord.xy),axis=ivec2(direction);
 vec4 p=texelFetch(raw,at,0);
 if(p.x==0.){color=vec4(0.);return;}
 float rad=p.y*focal*raster/p.x;
 float sigma=clamp(reach*rad,.67,24.);
 float threshold=p.y*3.6;
 float shoulder=p.y*1.34;
 float total=1.,zsum=0.;
 int taps=int(clamp(ceil(2.6*sigma),2.,12.));
 float stride=max(1.,round(2.55*sigma/12.));
 ivec2 end=textureSize(raw,0)-1;
 for(int i=1;i<=12;++i){
  if(i>taps)break;
  float q=round(float(i)*stride);
  ivec2 shift=axis*int(q);
  float a=texelFetch(raw,clamp(at-shift,ivec2(0),end),0).x;
  float b=texelFetch(raw,clamp(at+shift,ivec2(0),end),0).x;
  if((a>0. && a<p.x-threshold)||(b>0. && b<p.x-threshold))continue;
  float left=(a>0. && a<p.x+threshold)?a-p.x:shoulder;
  float right=(b>0. && b<p.x+threshold)?b-p.x:shoulder;
  float w=exp(-.5*q*q/(sigma*sigma));
  zsum+=(left+right)*w;total+=2.*w;
 }
 color=vec4(p.x+zsum/total,p.yzw);
}
