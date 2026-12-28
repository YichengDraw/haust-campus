/* Drainage geometry and runoff volume use the same outlet data.
 * Building coordinates correspond to rooms.py and architecture.drain().
 * Volumes in litres, flow in L/s, horizontal areas in m². */
export function drains(){
  const outlets=[],grates=[];
  for(const sign of [-1,1]){
    for(const face of [-1,1]){
      const south=face<0;
      const xs=south?[12.875,20.95,29.315,37.645]:[8.4,16.8,25.2,33.6];
      const y=south?47.291:66.308;
      xs.forEach((x,i)=>{
        // The two wings drain south and the unbroken back roof drains north.
        const w=i===0?(south?12.6:0):.5*(xs[i-1]+x);
        const e=i===3?37.8:.5*(xs[i+1]+x);
        const area=(e-w)*(south?7.70:10.50);
        outlets.push({x:sign*x,y,z:.127,face,area,flow:0,landingX:sign*x,landingY:y});
      });
    }
    for(const y of [3.5,18.,32.3])grates.push({x:sign*1.9,y});
  }
  return {outlets,grates};
}

export function canopy(T,plants,size,x0,y0,step){
  // RGBA: interception, top and lower edge / 32m, relative drip propensity.
  // A mottled footprint leaves light gaps and room for windblown rain.
  const data=new Uint8Array(size*size*4);
  for(const a of plants||[]){
    const kind=a.family||String(a.id).replace(/^far_/,'').replace(/[0-9]/g,'');
    const spec=kind==='willow'?[3.35,10.72,3.27,.65,.87]:
               kind==='plane'?[4.48,13.78,5.21,.74,.73]:
               kind==='cypress'?[.92,6.66,1.29,.81,.45]:null;
    if(!spec||!a.p)continue;
    let [cx,cy,cz]=a.p;
    const s=a.scale||[1,1,1],rz=a.q?2*Math.atan2(a.q[2],a.q[3]):0;
    if(kind==='willow'){cx+=.52*Math.cos(rz);cy+=.52*Math.sin(rz);}
    const rx=spec[0]*s[0],ry=spec[0]*s[1];
    const left=Math.max(0,Math.floor((cx-x0-rx*1.15)/step));
    const low=Math.max(0,Math.floor((cy-y0-ry*1.15)/step));
    const right=Math.min(size,Math.ceil((cx-x0+rx*1.15)/step));
    const high=Math.min(size,Math.ceil((cy-y0+ry*1.15)/step));
    for(let y=low;y<high;y++)for(let x=left;x<right;x++){
      const dx=(x0+(x+.5)*step-cx)/rx,dy=(y0+(y+.5)*step-cy)/ry;
      const f=Math.sin(12*dx-5*dy+rz)*Math.sin(8*dy+rz);
      const r=Math.hypot(dx,dy)+.092*f+.046*Math.sin(14*dy+2*dx);
      if(r>=1)continue;
      const i=4*(x+size*y);
      const h=cz+s[2]*(spec[1]-(kind==='cypress'?5.2:3.3)*r*r);
      const b=cz+s[2]*(spec[2]+.53*f);
      const shield=spec[3]*Math.min(1,(1-r)*3.9)*(.83+.17*Math.sin(x*4.7+y*1.57));
      data[i]=Math.round(255-(255-data[i])*(1-shield));
      data[i+1]=Math.max(data[i+1],Math.round(h*255/32));
      data[i+2]=Math.min(data[i+2]||255,Math.max(0,Math.round(b*255/32)));
      data[i+3]=Math.max(data[i+3],Math.round(255*spec[4]));
    }
  }
  const tex=new T.DataTexture(data,size,size,T.RGBAFormat,T.UnsignedByteType);
  tex.name='weather.foliage';tex.minFilter=tex.magFilter=T.LinearFilter;
  tex.generateMipmaps=false;tex.needsUpdate=true;
  return tex;
}

