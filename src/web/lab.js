import * as T from 'three'
import {unpackScene,texturePack,geometry,byId,V,UP} from './library.js'
import {setupLighting} from './light.js'
import {initSolver,physics} from './avatar.js'
import {CampusAudio} from './acoustics.js'
import {createWater} from './liquid.js'
import {createLiquidView} from './liquidView.js'
import {createClimate} from './skyDriver.js'
import {photography} from './photography.js'
async function boot(){
 const solver=initSolver()
 const renderer=new T.WebGLRenderer({canvas:byId('render'),antialias:true,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:true})
 renderer.outputColorSpace=T.SRGBColorSpace
 const {metadata,buffer}=unpackScene()
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(66,innerWidth/innerHeight,.033,460)
 camera.up.copy(UP);renderer.setSize(innerWidth,innerHeight,false)
 const progress=v=>byId('percent').textContent=Math.round(v*100)+'%'
 const images=await texturePack(metadata,renderer,x=>progress(.33*x))
 const style=setupLighting(metadata,renderer,scene,camera,images)
 const world=await geometry(metadata,buffer,scene,style,x=>progress(.34+x*.658))
 await solver
 const audio=new CampusAudio(),phys=physics(world,metadata,scene,camera,style,audio,console.log,120)
 const climate=createClimate({scene,camera,metadata,style,phys,audio})
 const water=createWater({phys,camera,audio,notify:console.log,hydro:climate.hydro}),liquid=createLiquidView({THREE:T,renderer,scene,camera,style,metadata})
 const photo=photography(renderer,camera)
 phys.warp('gate')
 byId('cover').remove()
 let frame=0,seconds=0,level=1
 function view(id,key='day',quality=1,aspect=innerWidth/innerHeight,mode='camera'){
  const v=metadata.cameras.find(c=>c.id===id)||metadata.anchors.find(a=>a.id===id)
  if(!v)throw Error('No view '+id)
  camera.position.fromArray(v.p);camera.lookAt(V(v.look))
  camera.aspect=aspect
  camera.fov=v.lens?2*Math.atan(18/v.lens/Math.max(aspect,1))*180/Math.PI:69
  camera.updateProjectionMatrix()
  if(key!==window.sky){climate.preset(key);window.sky=key}
  style.setQuality(quality);level=quality
  draw(.016,true)
 }
 function draw(dt=.016,c=false){
  seconds+=dt
  const weather=climate.update(dt,seconds,world.roomOf(camera.position)?1:0)
  const list=water.update(dt,weather)
  photo.settings.quality=level
  const result=photo.draw(style,world,liquid,list,frame++,dt,{seconds,change:c})
  if(result)return [result.calls,result.triangles]
  return [renderer.info.render.calls,renderer.info.render.triangles]
 }
 if(__QA__)Object.assign(window,{QA:{renderer,style,world,scene,camera,metadata,view,draw,phys,water,liquid,climate,photo}})
 view(location.hash.slice(1)||'path')
 console.log('CAMPUS_READY')
}
boot().catch(e=>{console.error(e.stack);const err=document.createElement('p');err.id='error';err.textContent=e.message;document.body.appendChild(err)})
