/*
 * Xiyuan courtyard, metres, +Z up. No assets, textures or lights taken from
 * the host. Wind is supplied as a velocity in world XY, pointing downwind.
 * Transparent objects leave depth intact.
 */
import {canopy,drains,runoff} from './weatherWater.js';
const TAU = 2 * Math.PI;
const clamp = x => Math.max(0, Math.min(1, Number.isFinite(x) ? x : 0));
function randomSequence(seed) {
  return () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}

// Quarter-metre cells. R,G encode the first surface seen from above in mm,
// B contains how visible standing-water ripples are on this surface.
// Coordinates match rooms.py, gate.py, landscape.py and sports.py.
const N = 512, X0 = -64, Y0 = -24, STEP = .25;
function shelters(T, metadata) {
  const data = new Uint8Array(N*N*4);
  function box(x0,x1,y0,y1,height,wet,cover=0,slope=0) {
    const lower=cover?Math.round:Math.floor,upper=cover?Math.round:Math.ceil;
    const xa=Math.max(0,lower((x0-X0)/STEP)), xb=Math.min(N,upper((x1-X0)/STEP));
    const ya=Math.max(0,lower((y0-Y0)/STEP)), yb=Math.min(N,upper((y1-Y0)/STEP));
    for(let y=ya;y<yb;y++) for(let x=xa;x<xb;x++) {
      const i=(y*N+x)*4;
      const top=Math.round((height+slope*(X0+STEP*(x+.5)-(x0+x1)/2))*1000);
      if(top<256*data[i]+data[i+1])continue;
      data[i]=top>>8; data[i+1]=top&255;data[i+2]=Math.round(wet*255);data[i+3]=cover?255:0;
    }
  }
  box(-64,64,-24,104,0,.68);
  box(-2.23,2.23,.075,36.91,.005,1);
  box(-41,37.78,35.02,47.68,.002,.93);
  box(-12.47,12.47,47.69,54.38,.003,.94);
  box(-46.4,-4.6,.80,34.6,.018,.00);
  box(7.50,30,1,35,.018,.66);
  box(30,36.5,3,30,.018,.53);
  for (const y of [6.5,13.15,19.8,26.45]) box(31.88,34.62,y-.76,y+.76,.78,.41);
  for(const [l,r,y] of [[-4.28,-2.125,1.76],[2.122,6.78,4.92]]) {
    for(const [f,b] of [[y,9.41],[11.82,22.53],[25.108,34.64]]) box(l,r,f,b,.124,0);
  }
  for(const x of [11.7,16.28,21.72,27.54,32.008,35.406])box(x-.87,x+.87,36.43,38.44,.165,0);
  for(const [x,y] of [[-10.23,44.50],[10.17,44.94]])box(x-.925,x+.925,y-.847,y+.847,.152,0);
  for(const x of [-7.64,2.68])box(x,x+4.96,48.45,50.043,.208,0);
  for(const x of [-36.2,-31.,-22.85,-18.6])box(x-.692,x+.692,44.314,45.851,.145,0);
  for(let j=0;j<3;j++)box(-12.6,12.6,54.38+.34*j,54.72+.34*j,.12*(j+1),.25);
  box(-38.03,38.03,55.13,66.13,7.66,.46,1);
  for(const dir of [-1,1]) {
    box(dir<0?-38.03:12.42,dir<0?-12.42:38.03,47.48,55.42,7.66,.46,1);
    const x=dir*14.7;
    box(x-2.18,x+2.18,47.55,55.58,8.83,.30,1);
  }
  // Additional rooms can be included in other builds of the same campus.
  for(const r of metadata.rooms || []) {
    if(!r.origin || !Number.isFinite(r.rz) || !(r.w>0 && r.d>0 && r.h>0))continue;
    const [x,y,z]=r.origin,c=Math.cos(r.rz),d=Math.sin(r.rz);
    const a=c*r.w,b=-d*r.d,e=d*r.w,f=c*r.d;
    box(x+Math.min(0,a,b,a+b)-.10,x+Math.max(0,a,b,a+b)+.10,
        y+Math.min(0,e,f,e+f)-.1,y+Math.max(0,e,f,e+f)+.1,z+r.h+.16,.42,1);
  }
  box(3.21,7.44,-.22,4.77,3.25,.25,1);
  box(-45.29,-41.99,36.66,42.18,2.756,.18,1,.062);
  const tex=new T.DataTexture(data,N,N,T.RGBAFormat,T.UnsignedByteType);
  tex.magFilter=tex.minFilter=T.NearestFilter;tex.generateMipmaps=false;
  tex.needsUpdate=true;tex.name='weather.surface';
  return {tex,uv:new T.Vector4(1/128,1/128,.5,.1875),
    foliage:canopy(T,metadata.plants,N,X0,Y0,STEP),...drains()};
}

