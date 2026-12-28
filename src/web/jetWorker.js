// Job-local WASM memories prevent a full basin from stalling camera input.
export function jetWorker(){
 const nClamp=(v,l,h)=>Math.min(Math.max(v,l),h),clip=v=>nClamp(v,-6,6)
 let k,rate=0,origin,c,s,h,hz,den,temp,src,r,previous
 let position,velocity,mask,stats,oldBlock=null
 const point=(p,v=0)=>[(p[0]-v*origin[0])*c+(p[1]-v*origin[1])*s,(p[1]-v*origin[1])*c-(p[0]-v*origin[0])*s,p[2]-v*origin[2]]
 function init(options){
  const a=options
  k=new WebAssembly.Instance(a.module,{}).exports
  origin=a.origin;c=a.c;s=a.s;h=a.h;hz=a.hz;den=a.den;temp=a.temp;r=a.r
  src=point(a.source,1)
  k.config(a.shape,h,a.sigma,a.nu,.06,a.steps,1,3478)
  const cap=k.sizeCap(),mem=k.memory.buffer
  position=new Float32Array(mem,k.getP(),cap*3);velocity=new Float32Array(mem,k.getV(),cap*3)
  mask=new Int32Array(mem,k.getMask(),cap);stats=new Float32Array(mem,k.metrics(),29)
  k.nozzle(...src,r,0,temp)
 }
 function world(n,recycle,tag=1){
  const len=n*(tag?7:6)
  const buf=recycle?.byteLength>=len*4?recycle:new ArrayBuffer(Math.ceil(Math.max(len*4,64)/32768)*32768)
  const data=new Float32Array(buf)
  const x=origin[0],y=origin[1],z=origin[2]
  for(let i=0,j=3*n;i<3*n;i+=3,j+=3){
   data[i]=x+position[i]*c-position[i+1]*s;data[i+1]=y+position[i]*s+position[i+1]*c;data[i+2]=z+position[i+2]
   data[j]=velocity[i]*c-velocity[i+1]*s;data[j+1]=velocity[i]*s+velocity[i+1]*c;data[j+2]=velocity[i+2]
  }
  if(tag)data.set(mask.subarray(0,n),n*6)
  return buf
 }
 function put(d){
  const a=new Float32Array(d.buffer),m=d.n
  let n=Math.round(m*(d.h/h)**3)
  n=Math.min(n,k.sizeCap()-k.sizeNow())
  for(let i=0;i<n;i++){
   const j=3*Math.min(m-1,Math.floor((i+.5)*m/n))
   position.set(point(a.subarray(j,j+3),1),3*i)
   velocity.set(point(a.subarray(3*m+j,3*m+j+3)),3*i)
  }
  k.put(n)
 }
 function localVessel(c){
  if(!c)return null
  return [...point(c,1),...point(c.slice(3,6)),...c.slice(6,9),...point(c.slice(9,12)),...point(c.slice(12,15))]
 }
 const mix=(a,b,t)=>a+(b-a)*t
 function simulate(d){
  const wall=performance.now()
  const next=localVessel(d.cup),old=next?previous||next:null
  const wind=point(d.wind),goal=point(d.source,1)
  k.environment(den,...wind,d.air,d.floor-origin[2])
  if(!next)k.contact(0,0,0,0,0,1,0,0,0,0,0,0,0,0,0)
  const obs=d.block?[...point(d.block,1),d.block[3],...point(d.block.slice(4))]:null
  if(!obs)k.obstacle(0,0,0,-1,0,0,0)
  const count=d.steps,dt=1/hz
  const duration=dt*count
  if(old&&previous){
   for(let i=0;i<3;i++){
    const speed=(next[i]-old[i])/duration
    if(Math.abs(speed)<7.6)next[i+9]=clip(.86*speed+.14*next[i+9])
   }
  }
  for(let i=1;i<=count;i++){
   const f=i/count
   if(next){
    const p=next.map((b,j)=>j<6||j>=9?mix(old[j],b,f):b)
    k.contact(...p)
   }
   if(obs)k.obstacle(...(oldBlock?obs.map((b,j)=>mix(oldBlock[j],b,f)):obs))
   rate=mix(rate,d.rate,Math.min(1,dt/(d.rate>rate?.023:.014)))
   if(rate<1.e-8&&d.rate===0)rate=0
   k.nozzle(mix(src[0],goal[0],f),mix(src[1],goal[1],f),mix(src[2],goal[2],f),r,rate,temp)
   k.advance(dt)
  }
  src=goal;previous=next;oldBlock=obs
  const n=k.snapshot(),buf=world(n,d.recycle)
  const contacts=k.wetTake()
  const deposits=contacts?new Float32Array(k.memory.buffer,k.wetData(),contacts*6).slice():null
  self.postMessage({type:'frame',n,buf,step:duration,time:performance.now()-wall,rate,source:d.source,cup:d.cup,
    deposits,floor:d.floor,stats:Array.from(stats),cupID:d.cupID},deposits?[buf,deposits.buffer]:[buf])
 }
 self.onmessage=e=>{
  const d=e.data
  try{
   if(d.type==='start'){init(d);return}
   if(d.type==='put'){put(d);previous=null;return}
   if(d.type==='take'){
    let n=k.take(),buffer=world(n,null,0)
    previous=null
    self.postMessage({type:'cargo',n,buffer,h},[buffer]);return
   }
   simulate(d)
  }catch(e){self.postMessage({type:'error',msg:e.stack||String(e)})}
 }
}
