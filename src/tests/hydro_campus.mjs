import * as T from 'three'
import {createWeather} from '../web/weather.js'
import {createHydrology} from '../web/hydrology.js'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const metadata=process.argv[2]?JSON.parse(readFileSync(process.argv[2])):{
  plants:[{family:'willow',p:[-3.44,12,0]},{family:'plane',p:[5.3,18,0]}]
}
const sky=createWeather({THREE:T,scene:new T.Scene(),camera:new T.PerspectiveCamera(),metadata})
const hydro=createHydrology(T,sky)
const m=hydro.metrics
let now=0,downpipe=0
function reset(seed){
  hydro.reset(seed)
  downpipe=0
}
function run(t,p,delta=.42){
  const end=now+t
  const start=performance.now(),steps=m.steps
  while(now<end-1e-10){
    const dt=Math.min(delta,end-now)
    now+=dt
    sky.update(dt,{...p,time:now})
    downpipe+=sky.surface.outlets.reduce((a,o)=>a+o.flow,0)*dt*.001
    hydro.update(dt,p)
  }
  hydro.flush()
  console.log('t',m.seconds.toFixed(2),'steps',m.steps-steps,'ms',(performance.now()-start).toFixed(1),
    'mobile',m.mobile.toFixed(3),'mm peak',(1000*m.maxDepth).toFixed(3),'flow',m.maxSpeed.toFixed(4),
    'CFL',m.maxCFL.toFixed(4),'error',m.residual.toExponential(2),'limits',m.limits)
  assert(Math.abs(downpipe-m.downpipe)<1e-9)
  assert(Math.abs(m.residual)<1e-7 && m.minDepth>=0 && m.maxDepth<.25 && m.maxCFL<.49)
}
function probe(x,y){const {depth,wet,snow,speed}=hydro.sample(x,y);return [1000*depth,wet,1000*snow,speed].map(v=>+v.toFixed(4))}
function samples(){for(const p of [[0,57],[0,14],[1.9,18],[29.25,47.2],[-20,19],[13,18],[33,18],[7,41],[6,2]])console.log(p.join(','),probe(...p).join(' '))}
const storm={precip:58,rain:1,snow:0,temperature:17,windVector:new T.Vector2(2,-3),sun:.11}
const clear={precip:0,temperature:26,windVector:new T.Vector2(4,2),evaporation:.68,sun:.95}
const blizzard={precip:4,snow:1,temperature:-7,windVector:new T.Vector2(-8,1),sun:.1}
console.log('terrain ms',m.initMs,'outlets',sky.surface.outlets.length,'grates',sky.surface.grates.length)
run(3,storm)
assert(m.downpipe>0 && m.canopy>0 && m.film>0 && hydro.sample(0,14).wet>0)
run(177,storm)
samples()
assert(m.drainage>0 && m.infiltration>0 && m.evaporation>0 && m.boundary>0)
assert(hydro.sample(0,57).wet===0 && hydro.sample(6,2).depth===0)
const stored=m.mobile,rate=m.maxDepth
run(90,clear)
samples()
assert(m.mobile<stored && m.maxDepth<rate)
run(45,{...clear,windVector:new T.Vector2(23,-21)})
console.log('storm ledger m³', JSON.stringify(m))
reset()
run(25,blizzard)
assert(m.frozen>0 && !m.melt && m.canopy===0)
const ice=m.frozen
run(15,{...clear,evaporation:0})
assert(m.frozen<ice && m.melt>0 && m.reservoir>0)
reset({rainMm:1.3,snowMm:2.8})
assert(Math.abs(hydro.sample(0,14).snow-.0224)<1e-5)
run(21,clear)
assert(m.melt>0 && m.mobile>0 && m.drainage>0)
reset({rainMm:4})
hydro.disturb(0,9)
run(.12,{temperature:14,evaporation:0})
assert(hydro.sample(0,9).speed>.01)
reset()
run(1,{temperature:2,precip:0,evaporation:0})
assert(m.mobile<1e-5)
hydro.dispose();sky.dispose()