const header=`
uniform float uTime, uRain, uWind, uLeafWind, uIndoor, uEvening;
uniform float uSnow,uTemp,uHaze,uFlash,uDischarge,uStorm;
uniform vec2 uAir,uVelocity,uLeafVelocity,uStored;
uniform vec3 uSun;
uniform sampler2D uMap,uCanopy;
uniform highp sampler3D uFlow;
uniform float uFlowScale;
vec3 windAt(vec3 p) {
  if(uFlowScale<0.)return vec3(uVelocity,0.);
  vec3 uv=(p-vec3(-55.,-11.25,0.))/vec3(100.,90.,17.5);
  vec3 face=min(uv,1.-uv)*vec3(100.,90.,17.5);
  float inside=smoothstep(.08,2.34,min(min(face.x,face.y),face.z));
  vec3 v=(textureLod(uFlow,uv,0.).xyz*255.-128.)*uFlowScale;
  return mix(vec3(uVelocity,0.),v,inside);
}
vec3 fallVelocity(vec3 p,float speed) {
  // Finite drop inertia: integrate two upstream samples over the last fraction
  // of a second. A rising current slows the fall of small droplets.
  vec3 v=windAt(p);
  float dt=.055+min(speed,9.)*.019;
  vec3 from=p+(vec3(0.,0.,speed)-v)*dt;
  vec3 mid=windAt(from);
  vec3 high=windAt(from+(vec3(0.,0.,speed)-mid)*dt);
  return v*.37+mid*.38+high*.25;
}
const float pi2 = 6.2831853;
vec3 surfaceAt(vec2 p) {
  vec2 uv=(p-vec2(-64.,-24.))/128.;
  if(any(lessThan(uv,vec2(0.)))||any(greaterThanEqual(uv,vec2(1.))))return vec3(0.,.6,0.);
  vec4 f=texture2D(uMap,uv);
  return vec3(dot(f.rg,vec2(65.28,.255)),f.ba);
}
float rnd(float n){return fract(n*23.7+fract(n*183.34)*53.8);}
float shelter(vec2 p,float z,float speed,float seed){
  // The upstream roof casts a rain shadow. Sample a short and a longer
  // flight interval to avoid rain reappearing immediately behind a wall.
  vec3 push=fallVelocity(vec3(p,z),speed);
  vec3 wall=surfaceAt(p-push.xy*.16);
  if(wall.z>.5 && wall.x>z+.16*speed)return 0.;
  vec3 eave=surfaceAt(p-push.xy*.48);
  if(eave.z>.5 && eave.x>z+.48*speed)return 0.;
  vec4 tree=texture2D(uCanopy,(p-vec2(-64.,-24.))/128.);
  float shade=tree.r*(1.-smoothstep(tree.b*32.,max(tree.b*32.+.25,tree.g*32.),z));
  return smoothstep(shade-.08,shade+.08,seed+.05);
}
`;
const precip=`
attribute vec4 aRain;
varying vec2 vUV;
varying float vAlpha,vKind;
const float span=34.;
const float height=21.;
float speedOfDrop(){
  float diameter=.42+3.44*aRain.w*aRain.w;
  return 9.65-10.3*exp(-.6*diameter);
}
vec2 seedPos() {
  return cameraPosition.xy + mod(aRain.xy*span+uAir-cameraPosition.xy+span*.5,span)-span*.5;
}
float strength() {
  float density=smoothstep(-.03,.04,sqrt(uRain)-rnd(aRain.z));
  return density*smoothstep(0.,.027,uRain)*(1.-smoothstep(.45+.65*sqrt(uRain),.64+.65*sqrt(uRain),aRain.w));
}
void skipVertex(){gl_Position=vec4(2.,2.,2.,1.);}
`;
const rainVS=header+precip+`
void main(){
  vAlpha=0.;vKind=0.;vUV=position.xy;
  float alpha=strength();
  if(alpha<.002){skipVertex();return;}
  float low=max(-1.,cameraPosition.z-11.);
  float speed=speedOfDrop();
  float z=low+mod(aRain.z*height-uTime*speed-low,height);
  vec2 p=seedPos();
  float floorZ=surfaceAt(p).x;
  vec3 q=vec3(p,z);
  float range=distance(cameraPosition,q);
  if(z<=floorZ || range>16.65 || range<.48){skipVertex();return;}
  alpha*=shelter(p,z,speed,rnd(aRain.y));
  if(alpha<.002){skipVertex();return;}
  vec3 drive=fallVelocity(q,speed);
  vec3 direction=vec3(-drive.xy,max(.16,speed-drive.z));
  float tail=(.012+.014*aRain.w)/(1.+.024*length(drive));
  // A drop is a short shutter trace, not a line extending to the ground.
  vec3 endP=q+direction*tail;
  if(endP.z<surfaceAt(endP.xy).x){skipVertex();return;}
  q+=direction*tail*position.y;
  vec4 v=viewMatrix*vec4(q,1.);
  vec3 dv=mat3(viewMatrix)*direction;
  vec2 perp=normalize(vec2(dv.y,-dv.x)+vec2(.00001,0.));
  v.xy+=perp*(.00056+.0011*aRain.w+.00068*range)*(1.+.34*uStorm)*position.x;
  vAlpha=alpha*(1.-smoothstep(11.0,16.65,range))*smoothstep(.50,1.85,range)
        *(.23+.26*aRain.w)*(.69+.31*uRain+.21*uStorm)*(1.-.32*uEvening)*(1.-.09*uIndoor);
  gl_Position=projectionMatrix*v;
}`;

