import * as T from 'three'
// Project each collider on the plane normal to the relative air velocity.
// Bounding-box projection limits double count where several parts overlap.
// These are bluff-body engineering coefficients, not wind-tunnel measurements.
export function aerodynamicLoads(shapes,actors){
 const wind=new T.Vector3(),v=new T.Vector3(),local=new T.Vector3(),axis=new T.Vector3()
 const rot=new T.Quaternion(),target=new T.Vector3(),half=new T.Vector3(),spot=new T.Vector3()
 const part=(type,center,rotation,extent)=>({type,center,rotation,extent})
 const map=new Map()
 for(const [kind,id,at,r,size] of shapes){
  if(id<0)continue
  const a=actors[id],record=a.record
  if(record.kind!=='prop'||record.sport)continue
  const air=map.get(a)||{body:a.body,actor:a,pieces:[],bbox:new T.Box3(),cd:record.vessel?.89:1.09,elapsed:0}
  map.set(a,air)
  const e=new T.Vector3().fromArray(kind==='b'?size:[size[0]*2,size[0]*2,kind==='s'?size[0]*2:size[1]])
  const p=new T.Vector3(...at),q=new T.Quaternion(...r)
  air.pieces.push(part(kind,p,q.clone().invert(),e))
  half.set(0,0,0)
  for(let j=0;j<3;j++){
   axis.set(0,0,0).setComponent(j,e.getComponent(j)*.5).applyQuaternion(q)
   half.x+=Math.abs(axis.x);half.y+=Math.abs(axis.y);half.z+=Math.abs(axis.z)
  }
  air.bbox.expandByPoint(target.copy(p).add(half))
  air.bbox.expandByPoint(target.copy(p).sub(half))
 }
 const loads=Array.from(map.values())
 for(let j=0;j<loads.length;j++){
  const a=loads[j]
  a.span=a.bbox.getSize(new T.Vector3());a.center=a.bbox.getCenter(new T.Vector3())
  a.elapsed=((j*17)%83)/900
 }
 let field=null,rho=1.2
 function setAir(q,d){field=q;rho=d}
 function boxArea(e,d){
  return e.x*e.y*Math.abs(d.z)+e.x*e.z*Math.abs(d.y)+e.y*e.z*Math.abs(d.x)
 }
 function push(dt,held){
  if(!field?.available)return
  for(const a of loads){
   if(a.actor.i===held)continue
   const b=a.body,sleep=b.isSleeping()
   if(sleep&&(a.elapsed+=dt)<.102)continue
   a.elapsed=0
   const pos=b.translation()
   field.sample(pos.x,pos.y,pos.z,wind)
   v.copy(wind).sub(b.linvel())
   const speed=v.length()
   if(speed<.05||(sleep&&speed<1.5))continue
   rot.copy(b.rotation())
   local.copy(v).multiplyScalar(1/speed).applyQuaternion(rot.invert())
   let sum=0
   for(const p of a.pieces){
    axis.copy(local).applyQuaternion(p.rotation)
    const size=p.extent
    if(p.type==='s')sum+=.785398*size.x*size.y*.46
    else if(p.type==='c')sum+=size.x*(size.z*Math.sqrt(Math.max(0,1-axis.z*axis.z))+.785398*size.x*Math.abs(axis.z))
    else sum+=boxArea(size,axis)
   }
   const area=Math.min(sum,boxArea(a.span,local))
   const force=.5*rho*a.cd*area*speed*speed
   const mass=b.mass()
   // Resting contacts balance moderate wind through static friction.
   if(sleep&&force<.15*mass*9.81)continue
   const J=dt*force/(1+dt*force/(mass*speed))
   spot.copy(a.center).applyQuaternion(rot.invert()).add(pos)
   b.applyImpulseAtPoint(v.multiplyScalar(J/speed),spot,true)
   a.actor.sync=true
  }
 }
 return {push,setAir,loads}
}
