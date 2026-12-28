import {openBrowser,graphicsStatus} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
const [file,folder]=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const tab=await browser.newPage({viewport:{width:1280,height:768}})
const errors=[]
tab.on('pageerror',e=>{console.log('PageError',e.stack);errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<3)console.log(m.type(),m.text().slice(0,700))})
try{
 await tab.goto(pathToFileURL(resolve(file)).href)
 await tab.waitForFunction(()=>!!window.QA,null,{timeout:30000})
 const frames=[],photos=[]
 await tab.exposeFunction('saveImg',(name,src)=>{writeFileSync(join(folder,name+'.jpg'),Buffer.from(src.split(',')[1],'base64'));photos.push(name)})
 const report=await tab.evaluate(async()=>{
  const {phys:p,metadata,world,renderer,camera,style,scene,view,draw,water,liquid,climate}=window.QA
  const go=(id)=>p.warp(id)
  const delay=()=>new Promise(requestAnimationFrame)
  await liquid.warmup()
  const tap=p.ids.get('hall/valve_1_1'),cup=p.ids.get('hall/drinking_cup_1')
  const pic=async key=>{draw(.001,true);return window.saveImg(key,renderer.domElement.toDataURL('image/jpeg',.94))}
  const summary={log:[]}
  const sample=key=>{
   const row={key,pos:cup.group.position.toArray().map(v=>+v.toFixed(3)),ml:Math.round(cup.waterMl||0),mass:+cup.body.mass().toFixed(4),
    domains:[...water.slots].map(d=>[d.shape,d.latest[0]?.toFixed(2),d.latest[1],d.latest[5],d.latest[3],d.latest[4],d.latest[18],+d.average.toFixed(2)])}
   summary.log.push(row);console.log('T',JSON.stringify(row))
  }
  const run=async(t,input={},fun=null)=>{
   let sec=0,wall=performance.now()
   while(sec<t){
    if(fun)fun(1/48,sec)
    p.tick(1/48,input);draw(1/48);sec+=1/48
    const next=wall+sec*1000
    await new Promise(r=>setTimeout(r,Math.max(1,next-performance.now())))
   }
  }
  const spot={id:'fountain',p:[18.052,56.48,1.94],look:[18.052,55.761,1.325]}
  go(spot);await run(.28,{crouch:true});camera.lookAt(...spot.look);draw(.001)
  summary.eye=camera.position.toArray();summary.pick=p.pick()?.a.record.id
  await pic('front')
  water.toggle(tap);await run(1.5,{crouch:true});sample('first')
  camera.fov=34;camera.updateProjectionMatrix();camera.lookAt(18.052,55.761,1.198)
  await pic('water')
  await run(2.3,{crouch:true});sample('mid');await pic('mid')
  water.toggle(tap);await run(.7,{crouch:true});sample('stop')
  camera.lookAt(...cup.group.position.toArray());draw(.001)
  summary.pick2=p.pick()?.a.record.id
  p.grab(cup);p.powerSlide(-.25)
  await run(.65,{crouch:true});sample('grip');await pic('grip')
  await run(.65,{crouch:true,forward:-1})
  await run(.72,{crouch:true});sample('carry');await pic('carry')
  await run(1.13,{crouch:true},dt=>p.tiltItem(dt*1.64));sample('tilt');await pic('tilt')
  await run(.94,{crouch:true});sample('finish');await pic('empty')
  const local=climate.hydro.film
  summary.deposits=local.totals()
  const a=local.all.slice().sort((a,b)=>b.volume-a.volume)[0]
  if(a){
   summary.first=[a.x,a.y,a.z,Math.max(...a.h)]
   camera.position.set(a.x-.49,a.y-.11,a.z+1.19)
   camera.lookAt(a.x,a.y,a.z);camera.fov=48;camera.updateProjectionMatrix()
   await pic('films')
   camera.position.set(a.x-1.02,a.y-.075,a.z+.48);camera.lookAt(a.x,a.y,a.z)
   await pic('gloss')
   local.reset();await pic('dry')
  }
  p.release();await run(.4);p.reset();water.reset()
  await run(.3);sample('reset')
  return summary
 })
 console.log('RESULT',JSON.stringify([report.pick,report.pick2,report.eye,photos,errors.length]))
 writeFileSync(join(folder,'checks.json'),JSON.stringify({report,errors,photos},null,2))
 console.log('DEPOSITS',JSON.stringify(report.deposits),report.first)
 if(errors.length||!(report.deposits.delivered>15)||Math.abs(report.deposits.residual)>.00001)process.exitCode=2
}finally{await browser.close()}