const splashVS=header+precip+`
void main(){
  vAlpha=0.;vUV=position.xy;vKind=position.z;
  float alpha=strength();
  vec2 p=seedPos();
  float dist=length(cameraPosition.xy-p);
  if(dist>8.6 || alpha<.01){skipVertex();return;}
  float speed=speedOfDrop();
  vec3 hit=surfaceAt(p);
  float t=mod(uTime*speed+hit.x-aRain.z*height,height)/speed;
  if(t>.62){skipVertex();return;}
  p-=uVelocity*t;
  vec3 under=surfaceAt(p);
  if(abs(under.x-hit.x)>.14 || abs(cameraPosition.z-hit.x)>9.){skipVertex();return;}
  alpha*=shelter(p,under.x,speed,rnd(aRain.y))*(.4+.6*aRain.w);
  vec3 q=vec3(p,under.x+.005);
  alpha*=1.-smoothstep(5.8,8.6,dist);
  alpha*=1.-.39*uEvening;
  if(position.z<.5){
    if(under.y<.02){skipVertex();return;}
    float cycle=t/(.41+.20*aRain.w);
    if(cycle>=1.){skipVertex();return;}
    float radius=.012+.109*cycle*(1.26-.24*cycle);
    q.xy+=position.xy*radius;
    vAlpha=alpha*under.y*.43*pow(1.-cycle,1.42)*smoothstep(0.,.04,t);
    gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);
  }else{
    float r=rnd(aRain.z+position.z*.953);
    float vz=.46+.43*r;
    float lift=t*(vz-4.905*t);
    if(lift<=0.){skipVertex();return;}
    float phi=aRain.x*pi2+position.z*2.09;
    q.xy+=t*(vec2(cos(phi),sin(phi))*(.16+.24*r)+windAt(q).xy*.057);
    q.z+=lift*(.49+.51*under.y);
    vec4 v=viewMatrix*vec4(q,1.);
    v.xy+=position.xy*(.00265+.00064*dist)*vec2(.74,1.32);
    vAlpha=alpha*(.31+.25*under.y)*smoothstep(0.,.016,lift);
    gl_Position=projectionMatrix*v;
  }
}`;

function fragment(code,variables=''){
  return `uniform float uEvening,uRain,uFlash,uSnow,uHaze;
  ${variables}
  void main() {
    ${code}
    #include <colorspace_fragment>
  }`;
}
const waterFS=fragment(`
  float a=vAlpha;
  vec3 color=mix(vec3(.68,.82,.94),vec3(.40,.56,.76),uEvening);
  #ifdef IMPACT
    float d=length(vUV);
    d+=.009*sin(vUV.y*14.)*cos(9.*vUV.x);
    if(vKind<.5){
      float soft=clamp(fwidth(d)*.68,.036,.23);
      float wave=1.-smoothstep(.02,.03+soft,abs(d-.82));
      float echo=1.-smoothstep(.01,.02+soft,abs(d-.53));
      a*=wave+.43*echo;
    }else{a*=1.-smoothstep(.1,1.,d);}
  #else
    a*=1.-smoothstep(.02,1.,abs(vUV.x));
    a*=pow(1.-vUV.y,.75)*smoothstep(0.,.14,vUV.y);
  #endif
  if(a<.005)discard;
  gl_FragColor=vec4(color*(1.+.79*uFlash),a);
`, 'varying vec2 vUV; varying float vAlpha,vKind;');

