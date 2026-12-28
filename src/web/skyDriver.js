import * as T from 'three'
import {createWeather,forceOfWind} from './weather.js'
import {floorFilm} from './spill.mjs'
import {createHydrology} from './hydrology.js'
import {setupCurtain} from './curtain.js'
import {driveFlag} from './cloth.mjs'
import {daylight,warmLight} from './solar.mjs'
import {flowField} from './flowField.js'
import {clamp,smooth,V,UP} from './library.js'

// Representative 10 m wind, m/s. Bearings are meteorological, clockwise
// from north, indicating where the wind comes from. The solver uses downwind XY.
export const winds=[0,.95,2.45,4.4,6.75,9.35,12.3,15.5,18.95,22.6,26.45,30.55,34.5]
export const windLabels=['无风','软风','轻风','微风','和风','清劲风','强风','疾风','大风','烈风','狂风','暴风','飓风']
export const windNames=['北','东北','东','东南','南','西南','西','西北']
export const windName=d=>windNames[Math.round(d/45)%8]
export const presetList=[
 // key, name, illumination, force, bearing, temperature, water equivalent
 // mm/h, haze, initial liquid and snow equivalent (mm), moisture in percent.
 ['dawn','破晓','dawn',1,80,13,0,.11,0,0,73],
 ['day','晴日','day',3,245,23,0,.01,0,0,42],
 ['cloud','阴天','cloud',2,45,16,0,.07,0,0,68],
 ['gold','夕照','gold',2,256,21,0,.041,0,0,53],
 ['dusk','蓝调','dusk',1,113,16,0,.062,0,0,60],
 ['night','夜色','night',2,336,13,0,.044,0,0,68],
 ['mist','浓雾','mist',1,90,7,0,1,0,0,98],
 ['drizzle','细雨','cloud',2,48,14,2.4,.28,.72,0,89],
 ['rain','大雨','rain',4,245,17,23,.42,3,0,94],
 ['storm','雷雨','storm',7,332,18,63,.59,5.2,0,95],
 ['clearing','雨霁','gold',2,297,17,0,.17,4,0,79],
 ['sleet','雨夹雪','snow',3,325,.9,4,.45,1,.34,89],
 ['snow','落雪','snow',2,330,-4,3.9,.45,0,4.2,87],
 ['blizzard','风雪','squall',7,345,-8,7.6,.87,0,9.6,90],
 ['thaw','雪后','frost',1,285,3,0,.09,.5,3.9,68]
].map(([id,name,light,force,dir,temp,precip,haze,rainMm,snowMm,rh])=>({id,name,light,force,dir,temp,precip,haze,rainMm,snowMm,rh}))
export const presets=Object.fromEntries(presetList.map(x=>[x.id,x]))

