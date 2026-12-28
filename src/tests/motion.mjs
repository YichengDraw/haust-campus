import {openBrowser,graphicsStatus} from './chrome.mjs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
const [file,folder]=process.argv.slice(2)
const b=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const tab=await b.newPage({viewport:{width:1366,height:768}})
const warnings=[]
tab.on('pageerror',e=>{console.log('pageerror',e.stack);warnings.push(''+e)})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))warnings.push(m.text());if(warnings.length<3)console.log(m.type(),m.text().slice(0,800))})
try{
 const start=Date.now()
 await tab.goto(pathToFileURL(resolve(file)).href)
 await tab.waitForFunction(()=>!!window.QA||/失败|undefined|not a/.test(document.body.innerText),null,{timeout:33000})
 console.log('ready',Date.now()-start)
 const result=await tab.evaluate(async()=>{
  const {phys:p,metadata,world,renderer,camera,style,scene,view,draw}=window.QA
  const tick=(dt,input={})=>p.tick(dt,input), go=(id)=>p.warp(id)
  const delay=()=>new Promise(requestAnimationFrame)
  const ticks=(n,input)=>{for(let i=0;i<n;i++)tick(1/60,input)}
  const ret={}
  go('gate');ticks(55,{forward:1});ret.walk=camera.position.toArray()
  p.jump();ticks(22);ret.jump=camera.position.toArray();ticks(35)
  ticks(18,{crouch:true});ret.crouch=camera.position.toArray();ticks(20)
  let a=p.ids.get('concertina');p.switchObject(a);ticks(202);ret.gate=[a.value,a.shapes[0].halfExtents().x]
  go('r102');ticks(2);ret.eye=camera.position.toArray()
  const door=p.ids.get('102/door0');p.switchObject(door);ticks(55);ret.door=[door.value,door.group.quaternion.toArray()]
  for(const key of ['102/out_win0','102/lighting','102/ceiling_fan_0','102/screen','102/teacher_drawer']){
   a=p.ids.get(key);if(!a)continue;p.switchObject(a);ticks(75);ret[key]=[a.value,a.angle,a.on]
  }
  go('ball');ticks(3);draw(.016,true)
  const hit=p.pick();ret.pick=hit?.a.record.id
  const ball=p.ids.get('ball01')
  p.grab(ball)
  const tgt=metadata.sports.find(x=>x.id==='hoop_s')
  camera.lookAt(...tgt.p);camera.updateMatrixWorld()
  ticks(58);ret.held=p.grip?.group.position.toArray();p.shoot(.797);ticks(173)
  ret.shot=ball.group.position.toArray();ret.score={...p.game.score}
  const avg=s=>s.reduce((a,b)=>a+b,0)/s.length
  const bench={}
  for(const [id,q] of [['path',1],['room204',2],['room213',1],['axis',1],['room207',0]]){
   view(id,'day',q);const frameMs=[],cpu=[]
   const t0=performance.now();let last=await delay(),work=0
   for(let i=0;i<52;i++){
    const t=performance.now();tick(.016);draw(.016,false)
    cpu.push(performance.now()-t)
    const t1=await delay()
    if(i>=5)frameMs.push(t1-last);last=t1
   }
   bench[id]=[+(1000/avg(frameMs)).toFixed(1),+avg(cpu).toFixed(1),+frameMs.sort((a,b)=>a-b)[44].toFixed(1)]
   console.log(id,bench[id].join(' / '))
  }
  ret.bench=bench
  return ret
 })
 writeFileSync(resolve(folder,'motion.json'),JSON.stringify(result,null,2));console.log('RESULT',JSON.stringify(result))
 if(warnings.length)throw new Error(warnings[0])
}finally{await b.close()}
