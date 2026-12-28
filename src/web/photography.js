// Native-depth contact shading, highlight diffusion and a thin-lens readout.
// The material shader returns display-referred RGB. All passes explicitly
// preserve that transfer function, including the water composite.
import * as T from 'three'
const vertex='out vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}'
const base=`
 in vec2 st;
 uniform sampler2D colorFrame,depthFrame,lightVeil,contact;
 uniform vec2 px,focal,nearFar;
 uniform float grain,shade,glare,focus,aperture,contrast,quality;
 out vec4 finalPixel;
 float zAt(vec2 p){
  float d=textureLod(depthFrame,p,0.).r;
  return nearFar.x/max(1.-d*nearFar.y,.00001);
 }
 float softNoise(vec2 p){
  return fract(52.982*.9999*fract(dot(p,vec2(.06711056,.00583715))));
 }
 vec3 pos(vec2 p){float d=zAt(p);return vec3((2.*p-1.)*d*focal,-d);}
 float luma(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
`
const contactSource=base+`
 void main(){
  vec3 p=pos(st);
  float z=-p.z;
  if(z>44.){
   finalPixel=vec4(1.);
   return;
  }
  vec2 x=vec2(px.x,0.),y=vec2(0.,px.y);
  vec3 mL=p-pos(st-x),mR=pos(st+x)-p,mB=p-pos(st-y),mT=pos(st+y)-p;
  vec3 ax=abs(mL.z)<abs(mR.z)?mL:mR;
  vec3 ay=abs(mB.z)<abs(mT.z)?mB:mT;
  vec3 crossN=cross(ax,ay);
  vec3 N=crossN*inversesqrt(max(1.e-20,dot(crossN,crossN)));
  float pixel=2.*focal.y*px.y*z;
  float radius=clamp(.09+.084*z,.083,.79);
  float steps=quality>1.5?16.:11.;
  float reach=clamp(radius/pixel,3.,64.);
  float seed=softNoise(floor(gl_FragCoord.xy));
  float a=6.283185*seed;
  vec2 D=vec2(cos(a),sin(a));
  float obscurance=0.;
  for(int i=0;i<16;i++){
   float j=(float(i)+.45)/steps;
   if(j>=1.)break;
   float r=1.7+j*j*reach;
   vec2 at=st+floor(D*r+.5)*px;
   vec3 delta=pos(at)-p;
   float len2=dot(delta,delta);
   float range=max(.0,1.-len2/(radius*radius));
   float horizon=max(0.,dot(N,delta)-(.35*pixel+.00024));
   float contribution=max(.0,horizon*inversesqrt(len2+.0000006)-.064);
   obscurance+=contribution*range*range;
   D=mat2(-.737368878,.675490294,-.675490294,-.737368878)*D;
  }
  float nearMat=1.-smoothstep(.4,2.75,z);
  float ao=exp(-obscurance*(2.45+.95*nearMat)/steps);
  finalPixel=vec4(vec3(ao),1.);
 }
`
const halation=base+`
 void main(){
  vec3 glow=vec3(0.);
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
   vec3 c=textureLod(colorFrame,st+px*vec2(float(x),float(y))*1.67,0.).rgb;
   float l=luma(c);
   glow+=smoothstep(.64,.966,l)*c*max(.075,l-.58);
  }
  finalPixel=vec4(glow*.111111,1.);
 }
`
const finish=base+`
 float weight(vec2 p,float z){return 1./(1.+abs(z-zAt(p))*545./max(1.,z));}
 vec3 radiance(vec2 p){return textureLod(colorFrame,p,0.).rgb;}
 float lens(float d){return abs(1.-focus/max(d,.062))*aperture;}
 void main(){
  float z=zAt(st);
  vec3 c=radiance(st);
  float blur=clamp(lens(z),0.,21.);
  vec2 X=vec2(px.x,0.),Y=vec2(0.,px.y);
  vec3 E=radiance(st+X),W=radiance(st-X),N=radiance(st+Y),S=radiance(st-Y);
  if(blur>.82){
   const float count=24.;
   vec2 D=vec2(.782,.623);
   float wt=1.;
   for(int j=0;j<24;j++){
    float r=sqrt((float(j)+.66)/count)*blur;
    vec2 at=st+D*px*r;
    float d=zAt(at);
    float amount=d>z?1.:smoothstep(r*.42,r*1.05,lens(d));
    vec3 a=radiance(at);
    amount*=.94+.61*smoothstep(.72,.94,luma(a));
    c+=a*amount;
    wt+=amount;
    D=mat2(-.737368878,.675490294,-.675490294,-.737368878)*D;
   }
   c/=wt;
  }else{
   vec3 mu=(E+W+N+S)*.25;
   vec3 noise=max(max(abs(E-W),abs(N-S)),abs(c-mu));
   float edge=luma(noise);
   vec3 sharpen=clamp((c-mu)*.236,-.027,.027);
   c+=sharpen*(1.-smoothstep(.10,.39,edge));
  }
  float AO=1.;
  if(shade>.001&&z<44.){
   float sum=textureLod(contact,st,0.).r*1.42,w=1.42;
   for(int i=0;i<8;i++){
    vec2 q=vec2(float(i%3)-1.,float(i/3)-1.);
    if(i==4)q=vec2(1.);
    vec2 p=st+q*px*1.28;
    float contrib=weight(p,z);
    sum+=textureLod(contact,p,0.).r*contrib;
    w+=contrib;
   }
   AO=mix(1.,max(.43,sum/w),shade*(1.-smoothstep(19.,44.,z)));
  }
  c*=AO;
  vec3 glow=textureLod(lightVeil,st,1.28).rgb*.42+textureLod(lightVeil,st,2.86).rgb*.37+textureLod(lightVeil,st,4.62).rgb*.21;
  c+=glow*glare*(1.-c*.47);
  vec2 t=2.*st-1.;
  float R=dot(t,t)*.49;
  c*=1.-.12*R*R-.028*R;
  // Small S-curve around the display midtones, preserving near-white signage.
  c+=contrast*c*(1.-c)*(2.*c-1.);
  c+=vec3((softNoise(gl_FragCoord.xy)-.5)*grain);
  finalPixel=vec4(clamp(c,0.,1.),1.);
 }
`
const meterShader=base+`
 void main(){
  vec3 c=vec3(0.);
  for(int i=0;i<5;i++){
   float a=float(i)*2.399963;
   vec2 d=vec2(cos(a),sin(a))*sqrt(float(i))*.0118;
   c+=textureLod(colorFrame,st+d,0.).rgb;
  }
  finalPixel=vec4(c*.2,1.);
 }
`
// Invert the monotone display curve to recover a robust linear luminance.
// Weight the subject near the centre. Preserve dark nights and bright snow.
function measure(samples,w,h,iris){
 let log=0,mass=0
 for(let j=0,p=0;j<h;j++)for(let i=0;i<w;i++,p+=4){
  const l=(samples[p]*.2126+samples[p+1]*.7152+samples[p+2]*.0722)/255
  const y=Math.pow(Math.max(.035,Math.min(.957,(l+.035)/1.082)),1/.525)
  const a=1.65-y*1.62,b=.74-1.445*y,c=-.487*y
  const energy=(-b+Math.sqrt(b*b-4*a*c))/(2*a)
  const r2=((i+.5)/w-.5)**2+((j+.5)/h-.475)**2
  let weight=(.10+Math.exp(-6.4*r2))*(l>.965?.25:l<.03?.27:1.)
  log+=weight*Math.log(Math.min(.73,Math.max(.021,energy)))
  mass+=weight
 }
 return Math.exp(log/mass)/Math.max(.1,iris)
}
const plane=new T.PlaneGeometry(2,2)
export function photography(renderer,camera){
 const graph=new T.Scene(),view=new T.Camera(),quad=new T.Mesh(plane)
 quad.frustumCulled=false;graph.add(quad)
 const u={}
 for(const k of ['colorFrame','depthFrame','lightVeil','contact','quality','grain','glare','shade','contrast','focus','aperture'])u[k]={value:null}
 for(const k of ['px','focal','nearFar'])u[k]={value:new T.Vector2()}
 const pass=fs=>new T.ShaderMaterial({uniforms:u,vertexShader:vertex,fragmentShader:fs,glslVersion:T.GLSL3,
     toneMapped:false,depthWrite:false,depthTest:false,blending:T.NoBlending})
 const visibility=pass(contactSource),glow=pass(halation),end=pass(finish),meter=pass(meterShader)
 const sw=22,sh=14,reading=make(sw,sh),values=new Uint8Array(sw*sh*4)
 let busy=false,next=0
 const size=new T.Vector2()
 let capture=null,air=null,ao=null,mixed=null,input=null,stored=-1
 const settings={quality:1,grain:.006,glare:.153,shade:.78,contrast:.285,focus:4,aperture:0}
 function make(w,h,opt={}){
  return new T.WebGLRenderTarget(w,h,{depthBuffer:false,stencilBuffer:false,magFilter:T.LinearFilter,minFilter:T.LinearFilter,...opt})
 }
 function targets(q){
  renderer.getDrawingBufferSize(size)
  let w=size.x,h=size.y
  if(capture&&capture.width===w&&capture.height===h&&stored===q)return
  for(const t of [capture,ao,air,mixed])t?.dispose()
  mixed=null;stored=q
  const samples=Math.min(renderer.capabilities.maxSamples,q>=2?4:2)
  capture=make(w,h,{samples,depthBuffer:true,depthTexture:new T.DepthTexture(w,h,T.UnsignedIntType)})
  const density=q>1?1:.667
  ao=make(Math.ceil(w*density),Math.ceil(h*density),{format:T.RedFormat})
  air=make(Math.ceil(w*.234),Math.ceil(h*.234),{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
  u.px.value.set(1/w,1/h)
 }
 function execute(mat,target){
  quad.material=mat
  renderer.setRenderTarget(target)
  renderer.render(graph,view)
 }
 function draw(style,world,liquid,water,frame,dt,options){
  const quality=settings.quality
  const surface=liquid.prepare(water,{quality})
  if(quality===0){
   style.draw(world,frame,dt,{...options,target:surface})
   if(surface)liquid.draw(water,{seconds:options.seconds,quality})
   return
  }
  targets(quality)
  input=surface||capture
  style.draw(world,frame,dt,{...options,target:input})
  const calls=renderer.info.render.calls,triangles=renderer.info.render.triangles
  if(surface){
   mixed??=make(size.x,size.y)
   liquid.draw(water,{seconds:options.seconds,quality,output:mixed})
  }
  for(const k of Object.keys(settings))u[k].value=settings[k]
  u.focal.value.set(1/camera.projectionMatrix.elements[0],1/camera.projectionMatrix.elements[5])
  u.nearFar.value.set(camera.near,1-camera.near/camera.far)
  u.colorFrame.value=(surface?mixed:input).texture;u.depthFrame.value=input.depthTexture
  u.contact.value=null;u.lightVeil.value=null
  if(options.autoEV!==false&&!busy&&(options.change||options.seconds>=next)&&renderer.readRenderTargetPixelsAsync){
   const iris=style.u.exposure.value,epoch=style.epoch
   busy=true;next=options.seconds+.141
   execute(meter,reading)
   renderer.readRenderTargetPixelsAsync(reading,0,0,sw,sh,values).then(()=>{
    style.meter(measure(values,sw,sh,iris),iris,epoch)
   }).catch(()=>{next=Infinity}).finally(()=>busy=false)
  }
  if(settings.shade>.001)execute(visibility,ao)
  execute(glow,air)
  u.contact.value=ao.texture;u.lightVeil.value=air.texture
  execute(end,null)
  return {calls,triangles}
 }
 return {draw,settings}
}