function meshForWeather(T,parent,name,geometry,material,isPoints=false){
  const obj=isPoints ? new T.Points(geometry,material) : new T.Mesh(geometry,material);
  obj.name='weather.'+name;obj.frustumCulled=false;obj.renderOrder=8;
  obj.raycast=()=>{};
  parent.add(obj);return obj;
}
function shower(T,root,uniforms,rng){
  // Dense clouds add fine streaks. Keep only the first layer's impact
  // particles so the splash draw remains bounded on a phone.
  const count=30200,base=10400;
  const seeds=new Float32Array(count*4);
  for(let i=0;i<seeds.length;i++)seeds[i]=rng();
  const rainAttr=new T.InstancedBufferAttribute(seeds,4);
  // Reuse the exact same space-time seeds at impact. Refill only after the
  // camera travels 2 m; the 2.4 m guard band lies outside the opacity fade.
  const localSeeds=new Float32Array(base*4);
  const localAttr=new T.InstancedBufferAttribute(localSeeds,4);
  localAttr.setUsage(T.DynamicDrawUsage);
  let cx=1e8,cy=1e8;
  function nearby(g,x,y) {
    if((x-cx)**2+(y-cy)**2<4)return;
    cx=x;cy=y;
    let n=0;
    for(let i=0;i<base*4;i+=4){
      let dx=34*seeds[i]-x,dy=34*seeds[i+1]-y;
      dx-=34*Math.round(dx/34);
      dy-=34*Math.round(dy/34);
      if(dx*dx+dy*dy>=121)continue;
      localSeeds[n++]=seeds[i];localSeeds[n++]=seeds[i+1];
      localSeeds[n++]=seeds[i+2];localSeeds[n++]=seeds[i+3];
    }
    g.instanceCount=n/4;
    localAttr.clearUpdateRanges();
    if(n)localAttr.addUpdateRange(0,n);
    localAttr.needsUpdate=true;
  }
  function geometry(isSplash) {
    const g=new T.InstancedBufferGeometry(),v=[],idx=[];
    for(let j=0;j<(isSplash?4:1);j++){
      const i=j*4,b=isSplash?-1:0;
      v.push(-1,b,j,1,b,j,1,1,j,-1,1,j);
      idx.push(i,i+1,i+2,i,i+2,i+3);
    }
    g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setIndex(idx);
    g.setAttribute('aRain',isSplash?localAttr:rainAttr);g.instanceCount=count;
    return g;
  }
  const drops=meshForWeather(T,root,'rain',geometry(false),new T.ShaderMaterial({
    vertexShader:rainVS,fragmentShader:waterFS,uniforms,
    side:T.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true,toneMapped:false}));
  const contact=meshForWeather(T,root,'impacts',geometry(true),new T.ShaderMaterial({
    vertexShader:splashVS,fragmentShader:waterFS,defines:{IMPACT:1},uniforms,
    side:T.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true,toneMapped:false}));
  return (rain,world)=>{
    drops.visible=rain>.003;
    drops.geometry.instanceCount=base+Math.round((count-base)*uniforms.uStorm.value);
    contact.visible=drops.visible&&world.z<17.9;
    if(contact.visible)nearby(contact.geometry,world.x-uniforms.uAir.value.x,world.y-uniforms.uAir.value.y);
  };
}

const leafVS=header+`
attribute vec3 aTree;
attribute vec4 aLife;
varying vec3 vColor;
varying vec2 vLeaf;
varying float vFade;
void main(){
  float seed=aLife.x;
  float clock=uTime/(15.+seed*14.)+aLife.y;
  float phase=floor(clock),age=fract(clock)*(15.+seed*14.);
  float k=rnd(seed+phase*.37),r=rnd(aLife.w+phase*.53);
  float phi=pi2*k;
  float radius=aLife.z*(.51+.43*r);
  vec3 base=aTree+vec3(radius*cos(phi),radius*sin(phi),aLife.w*(.81+.43*k));
  float air=base.z/(.75+seed*.53);
  float t=min(age,air);
  float sway=phi+t*(2.13+.81*seed);
  vec2 localWind=uFlowScale<0.?uLeafVelocity:mix(uLeafVelocity,windAt(base).xy,.81);
  vec2 drift=localWind*(t+.40*max(0.,age-air))*mix(.22,.41,seed);
  drift+=vec2(.28*sin(sway)+.18*sin(sway*.53),.29*cos(1.18*sway)+.13*sin(sway*.73));
  vec3 p=base+vec3(drift,-t/air*base.z+.096*sin(sway)*smoothstep(0.,.60,air-t));
  vec3 hit=surfaceAt(p.xy);
  vFade=0.; vLeaf=uv; vColor=vec3(0.);
  if(age>air+3. || hit.z>.5 || distance(cameraPosition,p)>30.){
    gl_Position=vec4(2.,2.,2.,1.);return;
  }
  float hop=max(0.,age-air);
  p.z+=max(0.,sin(hop*6.1))*.21*exp(-hop*.8)*smoothstep(.20,.63,uLeafWind);
  float lift=smoothstep(hit.x+.019,hit.x+.33,p.z);
  p.z=max(hit.x+.014,p.z);
  float yaw=phi+.91*t+1.03*sin(sway*.73);
  float pitch=lift*(.53*sin(sway*1.62)+.35*cos(sway*2.05));
  float roll=lift*1.12*sin(sway*2.04);
  vec3 side=vec3(cos(yaw),sin(yaw),0.);
  vec3 along=vec3(-sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch));
  vec3 normal=cross(side,along);
  side=side*cos(roll)+normal*sin(roll);
  normal=cross(side,along);
  p+=(side*position.x+along*position.y+normal*position.z)*(.80+.52*aLife.y);
  vec3 color=mix(vec3(.16,.213,.052),vec3(.56,.265,.033),r);
  float light=.58+.75*abs(dot(normal,uSun));
  vColor=color*light*(1.-.67*uEvening)*(1.-.22*uRain)*(1.+uFlash*.46);
  vFade=smoothstep(0.,.64,age)*(1.-smoothstep(air+1.6,air+3.,age));
  vFade*=(1.-smoothstep(19.,30.,distance(p,cameraPosition)))*(1.-.85*uSnow);
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`;
const leafFS=fragment(`
  if(vFade<.01)discard;
  float vein=1.-smoothstep(.014,.055,abs(vLeaf.x));
  float side=.93+.085*sign(vLeaf.x);
  float branch=.032*cos(41.*vLeaf.y-11.*abs(vLeaf.x));
  gl_FragColor=vec4(vColor*(side+branch+.21*vein),vFade);
`,'varying vec3 vColor; varying vec2 vLeaf; varying float vFade;');

