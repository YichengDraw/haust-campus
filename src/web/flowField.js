import * as T from 'three'
import {gunzipSync} from 'fflate'
import {airNetwork} from './ventilation.mjs'
import {bytes,clamp} from './library.js'
const RAD=Math.PI/180, NORTH=18.25
const V=new T.Vector3()
const floor=Math.floor

// The records are ratios to upstream wind at 10 m. Interpolate in bearing
// and leaf coverage and then use the same voxel centres on the CPU and GPU.
export function flowField(meta,scene,camera,handles){
 const {nx=1,ny=1,nz=1,n=1,slot=4,low=[0,0,0],spacing=1,heading=NORTH}=meta.wind||{}
 const raw=meta.wind?gunzipSync(bytes('wind')):null
 if(raw)for(let i=4;i<raw.length;i++)raw[i]+=raw[i-4]
 const vent=meta.wind?.ports?airNetwork(meta,handles,new Int16Array(gunzipSync(bytes('pressure')).buffer)):null
 const lattice=new Uint8Array(slot)
 const tex=new T.Data3DTexture(lattice,nx,ny,nz)
 tex.minFilter=tex.magFilter=T.LinearFilter
 tex.format=T.RGBAFormat;tex.generateMipmaps=false;tex.unpackAlignment=1;tex.needsUpdate=true
 const stride=nx*ny*4
 const extent=new T.Vector3(nx*spacing,ny*spacing,nz*spacing)
 const fallback=new T.Vector2(),u=new T.Vector3()
 let scale=0,last=-1,elapsed=0,leaf=-1,rawSpeed=0,clock=0,serial=0
 const trial=trails(scene,camera,sample)
 let inside=null
 function build(angle,summer){
  const bucket=floor(angle),k0=bucket%n,k1=(bucket+1)%n
  const a=k0*slot,b=k1*slot,c=(n+k0)*slot,d=(n+k1)*slot
  const w=angle-bucket
  if(!summer||summer===1){
   const l=summer?c:a,r=summer?d:b
   for(let p=0;p<slot;p++)lattice[p]=.5+raw[l+p]*(1-w)+raw[r+p]*w
  }else{
   const q=(1-w)*(1-summer),r=w*(1-summer),s=(1-w)*summer,t=w*summer
   for(let p=0;p<slot;p++)lattice[p]=.5+q*raw[a+p]+r*raw[b+p]+s*raw[c+p]+t*raw[d+p]
  }
  last=angle;leaf=summer;serial++
  vent?.pressureForDirection(angle,summer)
  tex.needsUpdate=true
 }
 // All external coordinates are in metres. Outside the crop, blend over
 // 2 m at the edges to the same undisturbed log profile as at the inlet.
 function sample(x,y,z,out=u){
  if(vent&&vent.sample(x,y,z,out))return out
  let ax=(x-low[0])/spacing-.5,ay=(y-low[1])/spacing-.5,az=(z-low[2])/spacing-.5
  const rim=raw?clamp(.53*Math.min(ax,ay,nx-1-ax,ny-1-ay,nz-1-az)):0
  const gain=rim<1?(1-rim)*Math.log1p(clamp(z,0,50)/.24)/3.753417975:0
  if(rim<=0||!rawSpeed){
   out.x=gain*fallback.x;out.y=gain*fallback.y;out.z=0;out.rms=0;return out
  }
  az=Math.max(az,0)
  const i=floor(ax),j=floor(ay),k=floor(az)
  const fx=ax-i,fy=ay-j,fz=az-k
  const h=4*(i+nx*(j+ny*k)),row=nx*4
  const a=(1-fx)*(1-fy),b=fx*(1-fy),c=(1-fx)*fy,d=fx*fy
  function read(s){
   let p=h+s,q=p+stride
   return (1-fz)*(a*lattice[p]+b*lattice[p+4]+c*lattice[p+row]+d*lattice[p+row+4])+fz*(a*lattice[q]+b*lattice[q+4]+c*lattice[q+row]+d*lattice[q+row+4])
  }
  const surf=z>=spacing*.5?1:Math.log1p(Math.max(.005,z)/.052)/Math.log1p(spacing*.5/.052)
  const magnitude=scale*surf*rim
  out.x=(read(0)-128)*magnitude+gain*fallback.x
  out.y=(read(1)-128)*magnitude+gain*fallback.y
  out.z=(read(2)-128)*magnitude
  out.rms=read(3)*(46/192)*magnitude
  return out
 }
 const local=new T.Vector3(),flag=new T.Vector3(),sky=new T.Vector3()
 function update(dt,t,wind,Tair,show,flagHeight){
  elapsed+=dt;clock=t;rawSpeed=wind.length();fallback.copy(wind);scale=rawSpeed/46
  const az=(Math.atan2(-wind.x,-wind.y)/RAD+heading+360)%360
  const dir=az/(360/n)
  const summer=clamp((Tair+3)*.090909)
  const changed=raw&&(last<0||summer!==leaf||Math.abs(last-dir)>.053||elapsed>.075&&Math.abs(last-dir)>.002)
  if(changed){build(dir,summer);elapsed=0}
  const p=camera.position
  if(vent){
   vent.update(dt,Tair,rawSpeed,changed)
   inside=vent.lookup(p.x,p.y,p.z)
  }
  sample(p.x,p.y,p.z,local)
  sample(-.116,46.15,flagHeight-.67,flag)
  sample(p.x,p.y,Math.max(4.12,p.z+2.32),sky)
  if(raw)trial(dt,t,show&&(rawSpeed>.1||!!inside?.active),Math.max(.52,rawSpeed),inside)
  return scale
 }
 // Compact, first two horizontal slabs for the hydrological worker.
 function nearGround(){return lattice.subarray(0,2*stride)}
 return {sample,update,local,flag,sky,texture:tex,extent,nearGround,heading,vent,get room(){return inside},available:!!raw,
  get serial(){return serial},get speed(){return rawSpeed},get scale(){return scale}}
}
function trails(scene,camera,sample){
 const N=1100,L=9
 const geometry=new T.BufferGeometry(),position=new T.BufferAttribute(new Float32Array(N*L*6),3)
 const colours=new T.BufferAttribute(new Float32Array(N*L*4),2)
 position.setUsage(T.DynamicDrawUsage);colours.setUsage(T.DynamicDrawUsage)
 geometry.setAttribute('position',position);geometry.setAttribute('style',colours)
 const material=new T.ShaderMaterial({transparent:true,depthWrite:false,toneMapped:false,vertexShader:`
  attribute vec2 style;varying float vGain,vSpeed;
  void main(){
   vSpeed=style.x;vGain=style.y;
   vec4 p=viewMatrix*vec4(position,1.);
   float d=length(p.xyz);
   vGain*=smoothstep(.64,2.1,d)*(1.-smoothstep(22.,35.,d));
   gl_Position=projectionMatrix*p;
  }`,fragmentShader:`
  varying float vGain,vSpeed;
  void main(){
   vec3 c=mix(vec3(.502,.84,1.),vec3(.33,1.,.74),smoothstep(.0,.53,vSpeed));
   c=mix(c,vec3(1.,.85,.38),smoothstep(.61,1.27,vSpeed));
   gl_FragColor=vec4(c,vGain);
  }`})
 const mesh=new T.LineSegments(geometry,material)
 mesh.renderOrder=19;mesh.frustumCulled=false;mesh.visible=false;mesh.name='气流示踪';scene.add(mesh)
 const tracks=new Float32Array(N*(L+1)*3),age=new Float32Array(N)
 const p=new T.Vector3(),v=new T.Vector3(),mid=new T.Vector3(),center=new T.Vector3()
 let debt=0,live=false,seed=7273,current=null
 const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 function tick(reset,dt,vref){
  const eye=camera.position
  for(let i=0;i<N;i++){
   let b=i*3*(L+1)
   p.fromArray(tracks,b)
   const room=i<650?current:null
   let spawn=reset||age[i]<=0||p.distanceToSquared(eye)>33**2||p.z<.18
   if(spawn){
    if(room){
     p.set(room.x0+.16+(room.x1-room.x0-.32)*rnd(),room.y0+.12+(room.y1-room.y0-.24)*rnd(),room.z0+.22+(room.z1-room.z0-.36)*rnd())
    }else{
     const a=rnd()*Math.PI*2,r=Math.sqrt(rnd())*29
     p.set(eye.x+r*Math.cos(a),eye.y+r*Math.sin(a),Math.max(0,eye.z-7)+.31+Math.pow(rnd(),1.43)*15)
    }
    age[i]=1.2+rnd()*2.1
    for(let j=0;j<=L;j++)p.toArray(tracks,b+j*3)
   }
   sample(p.x,p.y,p.z,v)
   mid.copy(p).addScaledVector(v,.5*dt);sample(mid.x,mid.y,mid.z,v)
   const mult=v.length()/(room?Math.min(1.87,Math.max(.51,(room.inflow||0)*.65)):vref)
   if(mult<.014)age[i]=0
   tracks.copyWithin(b+3,b,b+L*3)
   p.addScaledVector(v,dt).toArray(tracks,b)
   for(let j=0;j<L;j++){
    const a=(i*L+j)*2,c=b+j*3
    position.setXYZ(a,tracks[c],tracks[c+1],tracks[c+2])
    position.setXYZ(a+1,tracks[c+3],tracks[c+4],tracks[c+5])
    const k=.92*clamp(age[i]*4.5)
    colours.setXY(a,mult,k*(1-j/L));colours.setXY(a+1,mult,k*(1-(j+1)/L))
   }
   age[i]-=dt
  }
 }
 return (dt,t,visible,speed,room)=>{
  if(current!==room){current=room;live=false}
  mesh.visible=visible
  if(!visible){live=false;return}
  const gap=Math.min(.048,.44/speed)
  if(!live||camera.position.distanceToSquared(center)>48){
   for(let i=0;i<=L;i++)tick(i===0,gap,speed)
   live=true;debt=0
  }
  debt+=dt
  while(debt>=gap){debt-=gap;tick(false,gap,speed)}
  center.copy(camera.position)
  position.needsUpdate=colours.needsUpdate=true
 }
}
