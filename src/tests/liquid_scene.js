import * as T from 'three'
import {unpackScene,texturePack,geometry,bytes} from '../web/library.js'
import {setupLighting} from '../web/light.js'
import {createLiquidView} from '../web/liquidView.js'

function fake(r,t,radius=.00166){
 const Q=new T.Quaternion(...r.q)
 function transform(o){return new T.Vector3(...o).applyQuaternion(Q).add(new T.Vector3(...r.p))}
 const source=transform(r.outlet),bowl=transform(r.bowl)
 const positions=[],velocities=[]
 let seed=328931
 const rng=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32
 const rate=r.lpm/60000
 const v0=rate/(Math.PI*r.radius*r.radius),dv=4*Math.PI*radius**3/3
 function put(x,y,z,u,v,w){
   positions.push(source.x+x,source.y+y,source.z+z)
   velocities.push(u,v,w)
 }
 const cup=r.id.endsWith('_1_1')
 const base=cup?-.121:bowl.z-source.z+.001
 // Equal-volume ballistic stream. Independent from the production solver.
 const flight=(Math.sqrt(v0*v0-2*9.81*base)-v0)/9.81
 for(let i=0;i<rate*flight/dv;i++){
   const a=((i+.5)*dv/rate+t)%flight
   const s=v0+9.81*a
   const z=-v0*a-4.905*a*a
   const b=rng()*Math.PI*2,q=Math.sqrt(rng()*rate/(Math.PI*s))*.87
   put(Math.cos(b)*q,Math.sin(b)*q,z,.009*Math.sin(b),.009*Math.cos(b),-s)
 }
 const step=Math.cbrt(dv)
 const length=cup?.0355:.052
 for(let x=-length;x<length;x+=step)for(let y=-length;y<length;y+=step){
   const d=Math.hypot(x,y)
   if(d>length)continue
   const wave=.0016*Math.sin(450*d-t*45)*Math.exp(-21*d)
   const h=base+wave-.003*Math.exp(-d*d/.00006)
   const floor=cup?-.205:base-.0037
   for(let z=floor;z<h;z+=step){
     const speed=.44*Math.exp(-40*d)*Math.exp(-240*(h-z))
     put(x+step*(rng()-.5)*.27,y+step*(rng()-.5)*.27,z+(rng()-.5)*step*.3,
       speed*x/(d+.0001),speed*y/(d+.0001),.1*speed)
   }
 }
 for(let j=0;j<27;j++){
   const b=rng()*Math.PI*2,q=.093+rng()*.34,u=Math.cos(b)*q,v=Math.sin(b)*q
   const w=.22+rng()*.48,a=(rng()*.18+t)%(w/4.905)
   const x=u*a,y=v*a
   if(Math.hypot(x,y)<length)put(x,y,base+w*a-4.905*a*a,u,v,w-9.81*a)
 }
 return {id:r.id,count:positions.length/3,positions:new Float32Array(positions),velocities:new Float32Array(velocities),radius,rate,source:source.toArray(),temperature:r.temperature}
}
async function run(){
 const renderer=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true,alpha:false})
 renderer.setSize(innerWidth,innerHeight,false)
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(55,innerWidth/innerHeight,.033,460)
 camera.up.set(0,0,1)
 const {metadata,buffer}=unpackScene()
 for(const g of Object.values(metadata.fluid||{})){
   const arr=new Float32Array(bytes(g.key).buffer)
   g.positions=arr.subarray(0,3*g.count)
   g.velocities=arr.subarray(3*g.count)
 }
 const images=await texturePack(metadata,renderer,()=>{})
 const style=setupLighting(metadata,renderer,scene,camera,images)
 const world=await geometry(metadata,buffer,scene,style,()=>{})
 const liquid=createLiquidView({THREE:T,renderer,scene,camera,style,metadata})
 const t0=performance.now(); await liquid.warmup(); console.log("warmup",performance.now()-t0)
 let frame=0
 const gl=renderer.getContext()
 const draw=(id='fountain1',quality=1,t=0,mode='wet',sceneChange=true,radius=.00166)=>{
   const cam=id==='cup'?{p:[18.165,56.083,1.444],look:[18.052,55.761,1.159],lens:75}:metadata.cameras.find(c=>c.id===id)
   camera.position.fromArray(cam.p)
   camera.lookAt(new T.Vector3(...cam.look))
   camera.fov=2*Math.atan(18/cam.lens/camera.aspect)*180/Math.PI
   camera.updateProjectionMatrix()
   if(sceneChange)style.setQuality(quality)
   const taps=metadata.entities.filter(r=>r.water && camera.position.distanceTo(new T.Vector3(...r.p))<1.65)
   const list=mode==='dry'?[]:metadata.fluid?.[id]?[metadata.fluid[id]]:taps.map(r=>fake(r,t,radius))
   const start=performance.now()
   const target=liquid.prepare(list,{quality})
   style.draw(world,frame++,1/60,{seconds:t,change:sceneChange,target})
   if(target && mode!=='dry')liquid.draw(list,{seconds:t,quality})
   const end=performance.now()
   return {...liquid.stats,ms:end-start,errors:gl.getError()}
 }
 const bench=(id,q,mode,radius=.00166)=>{
   draw(id,q,0,mode,true,radius)
   const px=new Uint8Array(4)
   const finish=()=>gl.readPixels(1,1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px)
   finish()
   const timing=[]
   for(let i=1;i<=24;i++){
     const start=performance.now()
     const stats=draw(id,q,i/60,mode,false,radius)
     finish()
     timing.push([performance.now()-start,stats.cpu])
   }
   function summary(k){
     const a=timing.slice(3).map(v=>v[k]).sort((a,b)=>a-b)
     return [a[10],a[19]]
   }
   return {id,q,mode,radius:metadata.fluid?.[id]?.radius||radius,...liquid.stats,perFrame:summary(0),submit:summary(1)}
 }
 window.test={draw,bench,style,world,renderer,liquid,camera,scene,metadata}
}
run().catch(e=>{console.error(e.stack);window.fail=e.message})
