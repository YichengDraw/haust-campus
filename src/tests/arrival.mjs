import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
const [file,folder,platform='desktop']=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const mobile=platform==='touch',v=mobile?{width:393,height:852}:{width:1512,height:882}
const tab=await browser.newPage({viewport:v,hasTouch:mobile,isMobile:mobile})
const errors=[],log={}
tab.on('pageerror',e=>{console.log('PageError',e.stack?.slice(0,460));errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<4)console.log(m.type(),m.text().slice(0,560))})
const wait=ms=>tab.waitForTimeout(ms)
const click=async s=>mobile?tab.tap(s,{timeout:4500}):tab.click(s,{timeout:4500})
const snap=async name=>{await wait(320);await tab.screenshot({path:join(folder,name+'.jpg'),quality:94})}
try{
 const t=Date.now()
 await tab.goto(pathToFileURL(resolve(file)).href)
 await tab.waitForSelector('#enter:enabled',{timeout:26000})
 console.log('load',Date.now()-t)
 await snap('01-home');await click('#enter');await wait(750)
 await snap('02-gate');await click('[data-open="weather"]');await snap('03-air')
 await click('[data-weather="storm"]');await wait(650);await snap('04-storm')
 await click('[data-weather="day"]')
 await click('[data-open=places]');await snap('05-home')
 await click('[data-page=try]');await snap('06-highlight')
 await click('[data-place=fountain]');await wait(750)
 await snap('07-fountain')
 await click(mobile?'#interact':'#render')
 await wait(1400);await snap('08-water')
 await click('[data-open=options]');await snap('09-help')
 await click('[data-action=flow]');await snap('10-meter')
 await click('[data-action=resetWater]');await click('#closeDock')
 for(const id of ['piano','chalk','lab','wash','r104','r209','r213','r204','ball','pitch','pong','flagpole']){
  await tab.evaluate(id=>{QA.ui.go(id)},id)
  await wait(420)
  log[id]=await tab.evaluate(()=>{
   const {camera,phys:p}=QA
   const a=p.pick()
   const pose=p.player.translation()
   const touch=p.world.intersectionWithShape(pose,p.avatar.rotation(),p.avatar.shape,undefined,undefined,p.avatar)
   return {at:camera.position.toArray().map(x=>+x.toFixed(3)),id:a?.a.record.id,overlap:touch?.handle??null,ground:p.grounded(),fps:+QA.fps.toFixed(2)}
  })
  console.log(id,JSON.stringify(log[id]))
  if(!mobile||['piano','r204'].includes(id))await snap('15-'+id)
 }
 await click('[data-open=options]');await click('[data-action=camera]');await snap('20-photo')
 await click('[data-action=compose]');await snap('21-compose')
}finally{
 writeFileSync(join(folder,'check.json'),JSON.stringify({errors,log},null,2))
 if(errors.length)process.exitCode=1
 await browser.close()
}