const pipeVS=`
attribute vec4 aPipe;
attribute vec4 aFlow;
varying float vAlpha;
varying vec2 vUV;
varying float vDrops;
void main(){
  float t=position.y; float angle=position.x;
  float flow=aPipe.w*uDischarge;
  float r=sqrt(.001*flow/(3.14159*aFlow.x));
  float vy=aFlow.x;
  float travel=aFlow.y;
  vAlpha=0.;vUV=position.xy;vDrops=position.z;
  if(flow<.003||length(aPipe.xy-cameraPosition.xy)>16.){
    gl_Position=vec4(2.,2.,2.,1.);return;
  }
  vec3 q=vec3(aPipe.xy,aFlow.z);
  float seed=aFlow.w;
  float glint=sin(uTime*53.+seed*38.-t*7.);
  if(position.z<.5){
    float age=t*travel*1.11;
    float churn=sin(angle*4.+2.3*glint+t*13.)*.11+cos(3.*angle-17.*t+seed-.83*glint)*.085;
    float spread=r*(1.+.075*glint+churn*(.58+t));
    q.x+=spread*((1.21+.29*t)*cos(angle)+.136*glint*t);
    q.y+=aPipe.z*(vy*age-.004+spread*.66*sin(angle)*t);
    q.z+=spread*sin(angle)*(1.-.52*t)-4.905*age*age;
    vAlpha=smoothstep(.003,.027,flow)*(.31+.28*abs(cos(angle))+.082*glint);
  }else if(position.z>99.){
    q.xy+=position.xy*vec2(.074,.095)*(.46+26.*r);
    q.y+=aPipe.z*(vy*travel-.004);
    q.z=.0075;
    vAlpha=smoothstep(.004,.044,flow)*.56;
  }else{
    // Scattered secondary droplets fan out after the jet hits the pavement.
    float k=position.z;
    float dt=fract(uTime*(3.35+1.12*rnd(k))+seed+4.1*rnd(k+seed))*.216;
    float dx=rnd(k+seed+.24)*2.-1.;
    float elevation=dt*(.40+.64*rnd(k*.733)-4.905*dt);
    q.x+=dt*dx*(.67+.42*rnd(k));
    q.y+=aPipe.z*(vy*travel+dt*(.19+.49*rnd(k+2.)));
    q.z=.007+max(0.,elevation);
    q.xy+=windAt(q).xy*dt*dt*.048;
    vec4 v=viewMatrix*vec4(q,1.);
    v.xy+=position.xy*vec2(.00155,.00245)*(1.+r*18.);
    vAlpha=smoothstep(.003,.056,flow)*smoothstep(0.,.014,elevation);
    gl_Position=projectionMatrix*v;
    return;
  }
  gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);
}`;
const pipeFS=`
  varying float vAlpha,vDrops;
  varying vec2 vUV;
  uniform float uTime,uEvening,uFlash;
  void main(){
    float a=vAlpha;
    vec3 color=vec3(.84,.92,1.);
    if(vDrops>99.){
      float phi=atan(vUV.y,vUV.x);
      float d=length(vUV)*(.90+.065*sin(8.*phi+.81*sin(17.*uTime))+.075*sin(14.*phi+.12*uTime));
      float wave=.5+.5*sin(42.*d-22.*uTime+sin(phi*6.));
      float froth=smoothstep(.18,.63,sin(32.*vUV.x+cos(22.*uTime-vUV.y*39.))*cos(43.*vUV.y-18.*uTime));
      a*=((.65+froth)*exp(-d*d*8.)+.55*pow(wave,5.)*(1.-smoothstep(.2,.94,d)));
    }else if(vDrops>.0){
      a*=1.-smoothstep(.13,1.,length(vUV));
    }else{
      float ripple=sin(33.*vUV.y-uTime*23.+vUV.x*6.);
      float s=sin(vUV.x*3.+vUV.y*1.7+.26*sin(vUV.y*10.-uTime*32.)+.125*ripple);
      float shine=pow(abs(s),12.);
      color=mix(vec3(.067,.15,.17),vec3(.84,.94,.99),shine+.16*ripple+.06);
      a*=.86+.24*shine;
    }
    if(a<.004)discard;
    gl_FragColor=vec4(color*(1.-.61*uEvening+.55*uFlash),a);
    #include <colorspace_fragment>
  }`;

