/* All positions are in metres, +Z is up. The camera follows a swept capsule.
   Player input and rendering can run at a different rate to the dynamics solver. */
import * as T from 'three'
import R from '@dimforge/rapier3d-compat'
import {aerodynamicLoads} from './drag.js'
import {setupSportBody,setupSportCollider,createPlay} from './play.js'
import {clamp,ease,smooth,V,Q,UP,setPose} from './library.js'

const vec=(...a)=>new T.Vector3(...a)
const DOWN=vec(0,0,-1),XUP=new T.Quaternion().setFromAxisAngle(vec(1,0,0),Math.PI*.5)
const PLAY=(4<<16)|3,STATIC=(1<<16)|7,DYNAMIC=(2<<16)|7,HELD=(2<<16)|3
const OFFSET=.009,HALF=.85,SHORT=.552,EYE=1.58,RAD=.265
const LIMIT={valve:2.45,door:2.63,window:2.46,foldgate:4.88,toggle:3.93,board:4.67,fan:4.33,prop:2.45,slide:2.54,hinge:2.53,screenRoll:4.98,piano:2.27,flag:11.6,curtain:3.85}
const surfaces={stone:.67,floor:.61,step:.76,wood:.49,grass:.76,metal:.34,rim:.38,glass:.39,table:.24,rail:.43,asphalt:.75,plastic:.35}
const zero=vec(0,0,0)
function soundOf(a){
 const s=a?.record;if(!s)return 'stone'
 if(s.sport)return s.sport
 if(/凳|椅/.test(s.label))return 'chair'
 if(/课本|诗|书|枕头|袋|昆虫|纸|记》|童话/.test(s.label))return 'paper'
 if(/烧杯|量筒|玻璃|茶杯|镜|苹果/.test(s.label))return 'glass'
 if(/壶|听诊|钢|汤匙/.test(s.label))return 'metal'
 if(/笔|板|槌|擦/.test(s.label))return 'wood'
 return 'plastic'
}
function resizeGate(a){
 const c=a.shapes[0]
 const half=(a.record.span*a.value+.231)*.5
 c.setHalfExtents({x:half,y:.178,z:.74})
 c.setTranslationWrtParent({x:half,y:0,z:.74})
}
function shape(kind,size,q){
 const [x,y,z]=size
 if(kind==='b')return R.ColliderDesc.cuboid(x*.5,y*.5,z*.5)
 if(kind==='c'){q.multiply(XUP);return R.ColliderDesc.cylinder(y*.5,x)}
 if(kind==='s')return R.ColliderDesc.ball(x)
 if(kind==='m')return R.ColliderDesc.trimesh(Float32Array.from(x),Uint32Array.from(y))
 throw Error('碰撞形状 '+kind)
}
export const initSolver=()=>R.init()
export function physics(data,metadata,scene,camera,style,audio,notify,hz=90){
 const world=new R.World({x:0,y:0,z:-9.81}), step=1/hz
 const events=new R.EventQueue(true),tags=new Map()
 world.timestep=step;world.maxCcdSubsteps=4;world.numSolverIterations=6
 const {actors,links,roomOf}=data, counts=new Int16Array(actors.length)
 const props=[],controls=new Set(),fans=[],balls=[],ids=new Map(actors.map(a=>[a.record.id,a]))
 for(const h of metadata.shapes)if(h[1]>=0)counts[h[1]]++
 for(const a of actors){
  const r=a.record
  if(r.kind==='fan')fans.push(a)
  if(!counts[a.i])continue
  const dynamic=r.kind==='prop',g=a.group
  let bd
  if(dynamic){
   bd=R.RigidBodyDesc.dynamic().setCcdEnabled(true).setLinearDamping(.12).setAngularDamping(.30).setSoftCcdPrediction(.10)
   a.lastHit=-1;a.prevSpeed=0;a.sync=true
   props.push(a)
   if(r.sport)balls.push(a)
  }else bd=R.RigidBodyDesc.kinematicPositionBased()
  a.body=world.createRigidBody(bd.setTranslation(g.position.x,g.position.y,g.position.z).setRotation(g.quaternion))
  if(dynamic)setupSportBody(a.body,r)
 }
 for(const [kind,idx,pos,rot,size,srf,zone] of metadata.shapes){
  const a=idx<0?null:actors[idx],r=a?.record
  const p=V(pos),q=Q(rot)
  let cd
  if(r?.kind==='foldgate'){
   p.x=(r.span*r.value+.231)*.5
   cd=R.ColliderDesc.cuboid(p.x,.178,.74)
  }else cd=shape(kind,size,q)
  cd.setTranslation(p.x,p.y,p.z).setRotation(q).setFriction(r?.friction??surfaces[srf]??.57).setRestitution(r?.restitution??0)
  if(r?.kind==='prop'){
   cd.setMass(r.mass/counts[idx]).setCollisionGroups(DYNAMIC).setActiveEvents(R.ActiveEvents.COLLISION_EVENTS)
  }else cd.setCollisionGroups(STATIC).setRestitutionCombineRule(R.CoefficientCombineRule.Max)
  const c=world.createCollider(cd,a?.body??undefined)
  setupSportCollider(c,r,srf)
  if(a)a.shapes.push(c)
  const tag={idx,srf,zone}
  if(idx<0&&kind==='b'&&zone?.startsWith('room_')&&
    ((size[0]===.296&&size[1]===.279)||(size[0]===.287&&size[1]===.27)||(size[0]===.29&&size[1]===.274))&&size[2]>.26&&size[2]<.44){
   tag.seat={p:vec(p.x,p.y,p.z+size[2]*.5),record:{kind:'seat',label:'课凳',id:zone+'_seat_'+tags.size}}
  }
  tags.set(c.handle,tag)
 }
 const player=world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setTranslation(.11,-7.27,.859))
 const avatar=world.createCollider(R.ColliderDesc.capsule(HALF-RAD,RAD).setRotation(XUP).setFriction(.68).setCollisionGroups(PLAY),player)
 const ctrl=world.createCharacterController(OFFSET)
 ctrl.setUp(UP);ctrl.setSlideEnabled(true);ctrl.enableAutostep(.21,.08,false);ctrl.enableSnapToGround(.22)
 ctrl.setApplyImpulsesToDynamicBodies(true);ctrl.setCharacterMass(47)
 ctrl.setMaxSlopeClimbAngle(.78);ctrl.setMinSlopeSlideAngle(.88)
 const draught=aerodynamicLoads(metadata.shapes,actors)
 const game=createPlay({THREE:T,world,actors,metadata,audio,notify})
 const velocity=vec(),foot=vec(),toward=vec(),wish=vec(),look=vec(0,1,0),side=vec(),p0=vec(),p1=vec(),p2=vec(),q1=new T.Quaternion()
 const eye=camera.position,pickRay=new T.Raycaster(),dummy=new T.Vector2()
 let active=null,grip=null,gripYaw=0,gripTilt=0,gripDist=.86,grounded=true,half=HALF,eyeHeight=EYE,vz=0,jumpBuffer=0,dtSum=0,clock=0,lastGrounded=0,ground='stone'
 let free=false,assist=true,spawnId='gate',bobbing=0,zoom=1,recentImpact=false
 let seated=null
 const normalVelocity=vec()
 function roomLights(){
  style.u.lodge.value=links.get('lodge')?.[0]?.on===false?0:1
  for(const [key,group] of links)if(key.endsWith('_light')){
   const room=+key.split('_')[0],slot=(room>200?13:0)+room%100-1
   if(slot>=0&&slot<26)style.u.lamps.value[slot]=group[0].on?1:0
  }
 }
 function syncLight(a,on){
  const r=a.record
  for(const part of (links.get(r.link)??[a]))if(part.record.kind==='toggle')part.on=on
  roomLights()
 }
 function setLights(id,on){
  const key=id==='lodge'?'lodge':id+'_light'
  for(const [k,group] of links)if(k===key||id==='all'&&(k.endsWith('_light')||k==='lodge')){
    for(const a of group)if(a.record.kind==='toggle')a.on=on
  }
  roomLights()
  audio.effect('switch')
 }
 function floorAt(x,y,z){
  const p={x,y,z:z+.211}
  const hit=world.castRayAndGetNormal(new R.Ray(p,DOWN),.93,true,undefined,undefined,avatar,undefined,c=>c.parent()?.isDynamic()!==true)
  if(!hit||hit.normal.z<.57)return z
  return p.z-hit.timeOfImpact
 }
 function warp(v){
  if(seated)stand()
  if(grip)release()
  if(free)setFree(false,true)
  const anchor=typeof v==='string'?metadata.anchors.find(k=>k.id===v):v
  if(!anchor)return false
  if(!metadata.anchors.find(k=>k.id===anchor.id))metadata.anchors.push(anchor)
  spawnId=anchor.id;half=anchor.crouch?SHORT:HALF;eyeHeight=EYE;avatar.setHalfHeight(half-RAD)
  const [x,y,z]=anchor.p
  const f=floorAt(x,y,z-EYE)
  const p=vec(x,y,f+half+OFFSET)
  player.setTranslation(p,true);player.setNextKinematicTranslation(p)
  foot.set(x,y,f);eyeHeight=f+(half===HALF?EYE:.982);eye.set(x,y,eyeHeight)
  camera.lookAt(V(anchor.look));camera.updateMatrixWorld(true);camera.getWorldDirection(look)
  vz=dtSum=jumpBuffer=0;grounded=true;velocity.set(0,0,0);lastGrounded=clock;ground='stone'
  focus(null);style.resetShadows();return true
 }
 function setFree(enabled,ignore=false){
  if(seated)stand()
  if(enabled===free)return
  free=enabled;velocity.set(0,0,0);vz=0
  if(grip)release()
  if(free){avatar.setCollisionGroups(0);return}
  avatar.setCollisionGroups(PLAY)
  if(ignore)return
  const down=world.castRayAndGetNormal(new R.Ray(eye,DOWN),104,false,undefined,undefined,avatar)
  if(down&&down.normal.z>.7&&Math.abs(eye.x)<46.56&&eye.x<37.56&&eye.y> -11&&eye.y<66.2){
   const z=eye.z-down.timeOfImpact
   const p=vec(eye.x,eye.y,z+HALF+OFFSET)
   if(!world.intersectionWithShape(p,XUP,new R.Capsule(HALF-RAD,RAD),undefined,undefined,avatar)){
    player.setTranslation(p,true);player.setNextKinematicTranslation(p);eye.z=z+EYE;foot.set(p.x,p.y,z)
    half=HALF;avatar.setHalfHeight(HALF-RAD);eyeHeight=eye.z;return
   }
  }
  warp(spawnId)
 }
 function focus(hit){
  if(active&&hit?.a!==active.a)active.a.focus=0
  active=hit
  if(active)active.a.focus=1.
  return active
 }
 function pick(ndc=dummy){
  if(free||grip)return focus(null)
  camera.updateMatrixWorld();pickRay.setFromCamera(ndc,camera);pickRay.near=.01;pickRay.far=12
  const d=pickRay.ray.direction
  const mask=world.castRay(new R.Ray(eye,d),11.7,true,undefined,undefined,avatar)
  const blocker=mask?tags.get(mask.collider.handle):null
  const visible=mask?mask.timeOfImpact:20
  let best=null
  for(const a of actors){
   const r=a.record
   if(r.kind==='net'||a.group.visible===false)continue
   const limit=LIMIT[r.role]??LIMIT[r.kind]??2.65
   for(const m of a.group.children){
    if(!m.visible||!m.isMesh||m.userData?.drawn)continue
    const sphere=m.geometry.boundingSphere
    if(sphere){
     p0.copy(sphere.center).applyMatrix4(m.matrixWorld)
     const bound=sphere.radius*Math.max(a.group.scale.x,a.group.scale.y,a.group.scale.z)
     if(p0.distanceToSquared(eye)>(limit+bound)**2)continue
     if(pickRay.ray.distanceSqToPoint(p0)>bound*bound+.0001)continue
    }
    const h=pickRay.intersectObject(m,false)[0]
    if(!h||h.distance>limit||h.distance>(best?.distance??1e3)+.003)continue
    if(blocker?.idx!==a.i && h.distance>visible+(r.kind==='prop'?.18:.11))continue
    const local=a.group.worldToLocal(h.point.clone())
    best={a,distance:h.distance,point:h.point,local,hit:h}
   }
  }
  // A thin window handle or a narrow chalk eraser is easier to select by its collider.
  if(!best&&blocker&&blocker.idx>=0){
   const a=actors[blocker.idx],r=a.record
   if(!['net','flag'].includes(r.kind)&&visible<(LIMIT[r.role]??LIMIT[r.kind]??2.58)){
    const p=eye.clone().addScaledVector(d,visible)
    best={a,distance:visible,point:p,local:a.group.worldToLocal(p.clone())}
   }
  }
  if(!best&&blocker?.seat&&!seated&&visible<2.15){
   best={a:blocker.seat,distance:visible,point:eye.clone().addScaledVector(d,visible),local:vec()}
  }
  if(!best){
   const near=ids.get('flag')
   if(near&&Math.hypot(eye.x+.17,eye.y-46.146)<4.72){
    p0.set(-.17,46.146,eye.z)
    const dz=d.z
    if(Math.abs(dz)<.96){
     const t=((p0.x-eye.x)*d.x+(p0.y-eye.y)*d.y)/(d.x*d.x+d.y*d.y)
     if(t>0&&p1.copy(eye).addScaledVector(d,t).setZ(eye.z).distanceTo(p0)<.238)best={a:near,distance:t,point:p0.clone(),local:vec()}
    }
   }
  }
  return focus(best)
 }
 function focusDepth(){
  camera.getWorldDirection(look)
  const hit=world.castRay(new R.Ray(eye,look),140,true,undefined,undefined,avatar)
  return hit?hit.timeOfImpact:100
 }
 function sit(a){
  if(free||grip||seated||!a?.p||!grounded)return false
  const c=a.p.clone(),room=roomOf(eye),back=vec(Math.sin(room?.rz||0),-Math.cos(room?.rz||0),0)
  const capsule=new R.Capsule(.318,.149)
  let found=false
  // A tucked stool sits partly below the desk. Shift the seated centre
  // towards its free edge without moving beyond the actual seat board.
  for(const offset of [0,.056,.085,.112]){
   c.copy(a.p).addScaledVector(back,offset);c.z+=.483
   if(!world.intersectionWithShape(c,XUP,capsule,undefined,undefined,avatar)){found=true;break}
  }
  if(!found){
   notify('凳子上方空间不够，换个座位试试');return false
  }
  seated={a,origin:vec().copy(player.translation()),height:half}
  avatar.setHalfHeight(.318);avatar.setRadius(.149)
  player.setTranslation(c,true);player.setNextKinematicTranslation(c);velocity.set(0,0,0)
  foot.copy(c);foot.z=a.p.z;eyeHeight=a.p.z+.747;eye.copy(foot);eye.z=eyeHeight
  jumpBuffer=vz=0;audio.effect('slide',.33);focus(null)
  return true
 }
 function stand(){
  if(!seated)return
  const {origin,height}=seated
  avatar.setHalfHeight(height-RAD);avatar.setRadius(RAD)
  player.setTranslation(origin,true);player.setNextKinematicTranslation(origin)
  foot.copy(origin);foot.z-=height+OFFSET
  eyeHeight=foot.z+(height===HALF?EYE:.982);eye.copy(foot);eye.z=eyeHeight
  lastGrounded=clock;seated=null
 }
 function move(a,k){
  a.start=a.value;a.target=k;a.elapsed=0;a.moving=true;a.reverse=false;controls.add(a)
  a.duration=a.record.duration??({screenRoll:1.19,curtain:1.24,flag:4.1,slide:.52,hinge:.59}[a.record.kind]??.5)
 }
 function switchObject(a){
  if(!a)return
  const r=a.record
  switch(r.kind){
   case 'prop':return grab(a)
   case 'fan':
    a.on=!a.on;audio.effect('switch');break
   case 'toggle':
    syncLight(a,!a.on);audio.effect('switch')
    if(a.on&&r.link)for(const p of links.get(r.link)??[])if(p.record.kind==='screenRoll')move(p,0)
    break
   case 'screenRoll':
    move(a,a.target>.5?0:1)
    if(a.target===0&&r.link){const p=links.get(r.link)?.find(b=>b.record.kind==='toggle');if(p)syncLight(p,true)}
    audio.effect('slide');break
   case 'foldgate':
    move(a,a.target>.5?r.minimum:1);audio.effect('gate');break
   case 'curtain':
    for(const p of links.get(r.link)??[a])move(p,p.target>.5?0:1)
    audio.effect('slide');break
   case 'hinge':case 'slide':case 'flag':
    move(a,a.target>.5?0:1);audio.effect(r.kind==='hinge'?'hinge':'slide');break
  }
  style.resetShadows()
 }
 function grab(a){
  if(grip||a.record.kind!=='prop'||free)return
  grip=a;focus(null);gripYaw=gripTilt=0
  a.grabRotation=a.group.quaternion.clone();a.grabTime=clock
  const z=a.record.sport
  gripDist=z==='pingpong'?.66:z?.845:clamp(.705+.16*Math.sqrt(a.record.mass),.7,1.095)
  if(a.record.vessel)gripDist=clamp(a.group.position.distanceTo(eye)-.046,.38,1.16)
  const b=a.body
  for(const c of a.shapes)c.setCollisionGroups(HELD)
  b.setGravityScale(0,true);b.setLinvel(zero,true);b.setAngvel(zero,true)
  audio.effect('pickup')
 }
 function release(doThrow=false,power=.51,kick=false,dir=look){
  if(!grip)return
  const a=grip;grip=null
  const b=a.body,r=a.record
  for(const c of a.shapes)c.setCollisionGroups(DYNAMIC)
  b.setGravityScale(1,true)
  if(doThrow){
   const shot=(kick?game.kick:game.launch)(a.i,eye,dir,power,assist)
   const v=shot?.velocity??dir.clone().multiplyScalar((2.33+7.9*power)/Math.pow(1.+r.mass+(a.wetMass||0),.32))
   const w=shot?.spin??vec(1.+power*2.3,-.522,1.11)
   b.setLinvel(v,true);b.setAngvel(w,true);audio.effect(kick?'kick':'throw',.45+power*.78)
  }else{
   b.setLinvel(velocity.clone().multiplyScalar(.56),true);b.setAngvel(zero,true)
  }
  a.sync=true;style.resetShadows()
 }
 function nearbyBall(){
  let closest,score=1e4
  for(const a of balls){
   const p=a.group.position,pp=vec().subVectors(p,eye)
   const table=a.record.sport==='pingpong'
   const l=Math.hypot(pp.x,pp.y),dot=(pp.x*look.x+pp.y*look.y)/Math.max(.001,l)
   if(l>(table?2.7:1.92)||Math.abs(pp.z)>(table?1.8:1.86)||dot<-.05&&l>.46)continue
   const cost=l-.39*dot
   if(cost<score){score=cost;closest=a}
  }
  return closest
 }
 function shoot(power,kick=false){
  if(grip){release(true,power,kick);return true}
  const a=nearbyBall()
  if(!a)return false
  const shot=game.kick(a.i,eye,look,power,assist)
  if(!shot)return false
  a.body.setLinvel(shot.velocity,true);a.body.setAngvel(shot.spin,true);audio.effect(a.record.sport==='pingpong'?'throw':'kick',.42+power)
  return true
 }
 function follow(h){
  if(!grip)return
  const a=grip,b=a.body,p=b.translation()
  side.copy(look).cross(UP).normalize()
  const sport=a.record.sport,weight=a.record.mass+(a.wetMass||0)
  p0.copy(eye).addScaledVector(look,gripDist).addScaledVector(side,sport?.127:a.record.vessel?.012:.032)
  p0.z-=(sport==='pingpong'?.117:sport?.21:a.record.vessel?.048:.145)*Math.max(.22,1-Math.abs(look.z))
  const reach=p1.subVectors(p0,eye),length=reach.length();reach.normalize()
  const hit=world.castRay(new R.Ray(eye,reach),length+.09,true,undefined,undefined,avatar,b)
  if(hit&&hit.timeOfImpact<length+.043){
   p0.copy(eye).addScaledVector(reach,Math.max(.24,hit.timeOfImpact-(a.record.radius??(a.record.vessel?.062:.126))-.025))
  }
  const delta=p1.subVectors(p0,p)
  if(delta.lengthSq()>9&&clock-a.grabTime>.6){release();notify('物体被挡住，已松手');return}
  const drive=clamp((a.record.vessel?16:24)/Math.sqrt(1+weight*.36),12,30)
  const factor=clamp((clock-a.grabTime)*12,.12,1.)
  delta.multiplyScalar(drive*factor).clampLength(0,a.record.vessel?2.7:7.63)
  if(a.record.vessel){
   p2.copy(b.linvel())
   const change=delta.sub(p2).multiplyScalar(1.-Math.exp(-h*28)).clampLength(0,h*8.7)
   p2.add(change)
  }else p2.copy(b.linvel()).lerp(delta,1.-Math.exp(-h*53))
  b.setLinvel(p2,true)
  q1.setFromAxisAngle(UP,gripYaw).multiply(a.grabRotation)
  if(gripTilt)q1.premultiply(new T.Quaternion().setFromAxisAngle(side,-gripTilt))
  const now=b.rotation()
  const inv=new T.Quaternion(-now.x,-now.y,-now.z,now.w);q1.multiply(inv)
  p1.set(q1.x,q1.y,q1.z).multiplyScalar(Math.sign(q1.w)*28).clampLength(0,6.4)
  b.setAngvel(p1,true)
 }
 function advanceControls(h){
  for(const a of controls){
   const r=a.record,g=a.group
   const prev=a.value
   a.elapsed+=h
   const t=Math.min(a.elapsed/a.duration,1)
   setPose(a,a.start+(a.target-a.start)*ease(t))
   if(a.body){
    let blocked=false
    for(const c of a.shapes){
     if(r.kind==='foldgate'){
      if(a.value>prev&&Math.abs(foot.y)<RAD+.191&&foot.x<r.p[0]+r.span*a.value+.23+RAD&&foot.x>r.p[0]-.22&&!free)blocked=true
      continue
     }
     if(free||a.group.position.distanceToSquared(foot)>19)continue
     const cp=vec().copy(c.translationWrtParent()).applyQuaternion(g.quaternion).add(g.position)
     const cq=g.quaternion.clone().multiply(c.rotationWrtParent())
     const contact=avatar.contactShape(c.shape,cp,cq,0.)
     if(contact&&contact.distance<-.002){blocked=true;break}
    }
    if(blocked){
     setPose(a,prev);a.target=prev;a.moving=false;controls.delete(a)
     notify('门窗被身体挡住了，退后一步再试')
     continue
    }
    if(r.kind==='foldgate')resizeGate(a)
    a.body.setNextKinematicTranslation(g.position);a.body.setNextKinematicRotation(g.quaternion)
   }
   if(t>=1){
    controls.delete(a);a.moving=false
    if(r.kind==='hinge'||r.kind==='foldgate')audio.effect('latch',.7)
    style.resetShadows()
   }
  }
 }
 function locomotion(h,input){
  if(seated){
   if(Math.abs(input.forward||0)+Math.abs(input.strafe||0)>.1||jumpBuffer>0){jumpBuffer=0;stand()}
   else return
  }
  const speed=input.run?4.72:input.crouch?1.28:2.36
  const fwd=toward.copy(look);if(!free)fwd.z=0;fwd.normalize()
  side.copy(fwd).cross(UP).normalize()
  wish.copy(fwd).multiplyScalar(input.forward||0).addScaledVector(side,input.strafe||0)
  if(free)wish.z+=(input.up||0)
  wish.clampLength(0,1).multiplyScalar(free?speed*2.92:speed)
  velocity.lerp(wish,1.-Math.exp(-h*(free?9:grounded?17:4.3)))
  if(velocity.lengthSq()<.00005)velocity.set(0,0,0)
  if(free){
   eye.addScaledVector(velocity,h);eye.x=clamp(eye.x,-127,115);eye.y=clamp(eye.y,-96,154);eye.z=clamp(eye.z,.11,117)
   return
  }
  const pp=p0.copy(player.translation())
  if((input.crouch&&half===HALF)||(!input.crouch&&half===SHORT)){
   const next=input.crouch?SHORT:HALF
   p1.copy(pp);p1.z+=next-half
   if(next<half||!world.intersectionWithShape(p1,XUP,new R.Capsule(next-RAD,RAD),undefined,undefined,avatar)){
    pp.copy(p1);half=next;avatar.setHalfHeight(next-RAD);player.setTranslation(pp,true)
   }
  }
  if(jumpBuffer>0&&clock-lastGrounded<.116&&half===HALF){
   jumpBuffer=0;vz=3.84;lastGrounded=-1;grounded=false;audio.effect('jump')
  }
  jumpBuffer-=h
  if(grounded&&vz<=0)vz=-.916
  else vz=Math.max(-28,vz-9.81*h)
  const dy=p1.copy(velocity).multiplyScalar(h);dy.z=vz*h
  ctrl.computeColliderMovement(avatar,dy,undefined,PLAY)
  const moved=ctrl.computedMovement()
  const isDown=ctrl.computedGrounded()
  if(isDown){
   if(!grounded&&vz< -2.13)audio.effect('land',clamp(Math.abs(vz)/4,.38,1.4))
   lastGrounded=clock;if(vz<0)vz=0
  }else if(vz>0&&moved.z<dy.z-.0006)vz=0.
  grounded=isDown
  const next=p2.copy(pp).add(moved)
  player.setNextKinematicTranslation(next)
  foot.copy(next);foot.z-=half+OFFSET
  if(vz< -8&&foot.z< -1.2){warp(spawnId);return}
  const targetEye=foot.z+(half===HALF?EYE:.982)
  const blend=grounded?18:28
  eyeHeight=smooth(eyeHeight,targetEye,blend*h)
  if(Math.abs(eyeHeight-targetEye)>.51)eyeHeight=targetEye
  const stride=grounded?Math.min(6,Math.hypot(moved.x,moved.y)/h):0
  bobbing+=h*stride*3.83
  const bob=Math.sin(bobbing*2)*Math.min(.022,stride*.005)
  eye.set(foot.x,foot.y,eyeHeight+bob)
  if(eye.y< -14.92||eye.x< -65||eye.x>54||eye.y>73){warp(spawnId);notify('已回到最近的漫游起点')}
 }
 function collisions(){
  events.drainCollisionEvents((h1,h2,started)=>{
   if(!started||clock<.17)return
   const t=tags.get(h1),r=tags.get(h2)
   const a=actors[t?.idx],b=actors[r?.idx]
   const hit=a?.record.kind==='prop'?a:b?.record.kind==='prop'?b:null
   if(!hit||hit===grip||clock-hit.lastHit<.055||hit.prevSpeed<.39)return
   const p=hit.group.position,dist=eye.distanceTo(p)
   if(dist>35)return
   const pan=clamp(((p.x-eye.x)*look.y-(p.y-eye.y)*look.x)/Math.max(.4,dist),-1,1)
   audio.impact(soundOf(hit),hit.prevSpeed/(1.+.091*dist),pan)
   hit.lastHit=clock;recentImpact=true
  })
 }
 function stepWorld(h,input,hi){
  world.timestep=h;clock+=h
  locomotion(h,input);advanceControls(h);follow(h)
  for(const a of props)if(!a.body.isSleeping()){
   const v=a.body.linvel();a.prevSpeed=Math.hypot(v.x,v.y,v.z);a.sync=true
  }
  draught.push(h,hi)
  world.step(events);game.step(h,hi);collisions()
 }
 function tick(dt,input){
  dtSum+=Math.min(dt,.128)
  camera.getWorldDirection(look)
  while(dtSum>=step){
   const hi=grip?.i??-1
   for(const h of game.substeps(step,hi))stepWorld(h,input,hi)
   world.timestep=step;dtSum-=step
  }
  let moving=controls.size>0
  for(const a of props){
   if(!a.sync)continue
   const g=a.group
   g.position.copy(a.body.translation());g.quaternion.copy(a.body.rotation())
   if(a.record.sport)g.position.z=game.displayZ(a.i,g.position)
   if(g.position.z< -3||Math.abs(g.position.x)>71||Math.abs(g.position.y)>85){restore(a);continue}
   a.sync=!a.body.isSleeping()
   if(a.sync&&g.position.distanceToSquared(eye)<180&&a.prevSpeed>.02)moving=true
  }
  let fan=0
  for(const a of fans){
   a.speed=smooth(a.speed||0,a.on?a.record.speed:0,dt*(a.on?.96:.54))
   if(a.speed<.008)continue
   a.angle=(a.angle+a.speed*dt)%(Math.PI*2)
   a.group.quaternion.copy(a.q).multiply(a.extra.setFromAxisAngle(UP,a.angle))
   const dist=a.p.distanceToSquared(eye);if(dist<39)fan=Math.max(fan,a.speed*.116*(1-dist/40))
  }
  if(recentImpact){recentImpact=false;moving=true}
  const room=roomOf(eye)
  ground=room?['music','reading','media'].includes(room.kind)?'wood':'floor':
   foot.y<0?'asphalt':foot.y>54?'floor':foot.x< -5&&foot.y>1&&foot.y<34?'grass':
   foot.x>6&&foot.y>1&&foot.y<34?'court':'stone'
  const indoor=room?1:eye.y>=47.6&&eye.y<66&&eye.z<7.6&&(Math.abs(eye.x)>12.6||eye.y>55.3)?.67:eye.x>3.86&&eye.x<7.25&&eye.y>.34&&eye.y<4.48?.87:0
  camera.updateMatrixWorld()
  audio.update(dt,{indoor,rain:style.u.rain.value,wind:style.u.wind.value,evening:style.u.evening.value,fan,ground,speed:velocity.length(),walking:!free&&grounded&&velocity.lengthSq()>.15})
  return {moving,room,indoor,clock,ground}
 }
 function restore(a){
  if(a===grip)release()
  a.on=a.record.on!==false;a.angle=0;a.speed=0;a.moving=false;controls.delete(a)
  a.target=a.initial;a.group.position.copy(a.p);a.group.quaternion.copy(a.q);setPose(a,a.initial)
  const b=a.body
  if(!b)return
  if(a.record.kind==='foldgate')resizeGate(a)
  b.setTranslation(a.group.position,true);b.setRotation(a.group.quaternion,true)
  if(b.isDynamic()){b.setLinvel(zero,true);b.setAngvel(zero,true);a.sync=true}
  else{b.setNextKinematicTranslation(a.group.position);b.setNextKinematicRotation(a.group.quaternion)}
 }
 function reset(sportsOnly=false){
  for(const a of (sportsOnly?balls:actors))restore(a)
  game.reset();roomLights()
  if(!sportsOnly)warp(spawnId);world.step(events);style.resetShadows(true)
 }
 function powerSlide(n){gripDist=clamp(gripDist+n,.46,1.68)}
 function turnItem(n){gripYaw+=n}
 function tiltItem(n){if(grip)gripTilt=clamp(gripTilt+n,-Math.PI,Math.PI)}
 function upright(){
  if(!grip)return
  gripTilt=0
  const dir=vec(0,0,1).applyQuaternion(grip.grabRotation)
  grip.grabRotation.premultiply(new T.Quaternion().setFromUnitVectors(dir,UP))
 }
 function jump(){if(!free)jumpBuffer=.17}
 for(let i=0;i<4;i++)world.step()
 roomLights()
 return {draught,tick,warp,reset,grab,release,shoot,nearbyBall,switchObject,setFree,pick,jump,turnItem,tiltItem,upright,powerSlide,restore,ids,world,ctrl,avatar,player,props,balls,game,foot,look,velocity,controls,grounded:()=>grounded,roomLights,setLights,
  sit,stand,focusDepth,get seated(){return seated},get hit(){return active},get free(){return free},get grip(){return grip},get assist(){return assist},set assist(v){assist=v},get spawnId(){return spawnId}}
}
