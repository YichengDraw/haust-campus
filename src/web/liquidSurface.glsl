// Screen-space interface optics. The campus pass stores display-encoded RGB.
// Work in approximately linear light here, then return display-encoded RGB.
uniform highp sampler2D backgroundZ;
uniform sampler2D background,front,raw,thick;
uniform vec4 screen,crop;
uniform float focal,raster,indoor,waterQuality;
uniform vec4 bulbs[4],glazing[3];
uniform vec3 bulbColors[4];
uniform vec3 ambientColor;
uniform mat3 toWorld;
uniform vec3 upCam;
out vec4 outputWater;
float wallZ(vec2 uv){
 float z=texture(backgroundZ,uv).r;
 return screen.z*screen.w/(screen.w-z*(screen.w-screen.z));
}
vec2 projectP(vec3 p){return .5+p.xy*(focal/max(.0001,-p.z))/screen.xy;}
float inView(vec2 uv){
 vec2 edge=min(uv,1.-uv);
 return smoothstep(.001,.047,min(edge.x,edge.y));
}
vec3 linearize(vec3 rgb){return rgb*(rgb*(rgb*.305306+.682171)+.012523);}
vec3 encode(vec3 rgb){return max(vec3(0.),1.055*pow(max(rgb,vec3(.000001)),vec3(1./2.4))-.055);}
vec3 fetchRGB(vec2 uv){return linearize(texture(background,uv).rgb);}
vec3 differential(ivec2 at,ivec2 stepBy,vec3 ray,float z,float reach){
 ivec2 hi=textureSize(raw,0)-1;
 float a=texelFetch(raw,clamp(at-stepBy,ivec2(0),hi),0).r;
 float b=texelFetch(raw,clamp(at+stepBy,ivec2(0),hi),0).r;
 float pa=abs(a-z),pb=abs(b-z);
 float dz=pa<reach && pb<reach?.5*(b-a):min(pa,pb)<reach?(pa<pb?z-a:b-z):0.;
 if(pa>=reach && pb>=reach)dz=0.;
 return vec3(vec2(stepBy)*z/(raster*focal),0.)+ray*dz;
}
// Finite screen reflection ray with three bisections near the first crossing.
// Misses return zero confidence and fall back to the sky or room lighting.
vec4 reflectRay(vec3 p,vec3 d,float bias){
 float start=max(.005,bias);
 float t=start,prev=0.;
 for(int i=0;i<15;i++){
  vec3 q=p+d*t;
  if(q.z>=-screen.z)break;
  vec2 uv=projectP(q);
  float conf=inView(uv);
  if(conf<=.001)break;
  float z=wallZ(uv);
  if(-q.z>=z-.0008 && z>-p.z-.7*t && -q.z-z<.026+t*.30){
   float a=prev,b=t;
   for(int j=0;j<3;j++){
    float c=.5*(a+b);
    vec3 test=p+d*c;
    if(-test.z>=wallZ(projectP(test)))b=c;else a=c;
   }
   vec2 hit=projectP(p+d*b);
   return vec4(fetchRGB(hit),conf*(1.-.37*smoothstep(.2,2.,b)));
  }
  prev=t;t=t*1.42+.002;
 }
 return vec4(0.);
}
vec3 environment(vec3 wp,vec3 R){
 vec3 above=linearize(displayRGB(outdoors(R,1.14)));
 vec3 below=linearize(displayRGB(.18*ambientColor+vec3(.043,.040,.038)));
 vec3 room=mix(below,linearize(displayRGB(.27*ambientColor+vec3(.18,.164,.14))),smoothstep(-.32,.92,R.z));
 vec3 env=mix(mix(below,above,smoothstep(-.34,.23,R.z)),room,indoor);
 // Preserve incident highlights before the host display curve clips them.
 env+=min(vec3(3.),outdoors(R,1.8))*smoothstep(-.04,.32,R.z)*exposure*(1.1-.8*indoor);
 float daylight=dot(ambientColor,vec3(.56,1.17,.27));
 for(int i=0;i<3;i++){
  if(glazing[i].w==0.)continue;
  vec3 d=glazing[i].xyz-wp;
  float t=d.y/R.y;
  if(t<=0.)continue;
  vec2 a=abs((R*t-d).xz);
  // Frame half-width and pane height; leave a thin vertical mullion.
  vec2 w=vec2(glazing[i].w,.82);
  vec2 p=1.-smoothstep(w*.79,w*1.11,a);
  float mullion=smoothstep(.018,.066,a.x);
  env+=vec3(4.6,5.9,7.4)*(p.x*p.y*daylight*exposure*(.31+.69*mullion));
 }
 // Approximate near rectangular ceiling lights from actual scene metadata.
 for(int i=0;i<4;i++){
  if(bulbs[i].w<=0.)continue;
  vec3 delta=bulbs[i].xyz-wp;
  vec3 l=normalize(delta);
  float w=bulbs[i].w/max(length(delta),.15);
  float f=max(0.,dot(l,R));
  float beam=exp((f-1.)*2./max(.00085,w*w));
  env+=bulbColors[i]*beam*exposure*7.1;
 }
 return env;
}
void main(){
 ivec2 at=ivec2(gl_FragCoord.xy);
 vec4 p=texelFetch(raw,at,0);
 if(p.r<=0.){outputWater=vec4(0.);return;}
 vec2 pixel=crop.xy+gl_FragCoord.xy/raster;
 vec2 uv=pixel/screen.xy;
 float wall=wallZ(uv);
 vec4 top=texelFetch(front,at,0);
 float limit=min(p.x,wall-.00004);
 vec3 ray=vec3((pixel-.5*screen.xy)/focal,-1.);
 vec3 P=ray*limit;
 vec3 V=-normalize(ray);
 int width=int(clamp(floor(.139*p.y*focal*raster/p.r),1.,4.));
 vec3 dX=differential(at,ivec2(width,0),ray,p.x,p.y*2.5);
 vec3 dY=differential(at,ivec2(0,width),ray,p.x,p.y*2.5);
 vec3 N=normalize(cross(dX,dY));
 if(dot(V,N)<0.)N=-N;
 vec4 optical=texelFetch(thick,at,0);
 float bulk=max(optical.r,.000001);
 float len=min((wall-top.x)/V.z,bulk);
 float nearPath=min(len,optical.g);
 float speed=optical.b/max(optical.g,.000001);
 float shear=sqrt(max(0.,optical.a/max(optical.g,.000001)-speed*speed));
 float drop=1.-smoothstep(.65,3.1,nearPath/p.y);
 // Undo the silhouette flattening of the separable filter. Keep smooth, deep
 // surfaces stable while restoring the steeper normals of isolated droplets.
 float shape=1.+.33*drop+.25*smoothstep(.65,1.3,speed);
 N=normalize(mix(V,N,min(shape,1.+.81*dot(V,N))));
 // On a shallow slab the integral of the chord field estimates the
 // free-surface rise relative to the basin. Its gradient keeps the thin
 // flowing layer connected when there are only one or two particle layers.
 float slab=p.b*(1.-smoothstep(.014,.024,wall-top.x));
 if(slab>.01){
   float stride=clamp(focal*raster*.0034/p.x,1.,26.);
   ivec2 end=textureSize(thick,0)-1;
   ivec2 a=ivec2(int(stride),0),b=a.yx;
   float x=texelFetch(thick,clamp(at+a,ivec2(0),end),0).r-texelFetch(thick,clamp(at-a,ivec2(0),end),0).r;
   float y=texelFetch(thick,clamp(at+b,ivec2(0),end),0).r-texelFetch(thick,clamp(at-b,ivec2(0),end),0).r;
   float gain=min(1.,abs(dot(V,upCam)))*.36*focal*raster/(stride*p.x);
   vec3 filmN=normalize(upCam-gain*vec3(x,y,0.));
   N=normalize(mix(N,filmN,.83*slab));
 }
 vec3 worldP=cameraPosition+toWorld*P;
 float ndv=clamp(dot(N,V),.001,1.);
 vec3 reflected=reflect(-V,N);
 vec3 R=normalize(toWorld*reflected);
 vec3 radiance=environment(worldP,R);
 if(waterQuality>.5){
   vec4 local=reflectRay(P,reflected,p.y*1.5);
   radiance=mix(radiance,local.rgb,local.a*(.85-.29*drop));
 }
 vec3 T=refract(-V,N,1./1.333);
 float ct=max(.01,-dot(N,T));
 // A submerged opaque surface has a single entry interface. An airborne
 // stream has a second curved interface before the view ray reaches a wall.
 float depth=max(.0001,wall-limit);
 float detached=smoothstep(.006,.034,depth-1.08*nearPath*V.z);
 float travel=min(depth/max(.06,-T.z),nearPath*max(.31,ndv/ct));
 vec3 exitP=P+travel*T;
 vec3 second=-normalize(N+2.*ct*T);
 vec3 exitT=refract(T,second,1.333);
 float through=length(exitT);
 vec3 air=mix(T,exitT,detached*step(.01,through));
 vec3 look=exitP+air*(min(.25,max(0.,wall+exitP.z))/max(.49,-air.z));
 vec2 coord=projectP(look);
 float behind=wallZ(coord);
 float valid=inView(coord)*smoothstep(-.001,.0015,behind-top.r);
 // Refine to the scene depth at the first projection. Reject a foreground
 // cup rim or faucet rather than sampling its color through the water.
 vec3 check=exitP+air*(min(.25,max(0.,behind+exitP.z))/max(.49,-air.z));
 vec2 corrected=projectP(check);
 float target=wallZ(corrected);
 float ok=inView(corrected)*smoothstep(-.001,.0015,target-top.r);
 coord=mix(coord,corrected,ok*.83);
 vec3 original=fetchRGB(uv);
 vec3 image=mix(original,fetchRGB(coord),valid);
 vec3 tint=vec3(.12,.24,.28);
 vec3 transmittance=exp(-max(0.,len)*vec3(2.17,.97,.59));
 vec3 transmitted=image*transmittance+tint*(1.-transmittance);
 float flow=smoothstep(.29,1.,speed);
 // Forward scattering around the fast aerated core and darkening where
 // the ray grazes the exit cone of a free stream.
 float fringe=smoothstep(.29,.85,1.-ndv);
 transmitted*=mix(vec3(1.),vec3(.73,.83,.90),flow*.69);
 transmitted*=1.-detached*fringe*.47;
 // Unpolarized Fresnel reflectance at an air/water interface.
 float fs=(ndv-1.333*ct)/(ndv+1.333*ct);
 float fp=(ct-1.333*ndv)/(ct+1.333*ndv);
 float fres=.5*(fs*fs+fp*fp);
 fres=mix(fres,2.*fres/(1.+fres),detached);
 // Estimate irradiance concentration on a shallow, visible receiving
 // surface from the change of area of a small refracted light bundle.
 vec3 keyLight=bulbs[0].w>0.?normalize(bulbs[0].xyz-worldP):sun;
 vec3 wn=normalize(toWorld*N);
 vec3 beam=refract(-keyLight,wn,1./1.333);
 vec2 entryXY=(toWorld*P).xy;
 vec2 hitXY=entryXY+beam.xy*(nearPath*V.z/max(.24,-beam.z));
 float area0=abs(determinant(mat2(dFdx(entryXY),dFdy(entryXY))));
 float area1=abs(determinant(mat2(dFdx(hitXY),dFdy(hitXY))));
 float focus=clamp(area0/max(1e-12,area1),.65,2.1)-1.;
 float receiver=(1.-detached)*smoothstep(.4,.96,wn.z)*max(.0,dot(wn,keyLight));
 transmitted*=1.+focus*(.28*receiver*slab);
 vec3 result=mix(transmitted,radiance,fres);
 float sunFlash=pow(max(0.,dot(sun,R)),620.)*(1.-.85*indoor)*sunWeight;
 result+=vec3(1.,.94,.85)*sunFlash*.89;
 // A stretched falling sheet samples the narrow, bright parts of the
 // surrounding window frames as longitudinal highlights. The conical lobes
 // are attenuated by local sky intensity and the angle to the exit plane.
 vec3 key=glazing[0].w>0.?normalize(glazing[0].xyz-worldP):
          (bulbs[0].w>0.?normalize(bulbs[0].xyz-worldP):sun);
 vec2 horizontal=R.xy/max(.64,length(R.xy));
 float a=pow(abs(dot(horizontal,normalize(key.xy))),86.);
 float b=pow(abs(dot(horizontal,normalize(vec2(-key.y,key.x)))),152.);
 float day=dot(ambientColor,vec3(.68,1.19,.35))*exposure;
 float sheen=(.65*a+.37*b)*day*(1.-smoothstep(.43,.77,abs(R.z)));
 result+=vec3(.78,.91,1.)*(sheen*(.1+.9*flow)+.023*drop*day);
 // Refracted water beneath the rim inherits a small amount of chromatic
 // absorption from the longer path at grazing angles.
 result*=mix(vec3(1.),vec3(.75,.90,.97),smoothstep(.009,.07,len));
 // Aeration is localized by the velocity variance along the visible ray.
 float bubbles=smoothstep(.27,1.16,shear)*smoothstep(.6,2.2,speed+.6*shear);
 result=mix(result,vec3(.84,.92,.96),bubbles*.67);
 float edge=max(top.a,smoothstep(.00019,.0006,bulk));
 float alpha=edge*mix(smoothstep(.135,.625,bulk/p.y),smoothstep(.00013,.00056,len),p.b);
 outputWater=vec4(clamp(encode(result),0.,1.)*alpha,alpha);
}
