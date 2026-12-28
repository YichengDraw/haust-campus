import * as T from 'three'
import {materials,V,clamp,smooth,UP} from './library.js'
import vertexSource from './campus.vert.glsl'
import common from './common.glsl'
import display from './sky.glsl'
import probeSource from './probes.glsl'
import seasons from './seasons.glsl'
import surfaceSource from './campus.frag.glsl'
const v3=(...p)=>new T.Vector3(...p)
const M=T.Matrix4
const skies={
 mist:  [-.78,.39,[.06,.07,.078],[.466,.482,.481],[.763,.785,.77],[.932,.984,1.],[0,1,0,0],.027,.10,.09,0,0,1.005],
 storm: [-1.44,.57,[.07,.092,.105],[.153,.193,.26],[.345,.398,.469],[.325,.428,.583],[0,1,0,0],.032,.04,.83,1,.12,.925],
 snow:  [-.75,.57,[.205,.209,.22],[.564,.602,.659],[.914,.918,.945],[1.03,1.05,1.12],[0,1,0,0],.02,.22,.28,0,.013,1.07],
 frost: [-1.77,.39,[1.21,1.064,.954],[.396,.485,.552],[.845,.891,.996],[1.,1.,1.04],[.88,.12,0,0],.008,.92,.23,0,0,1.05],
 squall:[-1.22,.53,[.12,.13,.149],[.363,.406,.482],[.689,.738,.829],[.70,.812,.904],[0,1,0,0],.035,.09,.88,0,.08,1.04],
 night: [-2.88,.38,[.055,.068,.114],[.007,.014,.031],[.014,.024,.061],[.034,.058,.118],[0,0,0,1],.022,.30,.35,0,1,1.024],
 day:   [-1.04,.717,[1.142,1.015,.835],[.343,.39,.456],[.77,.851,.911],[1,.99,.964],[1,0,0,0],.0100,1.0,.41,0,0,1.03],
 dawn:  [-.47,.38,[1.36,1.01,.706],[.321,.365,.419],[.934,.831,.71],[1.17,1.,.91],[.775,0,.225,0],.012,1.,.32,0,0,1.08],
 rain:  [-1.44,.57,[.215,.227,.23],[.33,.386,.46],[.58,.642,.702],[.62,.692,.792],[0,1,0,0],.024,.15,.798,1,0,.954],
 cloud: [-1.12,.76,[.201,.188,.16],[.488,.506,.555],[.88,.906,.945],[1.01,1.,1.],[0,1,0,0],.011,.21,.38,0,0,1.04],
 gold:  [-2.52,.29,[1.55,.836,.357],[.362,.335,.351],[1.1,.732,.435],[1.26,.894,.707],[0,0,1,0],.017,.994,.384,0,.12,1.041],
 dusk:  [-2.56,.112,[.1,.067,.042],[.062,.084,.151],[.247,.252,.351],[.253,.246,.344],[0,0,0,1],.020,0,.25,0,1,1.14]
}
export function setupLighting(meta,renderer,scene,camera,maps){
 const u={};const put=(key,value)=>u[key]={value}
 put('airScale',-1);put('airLattice',null)
 for(let i=0;i<5;i++)put('layer'+i,maps[i])
 put('skyDome',maps.sky)
 put('transport',meta.transfer?1:0)
 put('wetPatch',new Float32Array(16));put('wetCount',0)
 for(let j=1;j<4;j++)put('transfer'+j,meta.transfer?maps[5+j]:maps[5])
 put('solarBands',new T.Vector4(1,0,0,0));put('sunWest',0)
 put('lodge',1);put('roomGain',1);put('lampTint',v3(1.,.969,.891))
 put('props',materials(meta));put('lightField',maps[5])
 for(const k of ['sun','skyTint','horizon','sunColor','ambientColor'])put(k,new T.Vector3())
 for(const k of ['objectState','skyMix'])put(k,new T.Vector4())
 for(const k of ['shadowNear','shadowFar','reflection'])put(k,null)
 for(const k of ['seconds','vegetation','rain','evening','exposure','heading','wind','fog','activeSun','readNear','sunWeight','reflectMix'])put(k,0)
 for(const k of ['weatherFog','haze','snow','wetness','depthHint','hydroLive','frost','reflectOutside'])put(k,0)
 put('windVel',new T.Vector2(3.9,1.22));put('waterMap',null);put('roofMap',null)
 put('probeAtlas',maps.probes||maps[5]);put('hasProbe',meta.probes?1:0)
 put('projection',new T.Vector4(0,0,0,0));put('projectDir',new T.Vector3())
 put('clipY',-500);put('verticalMirror',0);put('isPlaneTree',0)
 put('probePoint',new Float32Array(meta.probes?.centers.flat()||224))
 put('roomBox',new Float32Array(meta.probes?.bounds.flat()||104))
 put('lamps',new Float32Array(26).fill(1))
 put('clipFloor',-1000);put('lightProjFar',new M());put('lightProjNear',new M());put('reflectionProj',new M());put('invShadow',new T.Vector2())
 const mat=(vs,fs,options={})=>new T.ShaderMaterial({uniforms:u,vertexShader:vs,fragmentShader:fs,glslVersion:T.GLSL3,side:T.DoubleSide,...options})
 const surface=mat(vertexSource,common+display+seasons+surfaceSource.replace('/*probe*/',probeSource))
 const translucent=mat(vertexSource,common+display+seasons+surfaceSource.replace('/*probe*/',probeSource),{transparent:true,depthWrite:false,forceSinglePass:true})
 const shadowMat=mat('#define SHADOWPASS\n'+vertexSource,common+'void main(){if(params.x>2.5 && pixels().a < max(.35,params.w))discard; outputPixel=vec4(1.);}',{colorWrite:false})
 const skyMat=mat('out vec3 dir; void main(){dir=position;vec4 p=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);gl_Position=p.xyww;}',
  'in vec3 dir;out vec4 pixel;'+display+'void main(){vec3 R=normalize(dir);pixel=vec4(displayRGB(outdoors(R,.03)),1.);}',{depthWrite:false,side:T.BackSide})
 const sky=new T.Mesh(new T.SphereGeometry(500,24,16),skyMat)
 sky.renderOrder=-900;sky.frustumCulled=false;sky.name='天空';scene.add(sky)
 function shadowCamera(w){
  const cam=new T.OrthographicCamera(-w,w,w,-w,.08,285)
  cam.up.set(0,0,1);cam.layers.set(2)
  return cam
 }
 function shadowTarget(size){
  const depthTexture=new T.DepthTexture(size,size,T.UnsignedIntType)
  depthTexture.compareFunction=T.LessEqualCompare;depthTexture.magFilter=T.LinearFilter;depthTexture.minFilter=T.LinearFilter
  return new T.WebGLRenderTarget(size,size,{depthTexture,stencilBuffer:false,magFilter:T.NearestFilter,minFilter:T.NearestFilter,samples:0,generateMipmaps:false})
 }
 const camFar=shadowCamera(68),camNear=shadowCamera(12.81)
 let whole,local,mirror,quality=1,staticDirty=true,nearDirty=true,nearFrame=-10
 const mcam=camera.clone(),point=new T.Vector3()
 const center=v3(1e3,0,0),target=v3(-3.,31.5,2.),visit=new T.Vector3()
 function setQuality(k){
  quality=k
  const big=quality===0?2048:4096,small=quality===0?1024:quality===2?3072:2048
  if(!whole||whole.width!==big){whole?.dispose();whole=shadowTarget(big);staticDirty=true}
  if(!local||local.width!==small){local?.dispose();local=shadowTarget(small);nearDirty=true}
  renderer.initRenderTarget(whole);renderer.initRenderTarget(local)
  u.invShadow.value.set(1/big,1/small)
  u.shadowNear.value=local.depthTexture;u.shadowFar.value=whole.depthTexture
 }
 function updateShadow(cam,tex,focus,matrix){
  cam.position.copy(focus).addScaledVector(u.sun.value,126);cam.lookAt(focus);cam.updateMatrixWorld()
  matrix.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse)
  scene.overrideMaterial=shadowMat
  renderer.setRenderTarget(tex);renderer.clear();renderer.render(scene,cam);renderer.setRenderTarget(null)
  scene.overrideMaterial=null
 }
 let skyName='day',astronomy=null
 function weightSun(direction){
  const w=meta.transfer.suns.map(p=>Math.pow(1.0055-direction.dot(V(p)),-1.87))
  const total=w.reduce((s,e)=>s+e,0)
  u.solarBands.value.fromArray(w).multiplyScalar(1/total)
  u.sunWest.value=w[4]/total
 }
 function setSky(key){
  if(!(key in skies))return
  skyName=key;astronomy=null
  const [az,el,sunColor,ambient,horizon,tint,mix,fog,power,wind,rain,evening,exp]=skies[key]
  u.sun.value.set(Math.cos(az)*Math.cos(el),Math.sin(az)*Math.cos(el),Math.sin(el))
  u.heading.value=az
  if(meta.transfer)weightSun(u.sun.value)
  u.sunColor.value.fromArray(sunColor);u.ambientColor.value.fromArray(ambient);u.horizon.value.fromArray(horizon);u.skyTint.value.fromArray(tint);u.skyMix.value.fromArray(mix)
  u.fog.value=fog;u.wind.value=wind;u.rain.value=rain;u.evening.value=evening;u.sunWeight.value=power
  u.activeSun.value=power>.001?1:0;staticDirty=true;nearDirty=true
 }
 function setSun(input){
  astronomy=input
  u.sun.value.fromArray(input.vector)
  u.heading.value=input.angle
  u.evening.value=input.evening
  u.skyMix.value.fromArray(input.skyMix)
  u.sunColor.value.fromArray(input.sun);u.ambientColor.value.fromArray(input.ambient)
  u.skyTint.value.fromArray(input.tint);u.horizon.value.fromArray(input.horizon)
  u.fog.value=input.fog;u.sunWeight.value=input.power
  u.activeSun.value=input.power>.001?1:0
  if(meta.transfer)weightSun(u.sun.value)
  resetShadows(true)
 }
 function objectUniform(renderer,scene,cam,geom,material){
  const d=this.userData
  u.vegetation.value=d.simFlag?0:d.surface;u.isPlaneTree.value=d.planeTree?1:0
  if(material!==shadowMat){
   u.transport.value=meta.transfer&&!d.blend&&!d.surface&&!d.zone?.startsWith('distant')&&!['prop','fan','net','flag','foldgate'].includes(d.actor?.record.kind)?1:0
   const ri=d.room?(d.room%100-1)+(d.room>200?13:0):-1
   const a=d.actor,r=a?.record
   const screen=r?.mode==='screen'
   const state=r?.kind==='screenRoll'?Number(d.projector?.on!==false):r?.kind==='toggle'?Number(a.on):1.
   u.objectState.value.set(state,r?.kind==='screenRoll'?2:screen?1:0,a?.focus??0,ri)
  }
  material.uniformsNeedUpdate=true
 }
 let studio=null
 function mirrorFloor(room,frame,world){
  u.reflectMix.value=0.
  let pane=false,paneY=0.
  if(quality&&room?.id==='213'){
   studio??=world.actors.find(a=>a.record.id==='213/arts_mirror')
   const center=studio?.group.position
   if(center){
    camera.getWorldDirection(point)
    paneY=center.y+.037
    const dx=center.x-camera.position.x,dy=paneY-camera.position.y,dz=center.z-camera.position.z
    pane=dy<-.006&&dx*point.x+dy*point.y+dz*point.z>Math.hypot(dx,dy,dz)*.35-1.44
   }
  }
  u.verticalMirror.value=pane?1:0
  const outside=!room&&quality>0&&u.hydroLive.value>.5&&(u.wetness.value>.16||u.rain.value>.15)&&camera.position.z<15.
  u.reflectOutside.value=outside?1:0
  if(!pane&&!outside&&(quality<2||!room||!['class','music','lab','computer','office','reading','meeting','media','nap','art','dining'].includes(room.kind)))return
  const z=outside?.008:room.z0
  const w=clamp(Math.round(renderer.domElement.width*(pane?.82:outside?(quality>1?.61:.39):.52)),448,1280),h=Math.min(1720,Math.round(w/camera.aspect))
  if(!mirror||mirror.width!==w||mirror.height!==h){
   mirror?.dispose();mirror=new T.WebGLRenderTarget(w,h,{magFilter:T.LinearFilter,minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true,depthBuffer:true})
  }
  mcam.position.copy(camera.position)
  if(pane)mcam.position.y=2*paneY-mcam.position.y
  else mcam.position.z=2*z-mcam.position.z
  mcam.projectionMatrix.copy(camera.projectionMatrix);mcam.projectionMatrixInverse.copy(camera.projectionMatrixInverse)
  camera.getWorldDirection(point);if(pane)point.y*=-1;else point.z*=-1
  mcam.up.set(0,1,0).applyQuaternion(camera.quaternion);if(pane)mcam.up.y*=-1;else mcam.up.z*=-1
  mcam.lookAt(point.add(mcam.position));mcam.updateMatrixWorld()
  u.reflectionProj.value.multiplyMatrices(mcam.projectionMatrix,mcam.matrixWorldInverse)
  u.clipY.value=pane?paneY+.002:-500;u.clipFloor.value=pane?-1000:z+.003;u.reflection.value=null
  renderer.setRenderTarget(mirror);renderer.clear();renderer.render(scene,mcam);renderer.setRenderTarget(null)
  u.reflectMix.value=1.;u.reflection.value=mirror.texture;u.clipFloor.value=-1000.;u.clipY.value=-500
 }
 // Meter samples are read asynchronously from a reduced camera buffer.
 let measured=null,lastSky=0
 function meter(luminance,ev,token){
  if(luminance>0&&token===lastSky)measured=.172/luminance
 }
 function draw(world,frame,dt,{seconds=0,moving=false,change=false,exposure=0,skip=false,autoEV=true,target:output=null}={}){
  const pos=camera.position,room=world.roomOf(pos)
  const indoors=room?1.:pos.y>55&&pos.y<65.9&&Math.abs(pos.x)<37.85?.56:pos.y>47.68&&pos.y<55.43&&Math.abs(pos.x)>12.58&&Math.abs(pos.x)<37.85?.86:0.
  const shadowPhase=pos.y<8.5&&pos.x<5.9&&pos.x> -4.3&&pos.z<4.45?1.:(pos.y<35&&pos.y>=5&&Math.abs(pos.x)<3.&&pos.z<4?.64:0.)
  const lodge=pos.x>3.78&&pos.x<7.2&&pos.y>.4&&pos.y<4.59&&pos.z<3.3,tool=pos.x< -41.8&&pos.x> -45.5&&pos.y>36.64&&pos.y<42.08&&pos.z<2.72
  const ri=room?(+room.id>200?13:0)+(+room.id%100)-1:-1
  const on=ri>=0?u.lamps.value[ri]:lodge?u.lodge.value:1
  const brighten=meta.transfer?(ri>=0||lodge||tool?2.13+(1-on)*.74:1.02*indoors):(ri>=0?1.01*indoors:.88*indoors)
  const base=astronomy?.comp??skies[skyName][12]
  if(change){measured=null;lastSky++}
  const anchor=base*Math.pow(2,brighten+(.78-.51*u.evening.value)*shadowPhase)
  let correction=0
  if(autoEV&&measured){
   const extent=on>0?(ri>=0||lodge||tool?1.29:.85):.61
   const meterWeight=u.evening.value*(ri<0?.37:.065)
   correction=clamp(Math.log2(measured/anchor)*(.765-meterWeight),-extent,extent)
  }
  const goal=anchor*Math.pow(2,exposure+correction)
  u.exposure.value=u.exposure.value===0||change?goal:Math.exp(smooth(Math.log(u.exposure.value),Math.log(goal),dt*(goal>u.exposure.value?2.31:4.46)))
  u.seconds.value=seconds;camera.updateMatrixWorld()
  const spill=u.projection.value
  spill.w=0.
  if(ri>=0){
   const projector=world.links.get(room.id+'_screen')
   const screen=projector?.find(a=>a.record.kind==='screenRoll')
   const active=projector?.find(a=>a.record.kind==='toggle')
   if(active?.on&&screen&&screen.value<.98){
    const p=screen.group.position
    spill.set(p.x,p.y,p.z-(screen.record.length||1.5)*.5*(1-screen.value),1-screen.value)
    u.projectDir.value.set(0,-1,0).applyQuaternion(screen.q)
   }
  }
  const useShadows=u.activeSun.value>.5&&u.sunWeight.value>.06
  if(useShadows&&staticDirty){
   world.visible(pos,quality,true);updateShadow(camFar,whole,target,u.lightProjFar.value)
   staticDirty=false;nearDirty=true
  }
  world.visible(pos,quality)
  u.readNear.value=useShadows&&quality>0?1.:0.
  if(u.readNear.value>.5){
   camera.getWorldDirection(visit);visit.z*=.26;visit.multiplyScalar(4.8).add(pos)
   if(change||center.distanceToSquared(visit)>12.25)nearDirty=true
   if(!skip&&(nearDirty||(moving&&frame-nearFrame>=3)||(frame-nearFrame>(quality===2?22:64)))){
    center.copy(visit)
    updateShadow(camNear,local,center,u.lightProjNear.value)
    nearFrame=frame;nearDirty=false
   }
  }
  mirrorFloor(room,frame,world)
  renderer.setRenderTarget(output);renderer.render(scene,camera)
 }
 function resetShadows(far=false){nearDirty=true;if(far)staticDirty=true}
 setSky('day');setQuality(1)
 return {u,meter,get epoch(){return lastSky},material:rec=>rec.blend?translucent:surface,setObject:objectUniform,draw,setQuality,setSky,setSun,resetShadows,sky,shadowMat}
}
