import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const [file,folder,platform='desktop']=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const mobile=platform==='touch',v=mobile?{width:393,height:852}:{width:1520,height:858}
const tab=await browser.newPage({viewport:v,hasTouch:mobile,isMobile:mobile})
const errors=[],log={}
tab.on('pageerror',e=>{console.log('PageError',e.stack?.slice(0,460));errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<4&&m.type()==='error')console.log(m.type(),m.text().slice(0,1300))})
const wait=ms=>tab.waitForTimeout(ms)
const click=async s=>mobile?tab.tap(s,{timeout:6500}):tab.click(s,{timeout:6500})

async function sample(key,ms=1300){
 await wait(ms)
 const q=log[key]=await tab.evaluate(()=>{
  const w=window.QA,flow=w.climate.field,room=flow.room,v=flow.vent
  const peak=Math.max(...v.rooms.map(a=>Math.abs(a.residual)))
  const names=room.ports.filter(x=>x.fraction>.05).map(x=>x.id)
  const circ=room.fans.map(b=>[b.speed,flow.sample(b.p.x,b.p.y,b.p.z-1.269).z,flow.sample(b.p.x+1.08,b.p.y,b.p.z-1.269).z])
  return {id:room.id,temp:room.temperature,speed:flow.local.length(),ach:room.ach,open:names,peak,circ,drag:w.phys.draught.loads.length,
   field:flow.available,err:w.renderer.getContext().getError(),fps:w.fps}
 })
 console.log(key,q.id,'open',q.open.length,'ach',q.ach.toFixed(2),'velocity',q.speed.toFixed(3),
  'fan',q.circ[0]?.[1]?.toFixed(3),q.peak.toExponential(2),Math.round(q.fps),'fps')
 assert(q.field&&q.drag===93&&q.err===0&&q.peak<.001)
 if(['cross','fan','curtains','shut','meter'].includes(key))await tab.screenshot({path:join(folder,key+'.jpg'),type:'jpeg',quality:94})
 return q
}
async function tap(...ids){
 await tab.evaluate(keys=>keys.forEach(k=>window.QA.phys.switchObject(window.QA.phys.ids.get(k))),ids)
}
try{
 await tab.goto(pathToFileURL(resolve(file)).href+'#r204')
 await tab.waitForFunction(()=>window.QA?.climate?.field?.vent&&window.QA.state.started,null,{timeout:55000})
 await tab.evaluate(()=>window.QA.climate.configure({force:5,dir:236.25,temp:20.3,gust:false,trace:true}))
 const initial=await sample('single')
 assert(initial.id==='204'&&initial.open.length===1)
 await tap('204/door1')
 const shut=await sample('shut')
 assert(shut.open.length===0&&shut.speed===0&&shut.ach===0)
 await tap('204/out_win1','204/out_win2','204/in_win1')
 const cross=await sample('cross',1600)
 assert(cross.open.length===3&&cross.ach>.1&&cross.speed>.0001)
 await click('#climateBtn');await sample('meter',640);await click('#closeDock')
 await tab.evaluate(()=>window.QA.climate.configure({force:0,temp:20.3}))
 await tap('204/out_win1','204/out_win2','204/in_win1','204/ceiling_fan_0')
 const fan=await sample('fan',3400)
 assert(fan.ach===0&&fan.circ[0][1]<-1&&fan.circ[0][2]>0)
 await tab.evaluate(()=>{
  const q=window.QA
  q.ui.go('r213',false,false,false)
  q.climate.configure({force:8,dir:236.25,temp:18,trace:true})
 })
 await tap('213/curtain_outer0_a','213/out_win0','213/out_win1','213/in_win0')
 const curtain=await sample('curtains',2900)
 assert(curtain.ach>0&&curtain.open.length>=3)
 assert(errors.length===0)
 writeFileSync(join(folder,'vent.json'),JSON.stringify(log,null,2))
}finally{await browser.close()}
