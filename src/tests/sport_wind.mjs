// Exercise the actual authored courts and Rapier solver in SI units.
import {court,V} from './ball_world.mjs'
import {strict as assert} from 'node:assert'
const hz=120
const wind=(x,y=0)=>new V(x,y,0)
const stats={}
const all=[0,.95,2.45,4.4,6.75,9.35,12.3,15.5,18.95,22.6,26.45,30.55,34.5]
function evaluate(name,init,trajectory,secs=15){
 const c=court(false,hz)
 const actors=c.actors.filter(a=>a.record.sport&&a.body)
 const base=actors.map(a=>new V(...a.record.p))
 const positions=()=>actors.map(a=>new V().copy(a.body.translation()))
 init(c,actors)
 for(let i=0;i<secs*hz;i++){
   if(i%2===0)c.game.setAir(...trajectory(i/hz))
   c.tick()
 }
 const dist=positions().map((p,i)=>Math.hypot(p.x-base[i].x,p.y-base[i].y))
 const speed=actors.map(a=>new V().copy(a.body.linvel()).length())
 function fix(v){return v.map(x=>+x.toFixed(4))}
 const out=stats[name]={dist:fix(dist),speed:fix(speed),z:fix(positions().map(p=>p.z))}
 c.world.free()
 return out
}
const quiet=()=>{}
for(const n of [0,1,3,7,12]){
 const res=evaluate('wind'+n,quiet,t=>[wind(-all[n]*(1+.089*Math.sin(t*1.92)+.078*Math.sin(t*.7)))],n<=3?15:2)
 if(n<=3)assert(Math.max(...res.dist)<.003,JSON.stringify(res))
 if(n===7)assert(Math.max(...res.dist.slice(-2))>.08)
 if(n===12)assert(res.dist.every(x=>x>.03))
 assert(res.z.every(z=>z>.005))
}
const storm=evaluate('stormDay',quiet,t=>t<1?[wind(11.2,-10.7)]:[wind(3.1,3.12)],16)
const field=(x,y,z)=>({available:true,sample(a,b,c,target){target.set(x,y,z);return target}})
const local=evaluate('sheltered',quiet,()=>[wind(34),1.204,null,false,field(0,0,0)])
assert(Math.max(...local.dist)<.003)
const gust=evaluate('localGust',(c,actors)=>actors.forEach(a=>a.body.sleep()),t=>[wind(0),1.204,null,false,field(t<1?0:-11,0,0)],2.5)
assert(gust.dist.every(x=>x>.05))
function roll(c,actors){
 for (const {record:r,body:b} of actors){
  b.setLinvel(wind(.75),true)
  b.setAngvel(wind(0,.75/r.radius),true)
 }
}
for(const [name,depth,snow] of [['dry',0,0],['wet',.007,0],['snow',0,.033]]){
 evaluate(name,roll,()=>[wind(0),1.204,{sample:()=>({depth,snow}),disturb(){}},true],5)
}
for (let j=0;j<4;j++) assert(stats.dry.dist[j]>stats.wet.dist[j]&&stats.wet.dist[j]>stats.snow.dist[j])
console.log(JSON.stringify(stats,null,1))
const cross={
 available:true,sample(x,y,z,out){
   return out.set(1.3+2.09*Math.sin(y*.052)+z*.26,-.83+.11*z,.44*Math.sin(z*.77+x*.092))
 }
}
function precision(hz){
 const scene=court(false,hz)
 let error=0
 const totals=[]
 for(const [id,tid,player,charge,foot] of [
   ['ball01','hoop_s',[17.65,11.49,1.598],.69,false],
   ['ball03','goal_e',[-27.36,17.7,1.598],.69,true],
   ['ball05','table_1',[33.56,4.51,1.598],.69,true]
 ]){
   const t=new V(...scene.target(tid).p)
   const eye=new V(...player),dir=t.sub(eye).normalize()
   const p=foot?new V(...scene.target(id).p):eye.clone().addScaledVector(dir,.82).add(new V(0,0,-.19))
   scene.game.setAir(wind(12),1.185,null,false,cross)
   const {trace,body}=scene.shoot(id,p,eye,dir,charge,foot,true)
   assert.equal(trace.target,tid)
   for(let j=1;j<trace.points.length-1;j++){
     scene.tick(hz/20)
     error=Math.max(error,trace.points[j].distanceTo(body.translation()))
   }
   scene.tick(Math.round(hz*.32))
   totals.push(scene.game.score[scene.target(id).sport])
 }
 scene.world.free()
 assert.deepEqual(totals,[2,1,1])
 assert(error<.001)
 return {hz,error,totals}
}
console.log('CROSSWIND',JSON.stringify([precision(60),precision(120)]))