function leaves(T,root,uniforms,metadata,rng){
  const all=[];
  for(const type of ['plane','willow']){
    const wide=type==='plane';
    const trees=[],life=[];
    for(const plant of metadata.plants||[]){
      if(!plant.p || plant.far || !(plant.family===type || (!plant.family && String(plant.id).startsWith(type))))continue;
      const s=plant.scale||[1,1,1];
      for(let i=0;i<(wide?2:3);i++){
        trees.push(...plant.p);
        life.push(rng(),rng(),(wide?4.6:3.3)*(s[0]||1),(wide?7.34:4.78)*(s[2]||1));
      }
    }
    if(!life.length)continue;
    const g=new T.InstancedBufferGeometry();
    const v=[],uv=[],idx=[];
    // The outline is actual geometry. The stereo silhouette survives an edge-on turn.
    const outline=wide?[[.008,-.034],[.043,-.041],[.032,-.021],[.063,.012],
                         [.036,.009],[.028,.022],[.021,.048],[.014,.039],[0,.078]]
                      :[[.001,-.069],[.006,-.048],[.010,-.014],[.009,.011],[.005,.046],[0,.072]];
    for(let i=0;i<outline.length;i++){
      const [a,b]=outline[i];
      for(const side of [-1,0,1]){
        v.push(side*a+(wide?0:.008*Math.sin(21*b)),b,Math.abs(side)*a*.145+.004*Math.cos(33*b));
        uv.push(side,i/outline.length);
      }
      if(i) for(let j=0;j<2;j++){
        const k=(i-1)*3+j;
        idx.push(k,k+1,k+3,k+1,k+4,k+3);
      }
    }
    g.setAttribute('position',new T.Float32BufferAttribute(v,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);
    g.setAttribute('aTree',new T.InstancedBufferAttribute(new Float32Array(trees),3));
    g.setAttribute('aLife',new T.InstancedBufferAttribute(new Float32Array(life),4));g.instanceCount=life.length/4;
    all.push(meshForWeather(T,root,type, g,new T.ShaderMaterial({
      vertexShader:leafVS,fragmentShader:leafFS,uniforms,side:T.DoubleSide,
      transparent:true,depthWrite:false,forceSinglePass:true,toneMapped:false,
    })));
  }
  return z=>{for(const o of all)o.visible=z<36;};
}

function pollen(T,root,uniforms,rng){
  const g=new T.BufferGeometry(),v=[];
  for(let j=0;j<188;j++)v.push(rng(),rng(),rng());
  g.setAttribute('position',new T.Float32BufferAttribute(v,3));
  const obj=meshForWeather(T,root,'pollen',g,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,toneMapped:false,
    vertexShader:header+`
      varying float vDust;
      void main(){
        float w=uTime*.40+position.x*19.;
        vec3 phase=position*10.+vec3(sin(w)*.13,cos(w*.86)*.18,sin(.72*w)*.15);
        phase.xy+=uAir*.43;
        vec3 v=mod(phase-cameraPosition+5.,10.)-5.;
        vec3 p=cameraPosition+v;
        float dist=length(v);
        float sunSide=max(0.,dot(normalize(v),uSun));
        vDust=(.08+.31*pow(sunSide,3.))*(1.-smoothstep(2.5,5.,dist))*smoothstep(.52,1.35,dist);
        vDust*=smoothstep(0.,.49,p.z-surfaceAt(p.xy).x)*(1.-uRain)*(1.-uSnow)*(1.-uHaze)*(1.-uEvening)*(1.-uIndoor);
        vDust*=.69+.31*sin(4.*w);
        gl_PointSize=1.+1.45*position.y;
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }`,
    fragmentShader:fragment(`
      float a=vDust*(1.-smoothstep(.06,.5,length(gl_PointCoord-.5)));
      gl_FragColor=vec4(.99,.86,.58,a);
    `,'varying float vDust;')
  }),true);
  return (z,rain,indoor,evening)=>{obj.visible=z<15 && rain<.94 && indoor<.96 && evening<.97;};
}