// Gravity-fed water coming off an edge and delayed drips shed by wet foliage.
const dropVS=`
attribute vec4 aSource;
attribute vec4 aCycle;
varying float vAlpha;
varying vec2 vUV;
void main(){
  vUV=position.xy;vAlpha=0.;
  bool leaf=aSource.w>.5;
  float supply=leaf?uStored.y:uStored.x;
  float r=aCycle.x;
  float f=smoothstep(r-.035,r+.035,supply);
  if(supply<.007 || f<.01 || distance(aSource.xyz,cameraPosition)>19.){
    gl_Position=vec4(2.,2.,2.,1.);return;
  }
  float age=mod(uTime+aCycle.y*3.1,1.48+.78*aCycle.z);
  vec2 shift=aCycle.zw-.5;
  float radius=leaf?.061:.028;
  vec2 base=aSource.xy+shift*radius;
  vec3 q=vec3(base,aSource.z);
  float low=surfaceAt(base).x;
  float v0=.23+.51*r;
  float hit=(sqrt(v0*v0+19.62*max(.0,q.z-low))-v0)/9.81;
  float t=min(age,hit),after=age-hit;
  // Drag accelerates a drip from rest towards the local wind velocity.
  vec2 push=(.28*windAt(q).xy+shift*.46)*(.52*t*t);
  q.xy+=push;
  vec3 floorHit=surfaceAt(q.xy);
  if(floorHit.z>.5||abs(floorHit.x-low)>.25||after>.22){
    gl_Position=vec4(2.,2.,2.,1.);return;
  }
  if(after<0.){
    q.z-=v0*t+4.905*t*t;
    float dt=position.y*(leaf?.014:.028+.018*r);
    q.z+=min((v0+9.81*t)*dt,aSource.z-q.z);
    q.xy-=push*dt*2./max(.05,t);
    vAlpha=(leaf?.54:.75)*f;
  }else{
    q.xy+=shift*.83*after;
    q.z=floorHit.x+.005+max(0.,after*(.72+.36*r-4.905*after));
    vAlpha=.61*f*smoothstep(.005,.029,q.z-floorHit.x);
  }
  float range=distance(q,cameraPosition);
  vAlpha*=1.-smoothstep(9.,16.,range);
  vAlpha*=smoothstep(.04,.31,range);
  vec4 v=viewMatrix*vec4(q,1.);
  v.x+=position.x*(.0026+.00058*range);
  v.y+=(position.y-.5)*(.009+.0017*range);
  gl_Position=projectionMatrix*v;
}`;
const dropFS=`
varying vec2 vUV;
varying float vAlpha;
uniform float uFlash,uEvening;
void main(){
  float a=vAlpha*(1.-smoothstep(.09,1.,abs(vUV.x)))*(1.-vUV.y*.62);
  if(a<.002)discard;
  gl_FragColor=vec4(vec3(.76,.87,.97)*(1.-.51*uEvening+.55*uFlash),a);
  #include <colorspace_fragment>
}`;

