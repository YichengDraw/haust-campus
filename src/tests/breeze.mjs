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
async function snap(name,timeout=320){
 await wait(timeout)
 await tab.screenshot({path:join(folder,name+'.jpg'),type:'jpeg',quality:93})
 log[name]=await tab.evaluate(async()=>{
  let {style,phys,camera,climate,world,renderer,fps}=window.QA
  let gl=renderer.getContext(),d=climate.field,{maxCFL,residual,maxSpeed,maxDepth,seconds,lag}=climate.hydro.metrics
  let k=phys.ids.get('flag').group.children.find(m=>m.geometry.attributes.uv).geometry.attributes.position.array
  let status={wind:climate.state.force,direction:climate.state.dir,ref:d.speed,v:d.local.toArray(),flag:d.flag.toArray(),scale:d.scale,
   airborne:d.sky.toArray(),trail:climate.state.trace,dev:Math.abs(k.reduce((a,b)=>Math.max(a,Math.abs(b)),0)),
   room:world.roomOf(camera.position)?.id,ev:Math.log2(style.u.exposure.value),fps:+fps.toFixed(2),error:gl.getError(),
   sample:d.available,serial:d.serial,maxCFL,residual,maxSpeed,maxDepth,seconds,lag}
  return status
 })
 const q=log[name]
 console.log(name,q.fps,'fps',q.ref.toFixed(1),Math.hypot(...q.v).toFixed(2),Math.hypot(...q.flag).toFixed(2),q.dev?.toFixed(2),q.error,q.maxCFL,q.residual,q.lag)
 assert(q.error===0&&q.sample&&q.dev>0&&q.dev<4&&q.maxCFL<=.341&&Math.abs(q.residual)<1.e-6)
 if(errors.length)throw Error(errors[0].slice(0,200))
}
try{
 const t=Date.now()
 await tab.goto(pathToFileURL(resolve(file)).href+'#willow')
 await tab.waitForFunction(()=>window.QA&&window.QA.state.started,null,{timeout:55000})
 console.log('load',Date.now()-t)
 await wait(920)
 await click('#climateBtn')
 await click('[data-toggle=trace]')
 await snap('breeze',1150)
 await click('[data-weather=storm]')
 await snap('storm',1990)
 await click('#closeDock')
 for(const [tag,id,sky,force,dir,temp,trace] of [['dawn','willow','day',3,247.5,20,true],
  ['yard','flagpole','day',6,192,23,true],['still','flagpole','day',0,0,19,true],
  ['gale','flagpole','storm',12,210,19,false],['snow','ground','snow',6,121,-3,false],
  ['shade','r209','cloud',7,360,11,false],['hall','fountain','rain',9,122,28,false],
  ['wind','r213','gold',3,189,19,false],['gate','gate','night',2,157,19,false]]){
  if(mobile&&!['still','gale','snow'].includes(tag))continue
  await tab.evaluate(([id,sky,force,dir,temp,trace])=>{
   const q=window.QA
   q.ui.go(id,false,false,false);q.climate.preset(sky)
   q.climate.configure({force,dir,temp,gust:false,trace,speed:sky==='storm'?8:1})
   q.state.changed=true
  },[id,sky,force,dir,temp,trace])
  await snap(tag,tag==='gale'?3600:1900)
 }
 assert(log.still.ref===0&&Math.abs(log.gale.ref-34.5)<.08)
 await tab.evaluate(()=>window.QA.climate.hydro.flush())
 writeFileSync(join(folder,'wind.json'),JSON.stringify(log,null,2))
}finally{await browser.close()}