// A body, short neck, tail and a jointed pair of swept wings. Four slightly
// offset trajectories share one geometry and draw call.
function flight(T,root,uniforms){
  const g=new T.BufferGeometry(),verts=[],attrs=[],faces=[];
  for(let j=0;j<4;j++){
    const push=(x,y,z,flex=0,tone=.65)=>{
      verts.push(x,y,z);attrs.push(j,flex,tone);return verts.length/3-1;
    };
    const p=verts.length/3;
    const sections=[[-.146,.009,-.012],[-.074,.039,.001],[.032,.049,.015],
                    [.090,.024,.034],[.114,.027,.058],[.145,.018,.051],[.184,.002,.038]];
    for(let k=0;k<sections.length;k++){
      const [x,r,z]=sections[k];
      for(let i=0;i<8;i++){
        const a=TAU*i/8;
        push(x,r*Math.cos(a),z+r*Math.sin(a),0,.71-.25*Math.sin(a));
        if(k){
          const q=p+(k-1)*8+i,n=p+(k-1)*8+(i+1)%8;
          faces.push(q,n,q+8,n,n+8,q+8);
        }
      }
    }
    const t=push(-.075,0,0);
    faces.push(t,push(-.213,-.065,-.012),push(-.205,.065,-.012));
    for(const side of [-1,1]){
      let last;
      for(const [d,x1,x2,h] of [[.01,.07,-.088,.03],[.114,.083,-.093,.072],
              [.201,.047,-.085,.075],[.272,-.014,-.108,.062],[.344,-.104,-.126,.031]]){
        const a=push(x1,d*side,h,d,.60),b=push(x2,d*side,h-.012,d,.34);
        if(last)faces.push(last[0],a,b,last[0],b,last[1]);
        last=[a,b];
      }
    }
  }
  g.setAttribute('position',new T.Float32BufferAttribute(verts,3));
  g.setAttribute('aBird',new T.Float32BufferAttribute(attrs,3));g.setIndex(faces);
  const obj=meshForWeather(T,root,'birds',g,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,toneMapped:false,
    vertexShader:header+`
      attribute vec3 aBird;
      varying float vAlpha,vTone;
      mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
      void main(){
        float id=aBird.x, period=51.;
        float pass=floor((uTime+6.)/period);
        float t=mod(uTime+6.,period)-id*.245-.11*sin(id*3.81);
        float signX=mod(pass,2.)>.5?-1.:1.;
        float freq=4.1+.31*id;
        float phase=t*freq*pi2+id*2.47;
        float flap=smoothstep(-.32,.39,cos(2.72*t+.67*id)+.20*sin(t+id));
        vec3 local=position;
        float d=aBird.y;
        if(d>.0){
          float inner=.09+.63*flap*sin(phase);
          float tip=.04+.79*flap*sin(phase-.70);
          vec2 wing=rot(inner)*vec2(min(d,.153),0.)+rot(tip)*vec2(max(0.,d-.153),0.);
          local.z+=wing.y;
          local.y=sign(position.y)*wing.x;
        }
        float turn=.36*t+.25*id+pass;
        local.yz=rot(-.16*sin(turn))*local.yz;
        local.xy=rot(atan(3.4*cos(turn),signX*8.74))*local.xy;
        vec3 p=vec3(signX*(8.74*t-83.),35.+10.*sin(turn)+2.13*id+1.93*sin(id*4.06)+11.*sin(pass*1.71),
                    25.+.52*id+1.01*sin(id*1.91)+1.54*cos(.68*t+id*.23)+.029*sin(phase)*flap)+local;
        vAlpha=smoothstep(0.,1.9,t)*(1.-smoothstep(16.,18.7,t))*(1.-uEvening)*(1.-uRain);
        vAlpha*=(1.-uSnow)*(1.-uHaze)*(1.-smoothstep(.31,.68,uWind));
        if(id>3.1-mod(pass,3.))vAlpha=0.;
        vTone=aBird.z;
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }`,
    fragmentShader:fragment('gl_FragColor=vec4(vec3(.082,.094,.101)*vTone,vAlpha);',
      'varying float vAlpha,vTone;')
  }));
  return (t,rain,evening)=>{obj.visible=(t+6)%51<19.5 && rain<.95 && evening<.97;};
}

