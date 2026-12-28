import * as T from 'three'
import {unpackScene,texturePack,geometry,byId as el,UP,clamp} from './library.js'
import {setupLighting} from './light.js'
import {initSolver,physics} from './avatar.js'
import {CampusAudio} from './acoustics.js'
import {createWater} from './liquid.js'
import {createLiquidView} from './liquidView.js'
import {createClimate} from './skyDriver.js'
import {photography} from './photography.js'
import {slateTools} from './chalk.js'
import {controls} from './interact.js'

let msgTimer,visible=true
const waitFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve))
function notify(text,ms=2600){
 clearTimeout(msgTimer)
 const e=el('message')
 e.textContent=text;e.hidden=false
 msgTimer=setTimeout(()=>e.hidden=true,ms)
}
function error(err){
 console.error(err?.stack||err)
 const e=el('error')
 el('cover').hidden=false;el('cover').classList.remove('exit')
 e.hidden=false;e.textContent='实时漫游需要支持 WebGL 2 的浏览器。可以打开旁边的全景漫游，或启用图形加速后刷新。'
 el('enter').disabled=true;el('percent').textContent='请刷新重试'
}
function progress(v){
 const p=Math.round(v*100)+'%'
 el('percent').textContent='准备中 '+p
 el('progress').style.width=p
}
async function boot(){
 const solver=initSolver(),canvas=el('render')
 const mobile=matchMedia('(pointer: coarse)').matches
 document.body.classList.toggle('mobile',mobile)
 const state={started:false,mobile,changed:true,auto:true,scale:clamp(devicePixelRatio,1,mobile?1.25:1.5),quality:mobile?0:1,angle:'normal',
  measure:true,stats:false,taking:false,pixels:mobile?2560:3840,sensitivity:1,tempo:1,exposure:0,autoEV:true}
 const renderer=new T.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:true})
 renderer.outputColorSpace=T.SRGBColorSpace
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(66,innerWidth/innerHeight,.033,460)
 camera.up.copy(UP)
 progress(.03)
 const {metadata,buffer}=unpackScene()
 function resize(){
  const ratio=Math.min(state.scale,Math.sqrt((state.mobile?2.42:7.2)*1e6/(innerWidth*innerHeight)))
  renderer.setSize(Math.round(innerWidth*ratio),Math.round(innerHeight*ratio),false)
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix()
  state.changed=true
 }
 resize();progress(.15)
 const maps=await texturePack(metadata,renderer,x=>progress(.16+x*.29))
 const style=setupLighting(metadata,renderer,scene,camera,maps)
 const world=await geometry(metadata,buffer,scene,style,x=>progress(.45+x*.31))
 await solver
 const audio=new CampusAudio(),phys=physics(world,metadata,scene,camera,style,audio,notify,120)
 const climate=createClimate({scene,camera,metadata,style,phys,audio})
 const water=createWater({phys,camera,audio,notify,hydro:climate.hydro})
 const liquid=createLiquidView({THREE:T,renderer,scene,camera,style,metadata})
 const photo=photography(renderer,camera),slate=slateTools(metadata,maps,style)
 let frame=0,seconds=0,list=[],last=0,previous=0,sample=0,ready=false,frames=0,fps=0,frozen=false
 function lens(value){camera.fov=clamp(value,16,91);camera.updateProjectionMatrix()}
 function quality(v){
  state.quality=photo.settings.quality=v
  style.setQuality(v);state.changed=true
 }
 function draw(dt=0,moving=false){
  const r=photo.draw(style,world,liquid,list,frame++,dt,{seconds,moving,change:state.changed,exposure:state.exposure,autoEV:state.autoEV})
  state.changed=false
  return r
 }
 let capturing=false
 function capture(label){
  if(capturing)return
  capturing=true
  const width=state.pixels,height=width/camera.aspect,scale=state.quality
  const b=width/Math.max(width,height)
  try{
   renderer.setSize(Math.round(width*b),Math.round(height*b),false)
   quality(2);draw()
   const name='科大附小 · '+label+' · '+climate.state.name+' '+new Date().toISOString().slice(11,19).replaceAll(':','')+'.png'
   canvas.toBlob(blob=>{
    capturing=false
    if(!blob){notify('本次照片保存失败，请试试小一档尺寸');return}
    const a=document.createElement('a')
    const url=URL.createObjectURL(blob)
    a.download=name;a.href=url;document.body.appendChild(a);a.click();a.remove()
    setTimeout(()=>URL.revokeObjectURL(url),30000)
    notify(Math.round(width*b)+' × '+Math.round(height*b)+'　照片已生成')
   },'image/png')
  }catch(e){capturing=false;notify('无法保存，请试试小一档尺寸');console.error(e)}
  finally{quality(scale);resize();draw();last=0}
 }
 const actions={quality,lens,resize,capture}
 const env={state,renderer,scene,camera,metadata,style,world,phys,water,liquid,climate,photo,slate,audio,actions,notify}
 const input=controls(env),ui=input.ui
 function step(dt){
  seconds+=dt
  const m=input.update(dt,seconds)
  const air=climate.update(dt,seconds,m.indoor)
  list=water.update(dt,air)
  draw(dt,m.moving)
  if(seconds-previous>.216||previous===0){ui.locate();ui.metrics();previous=seconds}
 }
 function animate(t){
  if(!visible||!state.started||frozen)return
  const gap=last?(t-last)/1000:1/60
  last=t
  step(clamp(gap,.001,.10)*state.tempo)
  if(!sample)sample=t
  frames++
  if(t-sample>1300){
   fps=frames*1000/(t-sample)
   if(state.stats)el('hudStats').textContent=`${fps.toFixed(1)} fps　${canvas.width} × ${canvas.height}　物理 120 Hz`
   sample=t;frames=0
   if(state.auto&&frame>48&&!state.taking&&ui.active!=='options'){
    const k=state.scale
    if(fps<25&&k>.599)state.scale=Math.max(.55,k-.1)
    else if(fps>53&&k<Math.min(devicePixelRatio,1.5)-.049)state.scale=Math.min(k+.05,1.5)
    if(k!==state.scale)resize()
   }
  }
  requestAnimationFrame(animate)
 }
 function start(key,gesture){
  if(!ready||state.started)return
  state.started=true
  if(gesture)input.speak(true,true)
  ui.go(key||'gate',false,false,false)
  el('cover').classList.add('exit');el('hud').hidden=false
  input.guide()
  setTimeout(()=>el('cover').hidden=true,540)
  requestAnimationFrame(animate)
 }
 addEventListener('resize',resize)
 addEventListener('visibilitychange',()=>{
  if(document.hidden){visible=false;input.stop();audio.ctx?.suspend?.()}
  else if(!visible){visible=true;last=sample=frames=0;if(audio.enabled)audio.resume();requestAnimationFrame(animate)}
 })
 addEventListener('pagehide',()=>{visible=false;audio.ctx?.suspend?.()})
 addEventListener('pageshow',e=>{if(e.persisted){visible=true;last=0;requestAnimationFrame(animate)}})
 canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();visible=false;error(Error('WebGL context lost'))})
 canvas.addEventListener('webglcontextrestored',()=>location.reload())
 progress(.81);await waitFrame()
 quality(state.quality);phys.warp('gate');input.fromCamera();ui.header()
 await liquid.warmup()
 progress(.91);await waitFrame()
 step(.016)
 progress(.99);await waitFrame()
 ready=true
 el('enter').disabled=false;el('enter').onclick=()=>start(location.hash.slice(1)||'gate',true)
 el('percent').textContent='进入校园';el('cover').classList.add('ready')
 if(__QA__)window.QA={...env,input,ui,step,draw,get seconds(){return seconds},get fps(){return fps},freeze(v){if(v===frozen)return;frozen=v;if(!v){last=0;requestAnimationFrame(animate)}}}
 if(location.hash.length>1)start(location.hash.slice(1),false)
 console.log('CAMPUS_READY')
}
boot().catch(error)
