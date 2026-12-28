import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const [file,folder,platform='desktop',mode='all']=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const mobile=platform==='touch',v=mobile?{width:393,height:852}:{width:1440,height:836}
const tab=await browser.newPage({viewport:v,hasTouch:mobile,isMobile:mobile})
const errors=[],log={}
tab.on('pageerror',e=>{console.log('PageError',e.stack?.slice(0,460));errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<4&&m.type()==='error')console.log(m.type(),m.text().slice(0,1300))})
const wait=ms=>tab.waitForTimeout(ms)
const click=async s=>mobile?tab.tap(s,{timeout:4200}):tab.click(s,{timeout:4200})
async function snap(name,timeout=320){
 await wait(timeout)
 await tab.screenshot({path:join(folder,name+'.jpg'),type:'jpeg',quality:94})
 log[name]=await tab.evaluate(()=>{
  let {style,phys,camera,climate,world,renderer,fps}=window.QA
  const gl=renderer.getContext()
  return {room:world.roomOf(camera.position)?.id,heading:style.u.heading.value,ev:Math.log2(style.u.exposure.value),elev:climate.live.solar?.elevation,
   fps:+fps.toFixed(2),on:style.u.lamps.value[16],error:gl.getError()}
 })
 console.log(name,JSON.stringify(log[name]))
 if(errors.length)throw Error(errors[0].slice(0,200))
}
try{
 const t=Date.now()
 await tab.goto(pathToFileURL(resolve(file)).href+'#r204')
 await tab.waitForFunction(()=>window.QA&&window.QA.state.started,null,{timeout:36000})
 console.log('load',Date.now()-t)
 await wait(1000)
 await tab.evaluate(()=>{const q=window.QA;q.state.auto=false;q.actions.quality(2)})
 await click('#climateBtn')
 await click('[data-action=sun]')
 await snap('controls')
 await click('[data-moment="1215"]')
 await click('[data-action="local"]')
 await snap('controls-night',720)
 assert(log['controls-night'].elev<0&&log['controls-night'].on===0)
 await click('[data-action="lit"]')
 await click('[data-action="autoSun"]')
 await click('#closeDock')
 await tab.evaluate(()=>{const q=window.QA;q.ui.close();document.querySelector('#hud').hidden=true})
 const shots=[['204day','day'],['204off','day',false],['204cloud','cloud'],['204sunset','gold'],
 ['204night','night'],['204night-off','night',false],['204sunrise','day',false,384],['204warm','night',true,null,3000],
 ['213gold','gold',false,null,5800,'r213'],['213day','day',true,null,5500,'r213'],
 ['hall','day',true,null,5500,'ground'],['eveHall','night',true,null,5500,'ground'],
 ['gate','day',true,null,5500,'gate'],['path','night',true,null,5500,'willow'],['gate-night','night',true,null,5500,'gate'],
 ['west','day',true,null,5500,'west'],['pitch','dusk',true,null,5500,'pitch']]
 for(const [tag,sky,on=true,minute=null,temp=5500,id='r204'] of shots){
  if(mobile&&tag!=='204night')continue
  if(mode!=='all'&&!mode.split(',').includes(tag))continue
  await tab.evaluate(([sky,on,minute,temp,id])=>{
   const q=window.QA
   q.ui.go(id,false,false,false)
   q.climate.configure({calendar:false,kelvin:temp})
   q.climate.preset(sky)
   if(minute!=null)q.climate.configure({minute,dayNumber:172,cloudCover:0})
   q.phys.setLights('all',on)
   q.state.changed=true
  },[sky,on,minute,temp,id])
  await snap(tag,1320)
 }
 writeFileSync(join(folder,'photometry.json'),JSON.stringify(log,null,2))
}finally{await browser.close()}