// Subpixel snow and blowing mist use point sprites. Their trajectories live in
// world space; rotation of the view changes only the projected size.
function suspended(T,root,u,rng){
  function points(name,n,vs,fs){
    const g=new T.BufferGeometry(),a=new Float32Array(3*n);
    for(let i=0;i<a.length;i++)a[i]=rng();
    g.setAttribute('position',new T.BufferAttribute(a,3));
    return meshForWeather(T,root,name,g,new T.ShaderMaterial({uniforms:u,vertexShader:header+vs,
      fragmentShader:fs,transparent:true,depthWrite:false,toneMapped:false}),true);
  }
  const snow=points('snow',12600,`
    varying vec3 vFlake;
    void main(){
      vFlake=vec3(0.);
      float seed=rnd(position.x),spin=position.z*pi2+uTime*(1.07+.60*seed);
      float rate=smoothstep(-.03,.04,sqrt(uSnow)-rnd(position.y));
      float size=.0033+.009*seed*seed;
      float speed=.52+.93*position.y+.16*smoothstep(-2.,2.,uTemp);
      float gust=.7+.8*position.x;
      vec2 swing=vec2(cos(spin*gust),sin(spin*1.21))*(.19+.15*seed);
      vec3 a=vec3(position.xy*17.+uAir+swing,position.z*17.-uTime*speed+.067*sin(spin*2.));
      vec3 p=mod(a-cameraPosition+8.5,17.)-8.5+cameraPosition;
      vec3 nearFlow=windAt(p);
      vec3 shear=clamp(nearFlow-vec3(uVelocity,0.),vec3(-6.),vec3(6.));
      p+=shear*(.14+.075*sin(spin*.33));
      float d=distance(p,cameraPosition);
      float ground=surfaceAt(p.xy).x;
      if(d<.27 || d>8.45 || p.z<=ground+.004 || rate<.003){
        gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;return;
      }
      rate*=shelter(p.xy,p.z,speed,rnd(position.z+.14));
      float a0=rate*(.48+.45*seed)*(.83+.17*cos(spin*1.43));
      a0*=smoothstep(.27,.91,d)*(1.-smoothstep(5.8,8.45,d));
      a0*=smoothstep(0.,.075,p.z-ground);
      vFlake=vec3(a0,spin,seed);
      vec4 v=viewMatrix*vec4(p,1.);
      gl_Position=projectionMatrix*v;
      gl_PointSize=clamp(1.33+size*projectionMatrix[1][1]*440./max(.42,-v.z),1.25,14.);
    }`,fragment(`
      vec2 q=2.*gl_PointCoord-1.;
      float angle=atan(q.y,q.x)+vFlake.y;
      float r=length(q)*(.96+.12*sin(angle*6.)+.068*sin(angle*3.));
      float a=vFlake.x*(1.-smoothstep(.12,1.,r));
      if(a<.008)discard;
      vec3 ice=mix(vec3(.86,.92,.99),vec3(.31,.47,.71),uEvening);
      gl_FragColor=vec4(ice*(.93+.22*vFlake.z+uFlash*.58),a);
    `,'varying vec3 vFlake;'));
  // A small amount of moving low-level spray complements distance fog in the
  // host shader. Its soft edges and ground checks keep it out of classrooms.
  const mist=points('spindrift',318,`
    varying vec2 vMist;
    void main(){
      vec2 xy=mod(position.xy*17.+uAir*.24-cameraPosition.xy+8.5,17.)-8.5+cameraPosition.xy;
      vec3 surface=surfaceAt(xy);
      float phase=uTime*(.49+.3*position.z)+position.z*17.;
      float life=.5+.5*sin(phase);
      float h=.11+position.z*(.75+1.78*uHaze)+.19*life;
      vec3 p=vec3(xy,surface.x+h);
      float d=distance(cameraPosition,p);
      vMist=vec2(0.);
      if(d>8.38||d<1.2||surface.z>.5){
        gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;return;
      }
      float fade=(1.-smoothstep(6.,8.38,d))*smoothstep(1.2,2.6,d);
      vMist=vec2((.032*uStorm+.026*uHaze+.03*uWind*uSnow)*fade*life,phase);
      vec4 v=viewMatrix*vec4(p,1.);
      gl_Position=projectionMatrix*v;
      gl_PointSize=clamp((.89+.83*position.x)*495./max(1.,-v.z),4.,202.);
    }`,fragment(`
      vec2 q=gl_PointCoord*2.-1.;
      q.y=q.y*1.46+.16*sin(q.x*4.+vMist.y);
      float a=vMist.x*(1.-smoothstep(.02,1.,length(q)));
      if(a<.002)discard;
      gl_FragColor=vec4(mix(vec3(.61,.73,.79),vec3(.59,.54,.42),uHaze)*(1.-.62*uEvening+.66*uFlash),a);
    `,'varying vec2 vMist;'));
  return z=>{
    snow.visible=u.uSnow.value>.005;
    mist.visible=z<9.1 && (u.uStorm.value>.012||u.uHaze.value>.04||u.uWind.value*u.uSnow.value>.08);
  };
}

// Lower bounds of the Beaufort intervals, expressed in metres per second.
const floors=[.3,1.6,3.4,5.5,8.,10.8,13.9,17.2,20.8,24.5,28.5,32.7];
export function forceOfWind(speed){
  let i=0;while(i<floors.length&&speed>=floors[i])i++;
  return i;
}

