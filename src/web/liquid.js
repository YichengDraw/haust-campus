import * as T from 'three'
import {V,clamp,UP} from './library.js'
import bytes from './jetBytes.js'
import {jetWorker} from './jetWorker.js'

// IAPWS SR6-08(2011) Eq. 7 and R1-76(2014), water in SI units.
export function waterProperties(t){
 const A=(273.15+t)/300,d=1-(273.15+t)/647.096
 const mu=1e-6*(280.68*A**-1.9+511.45*A**-7.7+61.131*A**-19.6+.45903*A**-40)
 const sigma=.2358*d**1.256*(1-.625*d)
 const den=999.842594+t*(.06793952+t*(-.00909529+t*(.0001001685+t*(-1.120083e-6+t*6.536332e-9))))
 return {den,sigma,nu:mu/den}
}
let compiled,workerURL
function engine(){
 if(!compiled){
  const b=atob(bytes),bin=Uint8Array.from(b,c=>c.charCodeAt(0))
  compiled=new WebAssembly.Module(bin)
  workerURL=URL.createObjectURL(new Blob(['(',jetWorker.toString(),')()'],{type:'text/javascript'}))
 }
 return compiled
}
const x3=()=>new T.Vector3()
const vec=v=>[v.x,v.y,v.z]
const vset=(cup)=>{
 const i=cup.record.vessel
 const k=x3().copy(UP).applyQuaternion(cup.group.quaternion),bv=cup.body.linvel()
 const center=cup.group.position.clone().addScaledVector(k,i.base),w=cup.body.angvel()
 const v=x3().crossVectors(w,k).multiplyScalar(i.base).add(bv)
 return [...vec(center),...vec(k),i.radius,i.rFoot||i.radius,i.height,...vec(v),...vec(w)]
}
export function createWater({phys,camera,audio,notify,hydro}){
 const taps=Array.from(phys.ids.values()).filter(a=>a.record.water)
 const cups=phys.props.filter(a=>a.record.vessel),slots=new Set(),moves=new Set()
 const DOWN=x3().set(0,0,-1)
 const relative=new T.Vector3(),rotation=new T.Quaternion(),z0=new T.Vector3(),z1=new T.Vector3()
 const settings={speed:1,pressure:1}
 let errShown=false
 for(const tap of taps){
  tap.openWater=false
  tap.origin=V(tap.record.bowl).applyQuaternion(tap.q).add(tap.p)
  tap.spout=()=>V(tap.record.outlet).applyQuaternion(tap.group.quaternion).add(tap.group.position)
 }
 function mass(a,ml){
  if(!a)return
  a.waterMl=ml
  const rho=a.waterDomain?.den??998.2
  const kg=ml*rho*1e-6
  if(Math.abs((a.wetMass||0)-kg)<.0015&&kg>0)return
  if(!kg&&!a.wetMass)return
  a.wetMass=kg
  const r=a.record.vessel,depth=Math.min(r.height,ml*1e-6/(Math.PI*(.5*(r.radius+(r.rFoot||r.radius)))**2))
  const xy=kg*(3*r.radius**2+depth**2)/12
  const center={x:0,y:0,z:r.base+depth/2}
  if(kg>0)a.body.setAdditionalMassProperties(kg,center,{x:xy,y:xy,z:.5*kg*r.radius**2},{x:0,y:0,z:0,w:1},true)
  else a.body.setAdditionalMass(0,true)
  a.body.recomputeMassPropertiesFromColliders()
  a.sync=true
 }
 function drop(d){
  if(!slots.has(d))return
  slots.delete(d);d.worker.terminate()
  if(d.tap)d.tap.flow=null
  if(d.cup&&d.cup.waterDomain===d){d.cup.waterDomain=null;mass(d.cup,0)}
  d.frame=null
 }
 function error(d,msg){
  console.error('Water',msg);if(d.tap)d.tap.openWater=false
  if(!errShown){errShown=true;notify('局部水流计算遇到问题，请用复位重试')}
  drop(d)
 }
 function bind(d,cup){
  if(!cup||!d)return
  cup.waterDomain=d;d.cup=cup;d.idle=0
 }
 function make(tap,cup=null,from=null){
  const rec=tap?.record,shape=tap?{grate:0,lab:1,basin:2,art:3}[rec.water]:5
  const origin=tap?tap.origin.clone():cup.group.position.clone()
  const a=tap?x3().set(1,0,0).applyQuaternion(tap.q):x3().set(1,0,0)
  const temp=rec?.temperature??from?.temp??21,props=waterProperties(temp)
  const h=shape===5?from.h:shape===0?.0075:shape===1||shape===3?.0074:.0068
  const hz=shape===0||shape===5?120:144
  const module=engine(),worker=new Worker(workerURL)
  const d={tap,worker,origin,temp,h,hz,shape,den:props.den,frame:null,stash:null,cup:null,delay:0,idle:0,pending:false,paused:0,
   radii:Math.cbrt(3*h*h*h/(32*Math.PI)),average:1,latest:[],closedFor:0,floor:0,fluidStep:0,spilled:0,drained:0}
  slots.add(d);if(tap)tap.flow=d
  bind(d,cup)
  worker.onmessage=e=>{
   if(!slots.has(d))return
   const m=e.data
   if(m.type==='error'){error(d,m.msg);return}
   if(m.type==='cargo'){
    const cup=d.transit
    moves.delete(cup);d.transit=null
    if(!cup)return
    d.cup=null;cup.waterDomain=null
    if(!m.n){mass(cup,0);return}
    const dest=nearest(cup)
    const target=dest?(dest.flow||make(dest)):make(null,cup,d)
    bind(target,cup)
    target.arriving=true
    target.worker.postMessage({...m,type:'put'},[m.buffer])
    return
   }
   if(m.type!=='frame')return
   d.pending=false;d.stash=d.frame?.buf
   const {n,buf,stats}=m
   const f={id:rec?.id??'moving',positions:new Float32Array(buf,0,3*n),velocities:new Float32Array(buf,12*n,3*n),
    mask:new Float32Array(buf,24*n,n),count:n,buf,source:m.source,rate:m.rate,radius:d.radii,gravity:9.80665,temperature:temp,
    cup:m.cup,cupID:m.cupID}
   d.frame=f;d.latest=stats;d.average=.90*d.average+.1*m.time/(1000*m.step);d.fluidStep=m.step
   d.drained=stats[3]*stats[16]*1e6
   if(m.deposits)hydro?.film?.impact(m.deposits,d.origin,m.floor,stats[16])
   const spilled=stats[4]*stats[16]*1e6
   if(d.shape===5&&spilled>d.spilled+1&&d.cup){
    const p=d.cup.group.position
    if(d.floor<.20)hydro?.disturb(p.x,p.y,Math.min(.3,.02*(spilled-d.spilled)))
    d.spilled=spilled
   }
   if(d.cup?.record.id===m.cupID&&d.cup&&!d.transit){
    mass(d.cup,stats[5]*stats[16]*1e6);d.arriving=false
   }
  }
  worker.onerror=e=>error(d,e.message)
  worker.postMessage({type:'start',module,origin:vec(origin),c:a.x,s:a.y,source:vec(tap?tap.spout():origin),r:rec?.radius??.004,...props,temp,h,hz,shape,steps:26})
  return d
 }
 function nearest(cup){
  let dist=.44*.44,near=null
  for(const a of taps){
   const d=a.flow
   if((d?.cup&&d.cup!==cup)||d?.transit)continue
   const ds=a.origin.distanceToSquared(cup.group.position)
   if(ds<dist){dist=ds;near=a}
  }
  return near
 }
 function moveCup(d){
  if(d.transit||d.arriving||!d.cup)return
  const cup=d.cup
  if(!cup.waterMl&&!d.pending){
   cup.waterDomain=null;d.cup=null
   return
  }
  moves.add(cup);d.transit=cup
  d.worker.postMessage({type:'take'})
 }
 function toggle(a){
  if(!a?.record.water)return false
  a.openWater=!a.openWater
  if(a.openWater&&!a.flow)make(a)
  audio.effect('switch',.72)
  const r=a.record
  notify(a.openWater?r.label+'已开启  ·  '+r.temperature+' °C，'+(r.lpm*settings.pressure).toFixed(1)+' 升/分':'水已关好')
  return true
 }
 function under(cup){
  const p=cup.group.position
  const hit=phys.world.castRay({origin:p,dir:DOWN},3.8,true,undefined,undefined,phys.avatar,cup.body)
  return hit?p.z-hit.timeOfImpact:Math.max(-.10,p.z-2)
 }
 function send(d,seconds,sky){
  const {cup,tap,origin,hz}=d
  const source=tap?.spout()??origin
  const steps=Math.max(1,Math.min(Math.floor(.075*hz),Math.floor(seconds*hz)))
  d.delay=Math.max(0,Math.min(.055,seconds-steps/hz))
  const flow=sky.field?.available?sky.field:null
  // The local field includes building shelter. Sample in the exposed air just
  // in front of the outlet instead of reducing free-stream wind by one factor.
  const location=d.shape===5&&cup?cup.group.position:source
  const wind=flow?flow.sample(location.x,location.y-(d.shape===0?.31:0),location.z+.068):sky.windVector??{x:0,y:0}
  const indoorAir=flow?.vent?.lookup(location.x,location.y,location.z)
  const sw=flow?(d.shape===0?.72:d.shape===5?1:indoorAir?.active?.82:.11):d.shape===0?.102:d.shape===5?.68*(1-(sky.indoor||0)):.012
  const floor=d.shape===5&&cup?under(cup):origin.z
  d.floor=floor
  const held=phys.grip
  let block=null
  if(held&&!held.record.vessel&&held.group.position.distanceToSquared(source)<.394**2){
   const radius=held.record.radius??clamp(held.group.children[0]?.geometry?.boundingSphere?.radius*.61||.04,.009,.105)
   block=[...vec(held.group.position),radius,...vec(held.body.linvel())]
  }
  const a=sky.airDensity||1.204
  const msg={type:'step',steps,wind:[sw*wind.x,sw*wind.y,sw*(wind.z||0)],air:a,floor,cup:cup?vset(cup):null,cupID:cup?.record.id,
      rate:tap?.openWater?tap.record.lpm*settings.pressure/60000:0,block,source:vec(source),recycle:d.stash}
  d.worker.postMessage(msg,d.stash?[d.stash]:[]);d.stash=null;d.pending=true
 }
 // Keep the rendered boundary aligned to the measured rigid pose between worker
 // samples. Only markers still inside the cup are transformed for this display.
 function align(d,f){
  const a=d.cup
  if(!a||f.cupID!==a.record.id||!f.cup)return
  const next=vset(a),old=f.cup
  if(Math.abs(next[0]-old[0])+Math.abs(next[1]-old[1])+Math.abs(next[2]-old[2])<.00005&&Math.abs(next[3]-old[3])+Math.abs(next[4]-old[4])<.0004)return
  rotation.setFromUnitVectors(z0.fromArray(old,3),z1.fromArray(next,3))
  const p=f.positions
  for(let i=0,j=0;i<f.count;i++,j+=3)if(f.mask[i]){
   relative.set(p[j]-old[0],p[j+1]-old[1],p[j+2]-old[2]).applyQuaternion(rotation)
   p[j]=relative.x+next[0];p[j+1]=relative.y+next[1];p[j+2]=relative.z+next[2]
  }
  f.cup=next
 }
 function update(dt,sky={}){
  for(const c of cups){
   if(moves.has(c))continue
   const near=nearest(c),d=c.waterDomain
   if(d){
    if(d.tap!==near&&(!d.tap||near||d.origin.distanceToSquared(c.group.position)>.53**2))moveCup(d)
   }else if(near?.flow&&!near.flow.cup)bind(near.flow,c)
  }
  let volume=0,ratio=0,dominant=0
  const list=[]
  for(const d of slots){
   const {tap,cup,frame}=d
   const opened=tap?.openWater
   const pos=cup?.group.position??d.origin,dist=pos.distanceTo(camera.position)
   const moved=cup&&!cup.body.isSleeping()&&(!frame?.cup||Math.hypot(...vec(cup.body.linvel()))>.005||Math.hypot(...vec(cup.body.angvel()))>.048)
   d.closedFor=opened?0:d.closedFor+dt
   d.idle=moved||opened?0:d.idle+dt
   if(!opened&&!d.transit&&!d.arriving&&!d.pending&&(!frame?.count||(!cup?.waterMl&&d.idle>(d.shape===5?1.25:20)))){drop(d);continue}
   if(dist>14&&!moved)continue
   const sleeping=d.idle>3.5&&cup?.waterMl&&frame?.count-(d.latest[5]||0)<23
   if(!sleeping&&!d.transit){
    d.delay+=Math.min(dt,.10)*settings.speed
    if(d.delay>=1/d.hz&&!d.pending)send(d,d.delay,sky)
   }
   if(frame?.count&&dist<12){
    align(d,frame);list.push(frame)
    const force=((opened?1:clamp(1-d.closedFor*5,0,1))*(tap?.record.lpm||0)/6.7)/(1.+dist*dist*1.68)
    volume+=force
    if(force>dominant){
     dominant=force;ratio=(cup?.waterMl||0)/(cup?1000*1000*Math.PI*cup.record.vessel.radius**2*cup.record.vessel.height:1)
    }
   }
  }
  audio.flow?.(Math.min(1,volume),Math.min(1,ratio))
  return list
 }
 function reset(){
  hydro?.film?.reset()
  for(const d of slots)drop(d)
  for(const c of cups){c.waterDomain=null;mass(c,0)}
  moves.clear();for(const a of taps)a.openWater=false
  audio.flow?.(0,0)
 }
 return {update,toggle,reset,slots,settings,cups,taps,nearest,engine}
}
