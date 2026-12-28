import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync,statSync} from 'node:fs'
const [file,folder,platform='desktop']=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const mobile=platform==='touch',v=mobile?{width:394,height:855}:{width:1480,height:844}
const tab=await browser.newPage({viewport:v,hasTouch:mobile,isMobile:mobile,acceptDownloads:true})
const errors=[],log={}
tab.on('pageerror',e=>{console.log('PageError',e.stack?.slice(0,580));errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<4)console.log(m.type(),m.text().slice(0,720))})
const wait=ms=>tab.waitForTimeout(ms)
const click=async s=>mobile?tab.tap(s,{timeout:4800}):tab.click(s,{timeout:4800})
const snap=async name=>{await wait(265);await tab.screenshot({path:join(folder,name+'.jpg'),quality:95})}
const go=async id=>{await tab.evaluate(id=>QA.ui.go(id,false,true),id);await wait(335)}
const act=async ()=>{if(mobile)await click('#interact');else await tab.keyboard.press('e');await wait(185)}
const hold=async(k,d)=>{await tab.keyboard.down(k);await wait(d);await tab.keyboard.up(k)}
const data=async event=>{
 const row=await tab.evaluate(()=>{
  const {phys:p,state,camera,water,ui}=QA
  const c=p.world.intersectionWithShape(p.player.translation(),p.avatar.rotation(),p.avatar.shape,undefined,undefined,p.avatar)
  const cup=p.ids.get('hall/drinking_cup_1'),v=p.pick()
  return {actualDepth:c?p.avatar.contactCollider(c,.20)?.distance:null,height:[p.avatar.halfHeight(),p.avatar.shape.halfHeight,p.player.translation().z],a:v?.a.record.id||'-',hit:c?new Uint32Array(Float64Array.of(c.handle).buffer)[0]:null,held:p.grip?.record.id,pos:camera.position.toArray().map(a=>+a.toFixed(3)),seat:p.seated?.a.record.id,ml:Math.round(cup.waterMl||0),mass:+cup.body.mass().toFixed(4),
   target:p.game.score,place:ui.here,link:document.getElementById('panorama').getAttribute('href'),fps:Math.round(QA.fps)}
 })
 console.log(event,row.a,row.hit||'-',row.held||'-',row.seat||'-',row.ml,row.mass,row.target.basketball,row.target.football,row.target.pingpong)
 log[event]=row
 return row
}
async function aim(id){
 const xy=await tab.evaluate(id=>{
  const a=QA.phys.ids.get(id),d=a.group.position.clone().project(QA.camera)
  return [innerWidth*(1+d.x)/2,innerHeight*(1-d.y)/2]
 },id)
 if(mobile)await tab.touchscreen.tap(...xy)
 else await tab.mouse.click(...xy)
 return xy
}
try{
 await tab.goto(pathToFileURL(resolve(file)).href+'#fountain')
 await tab.waitForFunction(()=>!!window.QA,null,{timeout:25000})
 await wait(740);await data('spout');await act()
 await wait(1850);await act();await wait(460);await data('water')
 log.cupXY=await aim('hall/drinking_cup_1');await wait(700);await data('lift')
 await hold('s',380);await wait(360);await snap('held')
 await hold('q',1170);await wait(580);await snap('pour');await data('spill')
 await tab.keyboard.press('z');await wait(570);await act()
 await go('piano');await data('keyboard');await act()
 log.music=await tab.evaluate(()=>[QA.audio.ctx?.state,document.getElementById('message').textContent])
 await go('chalk');await data('chalk');await act();await snap('write')
 if(await tab.isVisible('#slate canvas')){
  await click('#clearAll')
  const c=await tab.locator('#slate canvas').boundingBox()
  const drag=async paths=>{for(const path of paths){let j=0;for(const [u,v] of path){await tab.mouse.move(c.x+c.width*u,c.y+c.height*v,{steps:j===0?1:7});if(j===0)await tab.mouse.down();j++}await tab.mouse.up()}}
  await drag([[[.29,.35],[.71,.33]],[[.51,.16],[.5,.77]],[[.39,.35],[.32,.60],[.23,.73]],[[.60,.35],[.68,.62],[.75,.72]]])
  await click('[data-color="1"]')
  await drag([[[.71,.20],[.74,.16],[.76,.22],[.73,.26],[.71,.20]]])
  await snap('sign');await click('#closeSlate');await snap('onboard')
 }
 await go('lab');await data('lab');await act();await wait(640);await tab.keyboard.press('r');await wait(580);await snap('tap');await data('rotated')
 await go('wash');await data('art');await act();await wait(750);await snap('art')
 await go('smart');await data('smart');await act();await snap('off')
 await go('flagpole');await data('flag');await act();await wait(1250)
 log.flag=await tab.evaluate(()=>QA.phys.ids.get('flag').value)
 await go('r104')
 log.chair=await tab.evaluate(()=>{
  const {phys:p,camera,input}=QA
  const target=new camera.position.constructor()
  const find=QA.metadata.shapes.filter(s=>s[0]==='b'&&s[6]==='room_104'&&s[4][0]===.296).sort((a,b)=>camera.position.distanceTo(target.fromArray(a[2]))-camera.position.distanceTo(target.fromArray(b[2])))
  for(const c of find){
   target.fromArray(c[2]);target.z+=c[4][2]*.5
   if(camera.position.distanceTo(target)>2.13)continue
   camera.lookAt(target);input.fromCamera();const h=p.pick()
   if(h?.a.record.kind==='seat')return c[2]
  }
  return null
 })
 await data('stool');await act();await data('sit');await snap('seated');await act();await data('stand')
 for(const k of ['ball','pitch','pong']){
  await go(k);await data(k)
  if(k==='ball'){await act();await wait(1190);await data('hand')}
  await tab.keyboard.down('f');await wait(465);await snap('arc'+k);await tab.keyboard.up('f')
  await wait(k==='pong'?860:1765);await data(k+'score')
 }
 await go('willow');await click('[data-open=weather]')
 for(const sky of ['dawn','day','cloud','gold','dusk','night','mist','drizzle','rain','storm','clearing','sleet','snow','blizzard','thaw']){
  await click('[data-weather="'+sky+'"]')
  await wait(52)
  if(['storm','blizzard','gold'].includes(sky))await snap(sky)
 }
 await click('[data-weather="storm"]')
 for(const [key,val] of [['dir',167],['force',12],['precip',55],['temp',.5]]){
  await tab.locator('[data-num='+key+']').evaluate((e,value)=>{e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}))},val)
 }
 await click('[data-speed="30"]');await wait(1000)
 log.air=await tab.evaluate(()=>[QA.climate.state,QA.climate.live.windVector.length(),QA.climate.live.seconds,document.getElementById('meter').innerText])
 await click('[data-weather="day"]');await click('#closeDock')
 await go('r204')
 await tab.keyboard.press('p');await click('[data-action=focus]');await click('[data-pixels="3840"]');await click('[data-action=compose]')
 const download=tab.waitForEvent('download',{timeout:18000})
 await click('#shutter');await (await download).saveAs(join(folder,'screen.png'))
 log.size=statSync(join(folder,'screen.png')).size
 console.log('weather',JSON.stringify(log.air),'camera',log.size,'errors',errors.length)
}finally{
 writeFileSync(join(folder,'check.json'),JSON.stringify({errors,log},null,2))
 if(errors.length)process.exitCode=1
 await browser.close()
}