export function createWeather({THREE:T,scene,camera,metadata={}}){
  const field=shelters(T,metadata),rng=randomSequence(0x74fad1);
  const group=new T.Group();group.name='weather';scene.add(group);
  const uniforms={
    uFlow:{value:null},uFlowScale:{value:-1},
    uTime:{value:0},uWind:{value:0},uLeafWind:{value:0},uRain:{value:0},uIndoor:{value:0},uEvening:{value:0},
    uSnow:{value:0},uHaze:{value:0},uFlash:{value:0},uStorm:{value:0},uTemp:{value:18},
    uMap:{value:field.tex},uSun:{value:new T.Vector3(.25,-.38,.89).normalize()},
    uCanopy:{value:field.foliage},uAir:{value:new T.Vector2()},uVelocity:{value:new T.Vector2()},
    uLeafVelocity:{value:new T.Vector2()},uStored:{value:new T.Vector2()},uDischarge:{value:0}
  };
  field.windAtTen=new T.Vector2();
  const rainMesh=shower(T,group,uniforms,rng);
  const falling=leaves(T,group,uniforms,metadata,rng);
  const dust=pollen(T,group,uniforms,rng);
  const birds=flight(T,group,uniforms);
  const flakes=suspended(T,group,uniforms,rng);
  const water=runoff(T,group,uniforms,rng,field,header,meshForWeather);
  const world=new T.Vector3(),nearWind=new T.Vector2();
  let first=true,disposed=false;
  function update(dt,{time,wind=0,windVector,rain=0,precip,snow=0,temperature=16,field:velocityGrid,
                      indoor=0,evening=0,sun,flash=0,haze=0}={}){
    if(disposed)return;
    const step=Math.max(0,Number.isFinite(dt)?dt:0);
    const mix=first?1:1-Math.exp(-step*3.7);
    const damp=(slot,t)=>slot.value+=(clamp(t)-slot.value)*mix;
    const prev=uniforms.uTime.value;
    const t=uniforms.uTime.value=Number.isFinite(time)?time:prev+step;
    const elapsed=first?0:Math.max(0,Math.min(step,t-prev));
    const e=damp(uniforms.uEvening,evening),i=damp(uniforms.uIndoor,indoor);
    const temp=uniforms.uTemp.value=Number.isFinite(temperature)?temperature:16;
    const intensity=Number.isFinite(precip);
    let rr=clamp(rain),sr=clamp(snow);
    if(intensity && rr+sr<.001){sr=clamp((2.-temp)/3.);rr=1.-sr;}
    const liquid=field.rainRate=intensity?Math.max(0,precip)*rr/(rr+sr):rr*52;
    const solid=field.snowRate=intensity?Math.max(0,precip-liquid):sr*4;
    const r=damp(uniforms.uRain,intensity?Math.pow(-Math.expm1(-liquid/28),.67):rr);
    const s=damp(uniforms.uSnow,intensity?Math.pow(-Math.expm1(-solid/3.2),.77):sr);
    damp(uniforms.uStorm,(liquid-25)/58);
    damp(uniforms.uHaze,haze);
    uniforms.uFlash.value=clamp(flash);
    const w=field.windAtTen;
    if(Number.isFinite(windVector?.x)&&Number.isFinite(windVector?.y))w.copy(windVector);
    else w.set(5.3,1.325).multiplyScalar(clamp(wind));
    const speed=w.length();
    field.beaufort=forceOfWind(speed);
    damp(uniforms.uWind,Math.max(wind,field.beaufort/12));
    const relaxed=first?1:-Math.expm1(-elapsed*.41);
    uniforms.uLeafWind.value+=(uniforms.uWind.value-uniforms.uLeafWind.value)*relaxed;
    // Drag below ten metres. The caller supplies the gusts. Integrating the
    // velocity preserves continuity when gusts turn or reverse direction.
    const velocity=uniforms.uVelocity.value;
    camera.getWorldPosition(world);
    const drag=.62+.12*clamp((world.z-2)/8);
    uniforms.uFlow.value=velocityGrid?.texture||null;
    uniforms.uFlowScale.value=velocityGrid?.available?velocityGrid.scale:-1;
    if(velocityGrid?.available){
      const sky=velocityGrid.sky;
      nearWind.set(sky.x,sky.y).lerp(w,.17+.50*i);
    }else nearWind.copy(w).multiplyScalar(drag);
    velocity.lerp(nearWind,first?1:-Math.expm1(-elapsed*5.2));
    uniforms.uLeafVelocity.value.lerp(w,relaxed);
    const air=uniforms.uAir.value;
    air.addScaledVector(velocity,elapsed);
    air.x%=1700;air.y%=1700;
    if(sun?.isVector3)uniforms.uSun.value.copy(sun).normalize();
    rainMesh(r,world);falling(world.z);
    const weather=clamp(1.7*(r+s)+uniforms.uHaze.value);
    dust(world.z,weather,i,e);birds(t,weather,e);
    flakes(world.z);
    water(elapsed,liquid,world,first);
    first=false;
  }
  function dispose(){
    if(disposed)return;
    disposed=true;
    group.removeFromParent();
    for(const o of group.children){o.geometry.dispose();o.material.dispose();}
    group.clear();field.tex.dispose();field.foliage.dispose();
  }
  update(0,{time:0});first=true;
  return {update,dispose,shelters:field.tex,surface:field};
}
