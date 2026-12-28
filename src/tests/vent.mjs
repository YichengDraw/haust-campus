// Direct pressure balance, analytic duct check, continuity and fan return flux.
import {airNetwork} from '../web/ventilation.mjs'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
const dir=process.argv[2]||'tmp/indoorTrial'
const read=name=>readFileSync(join(dir,name))
const meta=JSON.parse(read('model.json'))
const d=meta.wind=JSON.parse(read('fan.json'))
const bank=gunzipSync(read('ports.gz'))
const portP=new Int16Array(bank.buffer,bank.byteOffset,bank.byteLength/2)
const ids=new Map(meta.entities.map(q=>[q.id,{value:q.open?1:0,record:q,p:{x:q.p[0],y:q.p[1],z:q.p[2]},speed:0}]))
const V=airNetwork(meta,ids,portP)
const dirStep=d.n*2
const neg=(v)=>v<0?-1:1
let error=0,div=0,incident=0,N=0,maxRatio=0,zeroError=0,wall=0
function sample(x,y,z){
 const v={};V.sample(x,y,z,v);return [v.x,v.y,v.z]
}
function local(room,x=.5,y=.5,z=.5){
 return [x*(room.x1-room.x0)+room.x0,y*(room.y1-room.y0)+room.y0,z*(room.z1-room.z0)+room.z0]
}
function checkBalance(rooms){
 for(const a of rooms){
  const delta=Math.abs(a.residual)
  if(delta>error)error=delta
  let p=local(a,.37,.347,.51)
  let v=sample(...p)
  assert(Number.isFinite(a.ach)&&v.every(Number.isFinite))
  zeroError=Math.max(zeroError,a.zeroError)
  maxRatio=Math.max(maxRatio,a.ach)
  const dx=.00012
  let grad=0
  for(let i=0;i<3;i++){
   const plus=p.map((q,j)=>q+(i===j?dx:0)),minus=p.map((q,j)=>q-(i===j?dx:0))
   grad+=(sample(...plus)[i]-sample(...minus)[i])/(2*dx)
  }
  div=Math.max(div,Math.abs(grad))
  const w=sample(...local(a,0,.53,.42))
  wall=Math.max(wall,Math.abs(w[0]))
  incident+=a.inflow;N++
 }
}
const A=V.byId.get('204')
const daylight=()=>V.pressureForDirection(d.n*236.25/360,1)
for(const o of V.holes.values())o.actor.value=0
daylight();V.update(0,20.3,8,true)
assert(!A.ach&&sample(...local(A)).every(x=>!x))
const left=V.holes.get('204/out_win1'),right=V.holes.get('204/in_win0')
left.actor.value=1;V.update(0,20.3,8,true)
const oneWay=A.ach
right.actor.value=1;V.update(0,20.3,8,true)
const open=A.ach
console.log('204 opening',oneWay,open,'ACH','mass residual',A.residual)
for(const f of left.fields)f.cp=.2
for(const f of right.fields)f.cp=-.4
V.update(0,20.3,8,true)
const Q=.62*8*Math.sqrt(.6/(1/left.area**2+1/right.area**2))
assert(Math.abs(Q-A.inflow)<1e-7)
const x=A.potential
sample(...local(A))
assert(Math.abs(A.through+A.inflow/((A.x1-A.x0)*(A.z1-A.z0)))<1e-7)
console.log('two openings rate',A.inflow,'expect',Q)
left.actor.value=right.actor.value=0;A.fans[0].speed=8.7
V.update(.09,20,0,true)
const p=A.fans[0].p
const jet=sample(p.x,p.y,p.z-1.15)
const returnFlow=sample(p.x+1.08,p.y,p.z-1.15)
assert(jet[2]<-.9&&returnFlow[2]>.05)
console.log('fan core',jet.map(x=>x.toFixed(4)),'return',returnFlow.map(x=>x.toFixed(4)))
A.fans[0].speed=0
for(const [temp,wind] of [[20.3,0],[-10,0],[19,3.1],[38,12],[-4,34.5]]){
 for(let i=0;i<dirStep;i++){
  V.pressureForDirection(i*.5,Math.min(1,Math.max(0,(temp+3)/11)))
  for(const o of V.holes.values()){
   const x=((i*19+o.fields[0].index*13)%100)
   o.actor.value=x<35?0:x<58?(x-35)/25:1
  }
  V.update(0,temp,wind,true)
  checkBalance(V.rooms)
 }
}
console.log(JSON.stringify({N,error,div,wall,maxRatio,zeroError,incident}))
assert(error<.0002&&div<1.e-5&&zeroError<.00018&&wall<1.e-8)