export function createClimate({scene,camera,metadata,style,phys,audio}){
 const air=createWeather({THREE:T,scene,camera,metadata})
 const hydro=createHydrology(T,air,metadata),u=style.u
 const field=flowField(metadata,scene,camera,phys.ids),banner=phys.ids.get('flag')
 u.airLattice.value=field.texture
 const spill=floorFilm(T,hydro,u);u.roofMap.value=air.shelters
 const cloth=driveFlag(banner)
 const curtains=[]
 for(const a of phys.ids.values()){
  const r=a.record
  if(r.kind!=='curtain')continue
  const d=new T.Vector3(1,0,0).applyQuaternion(a.q)
  const fn=setupCurtain(a.group,r,metadata)
  curtains.push({a,fn,d,window:phys.ids.get(r.window)})
 }
 const live={time:0,wind:0,windVector:new T.Vector2(),rain:0,snow:0,precip:0,haze:0,indoor:0,flash:0,airDensity:1.2,temperature:19,sun:u.sun.value}
 const state={...presets.day,speed:1,gust:true,flash:true,manual:false,keep:false,trace:false,calendar:false,dayNumber:172,minute:991,cloudCover:.03,relight:1,kelvin:5500}
 live.field=field
 const flagDrive=new T.Vector2(),eave=new T.Vector3()
 let start=0,lastPulse=-1,charge=0,thunder=0,now=0,snowCover=0,rainFilm=0,step=.74,total=0
 const variations=new T.Vector2(),previous=new T.Vector2(),aim=new T.Vector2()
 const presetsLight={sky:new T.Vector3(),ambient:new T.Vector3(),horizon:new T.Vector3(),sun:new T.Vector3()}
 function seed(r=state.rainMm,s=state.snowMm){
  hydro.reset({rainMm:r,snowMm:s})
  snowCover=s*.008;rainFilm=r
  spill(0,state,0)
  u.depthHint.value=snowCover;u.wetness.value=clamp(rainFilm/.4)
  live.seconds=0
 }
 function recover(){
  const m=presetsLight
  m.sky.copy(u.skyTint.value);m.ambient.copy(u.ambientColor.value);m.horizon.copy(u.horizon.value);m.sun.copy(u.sunColor.value)
  m.power=u.sunWeight.value;m.fog=u.fog.value
 }
 function clockLight(){
  live.solar=state.calendar?daylight(state.dayNumber,state.minute,state.cloudCover):null
  if(state.calendar)style.setSun(live.solar)
  else style.setSky(state.light)
  recover()
 }
 function lamps(){
  u.roomGain.value=state.relight
  u.lampTint.value.fromArray(warmLight(state.kelvin))
 }
 function preset(key,retain=false){
  const cfg=presets[key]||presets.day
  const wind=state.keep?[state.force,state.dir]:null
  Object.assign(state,cfg,{manual:false})
  if(wind){state.force=wind[0];state.dir=wind[1]}
  if(state.calendar)state.cloudCover=({day:.03,cloud:.94,dawn:.15,dusk:.12,night:.09,drizzle:.88,rain:.93,storm:.99,mist:1,snow:.88,blizzard:1,sleet:.91,thaw:.24,clearing:.43,gold:.18})[key]??.05
  clockLight();lamps()
  start=now
  if(!retain)seed()
  charge=cfg.id==='storm'?3.7:0;thunder=0;lastPulse=-2
  step=.7
 }
 function configure(input){
  Object.assign(state,input,{manual:true})
  state.temp=clamp(+state.temp,-20,42)
  state.precip=clamp(+state.precip,0,100)
  state.force=Math.round(clamp(+state.force,0,12));state.dir=(+state.dir+360)%360
  state.haze=clamp(+state.haze)
  const fields=Object.keys(input)
  if(fields.some(k=>['calendar','minute','dayNumber','cloudCover'].includes(k))){
   if(!('calendar' in input))state.calendar=true
   clockLight()
  }
  if(fields.some(k=>k==='relight'||k==='kelvin'))lamps()
 }
 function update(dt,time,indoor,wetStep=true){
  now=time
  const {temp,precip,force,haze}=state
  const f=clamp((temp+1)/3),rain=precip*f,snow=precip-rain
  const r=1-Math.exp(-rain/14),s=1-Math.exp(-snow/3.4)
  live.time=time;live.temperature=temp;live.indoor=indoor;live.precip=precip;live.haze=haze
  live.sun=u.sun.value;live.evening=u.evening.value
  live.rain=precip>0?f:0;live.snow=precip>0?1-f:0
  const speed=winds[force],turb=state.gust?(.081*Math.sin(1.37*time+.84)+.123*Math.sin(.527*time)+.051*Math.sin(2.411*time+1.41)):0
  const w=speed*(1+turb)
  const az=(state.dir-field.heading+(state.gust?5.9*Math.sin(time*.44)+2.12*Math.cos(time*1.48):0))*Math.PI/180
  const wind=live.windVector
  aim.set(-Math.sin(az)*w,-Math.cos(az)*w)
  wind.lerp(aim,total===0||dt===0||!speed?1:1-Math.exp(-dt*3.8))
  const speedNow=wind.length()
  field.update(dt,time,wind,temp,state.trace,banner.group.position.z)
  u.airScale.value=field.available?field.scale:-1
  // Saturation vapor pressure over liquid water and ideal gas mixture.
  const pAir=99550,pVapor=611.2*Math.exp(17.67*temp/(temp+243.5))*state.rh*.01
  live.airDensity=((pAir-pVapor)/287.05+pVapor/461.5)/(273.15+temp)
  live.wind=clamp(Math.sqrt(speedNow/26))
  live.force=forceOfWind(speedNow)
  if(charge>0&&now-start>=charge&&rain>16){
   lastPulse=now
   const flashKm=.5+Math.abs(Math.sin(time*24.75))*1.9
   thunder=time+1000*flashKm/(331.3+.606*temp)
   charge+=11.4+4.7*Math.sin(time+3.1)
  }
  if(thunder&&time>=thunder){audio.thunder?.(.93-.6*indoor);thunder=0}
  const z=time-lastPulse
  // Broad cloud illumination and a delayed rumble. A single slow pulse.
  const flash=live.flash=state.flash&&z>=0&&z<1.77?Math.exp(-z*4.35)*Math.min(1,z*14.):0
  const m=presetsLight
  const clouds=Math.max(r*.72,s*.52),day=m.power>.64
  const attenuation=day?1-.83*clouds:1
  u.sunColor.value.copy(m.sun).multiplyScalar(attenuation)
  u.ambientColor.value.copy(m.ambient).multiplyScalar((day?1-.16*clouds:1)+flash*.79)
  u.skyTint.value.copy(m.sky).multiplyScalar(attenuation+flash*.94)
  u.horizon.value.copy(m.horizon).multiplyScalar(1+flash*.76)
  u.sunWeight.value=m.power*attenuation
  u.fog.value=m.fog;u.weatherFog.value=.0009*Math.pow(haze,.9)+.0252*Math.pow(haze,2.1)
  u.rain.value=r;u.snow.value=s;u.wind.value=live.wind
  u.windVel.value.copy(wind);u.haze.value=haze
  u.frost.value=clamp((7-temp)/11)
  air.update(dt,live)
  if(wetStep){
   hydro.update(dt,{...live,speed:state.speed})
   const elapsed=dt*state.speed
   rainFilm=clamp(rainFilm+elapsed*(rain-.031-.002*Math.max(0,temp)-.007*speedNow)/3600,0,10)
   snowCover=clamp(snowCover+elapsed*(snow-Math.max(0,temp)*.19)*8/3600000,0,.45)
  }
  spill(dt,state,speedNow)
  u.depthHint.value=snowCover;u.wetness.value=clamp(rainFilm/.4)
  u.hydroLive.value=(rain+snow>0||rainFilm>0||snowCover>0||hydro.metrics.maxDepth>1e-6)?1:0
  if(dt>0){
   if(field.available)flagDrive.set(field.flag.x,field.flag.y)
   else flagDrive.copy(wind)
   cloth(dt,time,flagDrive,field.available?field.flag.z:0,live.airDensity)
   if(phys.grounded()&&u.hydroLive.value&&phys.foot.z<.26&&!phys.free){
    step+=phys.velocity.length()*dt
    if(step>.71){
     step=0
     if(phys.velocity.lengthSq()>.05)hydro.disturb(phys.foot.x,phys.foot.y,.18)
    }
   }
   for(const {a,d,fn,window} of curtains){
    if(!fn)continue
    if(field.available&&window){
     const p=window.p
     const sign=Math.sign(p.y-a.p.y)
     field.sample(p.x,p.y+1.28*sign,p.z,eave)
    }else eave.set(wind.x,wind.y,0)
    const port=field.vent?.holes.get(window?.record.id)
    const face=eave.x*d.x+eave.y*d.y
    const plume=port?.area>.002?port.exchange/port.area:0
    const local=clamp(port?.area>.002?Math.abs(face)*.042+plume*.246+(eave.rms||0)*.055:Math.abs(face)*.14+eave.length()*.026+(eave.rms||0)*.072)
    fn(dt,a.value,local,window?.value||0,time,camera.position)
   }
  }
  live.seconds=hydro.metrics.seconds
  phys.draught?.setAir(field,live.airDensity)
  phys.game.setAir?.(wind,live.airDensity,hydro,u.hydroLive.value,field)
  total++
  return live
 }
 function reset(){
  for(const c of curtains)c.fn?.reset?.()
  seed()
 }
 preset('day')
 return {air,hydro,preset,configure,state,live,seed,update,reset,curtains,field}
}