export function runoff(T,group,u,rng,surface,header,mesh){
  const {outlets}=surface;
  function attr(v){return new T.InstancedBufferAttribute(new Float32Array(v),4);}
  function draw(n,g,vs,fs){
    return mesh(T,group,n,g,new T.ShaderMaterial({uniforms:u,vertexShader:header+vs,
      fragmentShader:fs,side:T.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true,toneMapped:false}));
  }
  const g=new T.InstancedBufferGeometry(),v=[],ix=[],pipes=[];
  for(const o of outlets)pipes.push(o.x,o.y,o.face,o.area);
  for(let j=0;j<=12;j++)for(let k=0;k<=12;k++){
    const n=v.length/3;
    v.push(Math.PI*k/6,j/12,0);
    if(k&&j)ix.push(n-14,n-13,n,n-14,n,n-1);
  }
  for(let i=0;i<=52;i++){
    const n=v.length/3;
    const j=i||100;
    v.push(-1,-1,j,1,-1,j,1,1,j,-1,1,j);
    ix.push(n,n+1,n+2,n,n+2,n+3);
  }
  const dynamics=attr(outlets.length*4);
  dynamics.setUsage(T.DynamicDrawUsage);
  g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setIndex(ix);
  g.setAttribute('aPipe',attr(pipes));g.setAttribute('aFlow',dynamics);g.instanceCount=outlets.length;
  const pipe=draw('outlets',g,pipeVS,pipeFS);

  const sources=[],cycles=[];
  function source(x,y,z,leaf){
    sources.push(x,y,z,leaf);cycles.push(rng(),rng(),rng(),rng());
  }
  function edge(x,y,X,Y,z,n){
    for(let i=0;i<n;i++){
      const t=(i+rng())/n;
      const xx=x+(X-x)*t,yy=y+(Y-y)*t;
      const k=rng()<.21?9:2;
      for(let j=0;j<k;j++)source(xx,yy,z,0);
    }
  }
  for(const d of [-1,1]){
    edge(d*12.69,47.45,d*37.84,47.45,8.10,82);
    edge(d*12.21,47.71,d*12.21,54.84,8.10,31);
    edge(d*38.27,47.69,d*38.27,65.87,8.10,42);
  }
  edge(-12.25,54.934,12.25,54.934,8.10,84);
  edge(-37.8,66.29,37.8,66.29,8.10,118);
  edge(3.19,-.284,7.34,-.284,3.263,49);
  edge(3.19,-.06,3.19,4.59,3.263,33);
  edge(-45.347,36.78,-45.347,42.03,2.536,43);
  const c=surface.foliage.image.data;
  for(let i=0;i<14000;i++){
    const x=rng()*94-47,y=rng()*73-3,j=4*(Math.floor((y+24)*4)*512+Math.floor((x+64)*4));
    if(c[j]<40||rng()>.46*c[j+3]/255)continue;
    source(x,y,c[j+2]*32/255,1);
  }
  const d=new T.InstancedBufferGeometry();
  d.setAttribute('position',new T.Float32BufferAttribute([-1,0,0,1,0,0,1,1,0,-1,1,0],3));
  d.setIndex([0,1,2,0,2,3]);d.instanceCount=sources.length/4;
  d.setAttribute('aSource',attr(sources));d.setAttribute('aCycle',attr(cycles));
  const drops=draw('drips',d,dropVS,dropFS);
  let delayed=0,canopyRate=0;
  return (step,rate,world,init)=>{
    // Linear reservoirs. Initial values represent an established weather state.
    delayed+=(rate-delayed)*(init?1:-Math.expm1(-step/(rate>delayed?4.2:10.3)));
    canopyRate+=(rate-canopyRate)*(init?1:-Math.expm1(-step/(rate>canopyRate?2.8:8.7)));
    const speed=.90*delayed/3600;
    u.uDischarge.value=speed;
    u.uStored.value.set(Math.min(1,Math.sqrt(delayed/65)),Math.min(1,Math.sqrt(canopyRate/42)));
    drops.visible=Math.max(delayed,canopyRate)>.01;
    pipe.visible=false;
    for(let i=0;i<outlets.length;i++){
      const o=outlets[i];
      o.flow=o.area*speed;
      const vy=.326+.59*Math.sqrt(o.flow);
      const radius=Math.sqrt(.001*o.flow/(Math.PI*vy));
      const start=.075+radius;
      const travel=Math.sqrt(2*(start-.005)/9.81);
      o.landingY=o.y+o.face*(vy*travel-.004);
      dynamics.setXYZW(i,vy,travel,start,i*.7121);
      if(o.flow>.003 && Math.hypot(o.x-world.x,o.y-world.y)<16)pipe.visible=true;
    }
    if(pipe.visible)dynamics.needsUpdate=true;
  };
}
