import * as T from 'three'
import {byId as el,clamp,V} from './library.js'
import {pianoKey,pianoStrike} from './piano.js'
import {panels} from './panels.js'
const TAU=2*Math.PI
const aimed=new T.Vector3()
const tidy=s=>s?.replace(/^(拿起|打开|移动|开关|按动|滑动|点击|拾取|开合|开启)/,'')||'物件'
function hint(h){
 const a=h?.a,r=a?.record
 if(!r)return ''
 if(r.water)return a.openWater?'关水':'开水'
 if(r.kind==='piano')return pianoKey(h.local.x,h.local.y)?.note||'弹奏'
 const open=a.target>.5
 return ({
  prop:'拿起',board:'写字',toggle:a.on?'关闭':'开启',fan:a.on?'关闭':'开启',
  flag:open?'升旗':'降旗',hinge:open?'合上':'打开',slide:open?'合上':'拉开',
  screenRoll:open?'放下':'卷起',curtain:open?'合拢':'拉开',seat:'坐下',foldgate:open?'收起':'展开'
 })[r.kind]||'互动'
}
function arcDraw(scene){
 const g=new T.BufferGeometry(),attr=new T.BufferAttribute(new Float32Array(3*144),3).setUsage(T.DynamicDrawUsage)
 g.setAttribute('position',attr)
 const material=new T.ShaderMaterial({
  vertexShader:`void main(){ vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=clamp(29./max(.3,-p.z),2.6,7.); }`,
  fragmentShader:`void main(){ float r=length(2.*gl_PointCoord-1.);gl_FragColor=vec4(.93,1.,.86,1.-smoothstep(.64,1.,r)); }`,
  depthWrite:false,transparent:true
 })
 const dots=new T.Points(g,material)
 dots.frustumCulled=false;dots.visible=false;dots.renderOrder=15;scene.add(dots)
 return v=>{
  dots.visible=!!v?.points?.length
  if(!dots.visible)return
  const n=Math.min(attr.count,v.points.length)
  for(let j=0;j<n;j++){const p=v.points[j];attr.setXYZ(j,p.x,p.y,p.z)}
  attr.needsUpdate=true;g.setDrawRange(0,n)
 }
}
export function controls(env){
 const {state:s,scene,camera,phys:p,water,climate,slate,audio,actions,notify}=env
 const canvas=el('render'),hud=el('hud'),keys=new Set(),pointer=new Map(),ndc=new T.Vector2()
 const arc=arcDraw(scene),stick=el('stick'),nub=stick.firstElementChild,dir=new T.Vector2()
 let ui,yaw=0,pitch=0,charge=0,charging=false,holdC=false,lastPick=-1,aux=false,auxTime=0,stickId=null,guideTimer,zoom=0,align=null
 let lastHit=null,viewDirty=true,now=0,runTouch=false,altAction='',panTime=0
 function fromCamera(){
  camera.getWorldDirection(aimed)
  yaw=Math.atan2(aimed.x,aimed.y);pitch=Math.asin(clamp(aimed.z,-1,1));viewDirty=true
 }
 function orient(){
  pitch=clamp(pitch,-1.547,1.547);yaw%=TAU
  const c=Math.cos(pitch)
  aimed.set(Math.sin(yaw)*c,Math.cos(yaw)*c,Math.sin(pitch)).add(camera.position)
  camera.lookAt(aimed);camera.updateMatrixWorld(true);viewDirty=false
 }
 function rotate(x,y,locked=false,mouse=false){
  align=null
  const factor=2*Math.tan(camera.fov*Math.PI/360)/innerHeight*s.sensitivity*(locked?1:1.16)
  yaw+=(locked||mouse?1:-1)*x*factor
  pitch+=(locked?-1:1)*factor*y
  viewDirty=true;panTime=now
 }
 function setCrouch(v){holdC=v;el('kneel').textContent=p.free?'降':holdC?'起':'蹲';el('kneel').classList.toggle('selected',v)}
 function warp(v){
  stop()
  el('message').hidden=true
  if(s.started&&v.id!=='gate')el('guide').classList.add('quiet')
  p.warp(v)
  el('flight').classList.toggle('selected',p.free)
  setCrouch(!!v.crouch)
  fromCamera();orient()
  actions.lens(v.fov||66)
  lastPick=-1;s.changed=true
  if(['piano','fountain','lab','wash'].includes(v.id))actions.lens(v.id==='fountain'?44:v.id==='piano'?41:48)
  if(v.id==='chalk')actions.lens(74)
 }
 function lock(){
  if(document.pointerLockElement)return document.exitPointerLock()
  try{canvas.requestPointerLock?.()?.catch(()=>notify('拖动画面即可转头'))}catch{notify('拖动画面即可转头')}
 }
 function clean(v=hud.hidden){
  hud.hidden=!v;el('restoreHud').hidden=v
  if(!v){ui.close();ui.route(-1);s.taking&&ui.setPhoto(false)}
 }
 function stop(){
  keys.clear();pointer.clear();stickId=align=null;runTouch=aux=false;dir.set(0,0);nub.style.transform=''
  charging=false;arc(null);el('gauge').hidden=true
 }
 function disengage(){
  if(document.pointerLockElement)document.exitPointerLock()
  stop()
 }
 function reset(){
  water.reset();p.reset();climate.reset();slate.reset();setCrouch(!!env.metadata.anchors.find(a=>a.id===p.spawnId)?.crouch)
  fromCamera();s.changed=true;el('flight').classList.remove('selected');notify('物件和笔迹已复位')
 }
 function flight(){
  p.setFree(!p.free);fromCamera();s.changed=true;setCrouch(false)
  el('flight').classList.toggle('selected',p.free)
  notify(p.free?s.mobile?'飞行中，摇杆前进，跳跃升高':'自由飞行　空格上升，C 下降，V 落地':'已回到地面')
 }
 function speak(value=!audio.enabled,quiet=false){
  if(value)audio.resume()
  audio.setEnabled(value)
  el('soundUse').setAttribute('href',value?'#i-volume':'#i-mute')
  el('soundBtn').setAttribute('aria-pressed',String(value))
  if(!quiet)notify(value?'环境声已开启':'声音已关闭',1300)
 }
 function sit(hit){
  if(!p.sit(hit.a))return
  const room=env.world.roomOf(camera.position)
  if(room){yaw=-room.rz;pitch=-.075;viewDirty=true}
  notify('坐好了。移动或按互动键即可起身。')
 }
 function use(x,y,mode){
  if(viewDirty)orient()
  if(s.taking){if(mode==='point')ui.focus();return}
  if(p.free){notify('飞行中，落地后可互动');return}
  if(p.grip){p.release();lastPick=-1;return}
  const h=mode==='point'?p.pick(ndc.set(2*x/innerWidth-1,1-2*y/innerHeight)):p.pick()
  const a=h?.a,r=a?.record
  if(p.seated&&(!r||r.kind==='seat'||mode!=='point')){p.stand();return}
  if(!r){if(mode!=='point')notify('靠近可互动的物件，把准星对准它',1500);return}
  lastPick=-1
  if(r.kind==='piano'){
   if(!audio.enabled)speak(true,true)
   const note=pianoStrike(h.local.x,h.local.y,audio.enabled?audio.ctx:null,.74,a.group)
   if(note)notify(note.note+'　'+Math.round(note.frequency)+' Hz',680)
   return
  }
  if(r.kind==='seat')return sit(h)
  if(r.water)return water.toggle(a)
  if(r.kind==='board'){disengage();slate.show(a);return}
  p.switchObject(a)
  if(r.kind==='prop'&&a.record.vessel)p.powerSlide(-.24)
  if(r.id==='ball01'&&p.assist&&physNear(17.65,11.49,.18)){
   const d=aimed.set(18,5.575,3.068).sub(camera.position).normalize()
   align={yaw:Math.atan2(d.x,d.y),pitch:Math.asin(d.z),elapsed:0}
  }
 }
 const physNear=(x,y,r)=>Math.hypot(camera.position.x-x,camera.position.y-y)<r
 function startCharge(){
  if(p.free||s.taking||charging)return
  if(!(p.grip||p.nearbyBall())){notify('拿起物件，或靠近球再蓄力');return}
  charging=true;charge=.025;el('gauge').hidden=false
 }
 function endCharge(){
  if(!charging)return
  p.shoot(charge,!p.grip);charging=false;arc(null);el('gauge').hidden=true;lastPick=-1
 }
 function spin(){
  const r=p.hit?.a?.record
  if(r?.water&&r.kind==='hinge')p.switchObject(p.hit.a)
 }
 function key(e){
  if(e.metaKey||e.ctrlKey||e.altKey)return
  const k=e.code
  if(!s.started){if(k==='Enter'&&!e.repeat&&e.target.tagName!=='A')el('enter').click();return}
  if(slate.active){if(k==='Escape')slate.hide();return}
  if(e.target?.type==='range'&&k.startsWith('Arrow'))return
  if(['Space','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyF','KeyQ'].includes(k))e.preventDefault()
  if(e.repeat)return
  if(k==='Escape'){
   if(ui.active)ui.close()
   else if(s.taking)ui.setPhoto(false)
   else if(hud.hidden)clean(true)
   else if(ui.tour>=0)ui.route(-1)
   else if(p.grip)p.release()
   else if(p.seated)p.stand()
   return
  }
  const d={KeyM:'places',KeyB:'weather',KeyH:'options',KeyP:'camera',KeyT:'flow'}[k]
  if(d){clean(true);ui.toggle(d);return}
  if(k==='KeyJ'){clean();return}
  if(k==='KeyN'){speak();return}
  if(k==='Enter'&&s.taking){e.preventDefault();actions.capture(ui.locate());return}
  if(k==='Enter'&&ui.tour>=0){e.preventDefault();ui.route(ui.tour+1);return}
  if(ui.active&&['KeyW','KeyA','KeyS','KeyD','KeyL','KeyV','KeyE','KeyF','KeyC','Space'].includes(k))ui.close()
  keys.add(k)
  switch(k){
   case 'KeyE':use();break
   case 'KeyF':startCharge();break
   case 'KeyC':if(!p.free)setCrouch(!holdC);break
   case 'KeyV':flight();break
   case 'KeyZ':p.upright();break
   case 'KeyL':lock();break
   case 'KeyR':if(!p.grip)spin();break
   case 'Space':if(!p.free){setCrouch(false);p.jump()}break
  }
 }
 const gap=()=>{
  const [a,b]=pointer.values()
  return b?Math.hypot(b.x-a.x,b.y-a.y):0
 }
 function down(e){
  if(!s.started||slate.active)return
  if(e.pointerType==='touch'&&!s.mobile){s.mobile=true;document.body.classList.add('mobile')}
  if(ui.active){ui.close();if(!s.taking)return}
  if(document.pointerLockElement){if(e.button===0)use();else if(e.button===2)startCharge();return}
  if(e.button===2){startCharge();return}
  const b={x:e.clientX,y:e.clientY,drag:0}
  pointer.set(e.pointerId,b);canvas.setPointerCapture(e.pointerId)
  if(pointer.size>1){for(const p of pointer.values())p.drag=40;zoom=gap()}
 }
 function move(e){
  if(document.pointerLockElement||!pointer.has(e.pointerId))return
  const b=pointer.get(e.pointerId),x=e.clientX-b.x,y=e.clientY-b.y
  b.x=e.clientX;b.y=e.clientY;b.drag+=Math.hypot(x,y)
  if(pointer.size>1){
   const current=gap()
   if(zoom>4&&current>4)actions.lens(camera.fov*zoom/current)
   zoom=current
  }else if(b.drag>3)rotate(x,y,false,e.pointerType==="mouse")
 }
 function up(e){
  if(e.button===2){endCharge();return}
  const b=pointer.get(e.pointerId);pointer.delete(e.pointerId)
  if(b&&b.drag<(e.pointerType==='touch'?10:5)&&e.type==='pointerup')use(e.clientX,e.clientY,'point')
 }
 function joy(e){
  if(e.type==='pointerdown'){
   if(stickId!==null)return
   stickId=e.pointerId;stick.setPointerCapture(stickId)
  }
  if(e.pointerId!==stickId)return
  const b=stick.getBoundingClientRect()
  dir.set((e.clientX-b.left)/b.width-.5,(e.clientY-b.top)/b.height-.5)
  runTouch=dir.length()>.58
  dir.multiplyScalar(2.5).clampLength(0,1)
  if(e.type!=='pointerdown'&&e.type!=='pointermove'){stickId=null;dir.set(0,0);runTouch=false}
  nub.style.transform=`translate(${dir.x*29}px,${dir.y*29}px)`
 }
 function bindHold(button,start,end){
  const elem=el(button)
  elem.addEventListener('pointerdown',e=>{e.preventDefault();elem.setPointerCapture(e.pointerId);start()})
  elem.addEventListener('pointerup',end)
  elem.addEventListener('pointercancel',end)
 }
 function setup(){
  addEventListener('keydown',key)
  addEventListener('keyup',e=>{keys.delete(e.code);if(e.code==='KeyF')endCharge()})
  addEventListener('blur',stop)
  addEventListener('mousemove',e=>{if(document.pointerLockElement===canvas)rotate(e.movementX,e.movementY,true)})
  addEventListener('mouseup',e=>{if(e.button===2)endCharge()})
  addEventListener('hashchange',()=>{if(s.started&&location.hash)ui.go(location.hash.slice(1))})
  canvas.addEventListener('pointerdown',down)
  canvas.addEventListener('pointermove',move)
  canvas.addEventListener('pointerup',up)
  canvas.addEventListener('pointercancel',up)
  canvas.addEventListener('wheel',e=>{
   e.preventDefault();const y=clamp(e.deltaY,-150,150)
   if(p.grip)p.powerSlide(-.00156*y)
   else actions.lens(camera.fov*Math.exp(.00165*y))
  },{passive:false})
  canvas.oncontextmenu=e=>e.preventDefault()
  el('interact').onclick=()=>use()
  bindHold('jump',()=>{setCrouch(false);keys.add('Space');p.jump()},()=>keys.delete('Space'))
  bindHold('kneel',()=>{if(p.free)keys.add('KeyC');else setCrouch(!holdC)},()=>keys.delete('KeyC'))
  bindHold('shoot',startCharge,endCharge)
  bindHold('aux',()=>{
   if(altAction==='spin')spin()
   else if(altAction==='upright'){p.upright();auxTime=0}
   else aux=true
  },()=>{aux=false})
  for(const type of ['pointerdown','pointermove','pointerup','pointercancel'])stick.addEventListener(type,joy)
  el('clean').onclick=()=>clean(false)
  el('restoreHud').onclick=()=>clean(true)
  el('flight').onclick=flight
  el('soundBtn').onclick=()=>speak()
  el('fullscreen').onclick=async()=>{
   try{
    if(document.fullscreenElement)await document.exitFullscreen()
    else if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen()
    else document.documentElement.webkitRequestFullscreen()
   }catch{notify('可用浏览器菜单进入全屏')}
  }
 }
 function guide(){
  el('instructions').innerHTML=`<span><kbd>W A S D</kbd> 行走</span><span>拖动转头</span><span>点击物件或按 <kbd>E</kbd> 互动</span><span><kbd>B</kbd> 天气</span>`
  clearTimeout(guideTimer);guideTimer=setTimeout(()=>el('guide').classList.add('quiet'),12200)
 }
 function prompt(hit){
  const a=hit?.a,r=a?.record,g=p.grip?.record,ball=p.nearbyBall()
  const cursor=el('mark'),context=el('context'),details=el('readout')
  const action=g?'放下':p.seated?'起身':hint(hit)
  hud.classList.toggle('handling',!!(g||r?.water||p.seated||r?.kind==='piano'||r?.kind==='board'))
  let label='',extra='',text=''
  if(g){
   label=tidy(g.label)
   extra=s.mobile?'':g.vessel?'Q 倾倒　Z 扶正　E 放下':(g.sport?'长按 F 蓄力　':'R 旋转　长按 F 抛出　')+'E 放下'
  }else if(r){
   label=r.kind==='flag'?'旗杆':tidy(r.label)
   extra=(s.mobile?'':'E　')+action+(!s.mobile&&r.water&&r.kind==='hinge'?'　R 转动':'')
  }else if(p.seated){label='已就座';extra=s.mobile?'移动起身':'移动或按 E 起身'}
  else if(ball&&!p.free){label=ball.record.label;extra=s.mobile?'长按击球':'长按 F 蓄力'}
  const tag=label+(extra?'　'+extra:'')
  if(context.dataset.info!==tag){
   context.dataset.info=tag;context.textContent=label
   if(extra){const node=document.createElement('span');node.className='sub';node.textContent=extra;context.append(node)}
  }
  context.hidden=!label||s.taking||hud.hidden||charging
  cursor.classList.toggle('active',!!hit&&!g&&!s.taking)
  if(s.measure){
   const flow=a?.flow||[...water.slots].find(d=>d.tap?.openWater&&d.origin.distanceToSquared(camera.position)<4.2)
   const cup=g?.vessel?p.grip:r?.vessel?a:flow?.cup
   if(cup)text=`杯内 ${Math.round(cup.waterMl||0)} mL　共 ${Math.round(cup.body.mass()*1000)} g`
   else if(flow?.tap)text=`${flow.tap.record.temperature} °C　${flow.tap.openWater?(flow.tap.record.lpm*water.settings.pressure).toFixed(1):0} L/min`
  }
  if(g?.sport||ball){
   const kind=g?.sport||ball?.record.sport
   const score=p.game.score
   text=kind==='basketball'?'篮球  '+score.basketball+' 分':kind==='football'?'足球  '+score.football+' 球':'乒乓球连续  '+score.rally+' 板'
  }
  hud.classList.toggle('playing',!!(g?.sport||ball))
  details.hidden=!text||s.taking
  if(details.textContent!==text)details.textContent=text
  if(!s.mobile)return
  el('interact').textContent=action||'互动'
  el('shoot').hidden=!(g||ball);el('shoot').textContent=g?.sport==='basketball'?'投篮':g&&!g.sport?'抛出':'击球'
  altAction=g?(g.vessel?(auxTime>.16&&!aux?'upright':'tilt'):'turn'):r?.water&&r.kind==='hinge'?'spin':''
  el('aux').hidden=!altAction
  el('aux').textContent=({tilt:'倾倒',upright:'扶正',spin:'转动',turn:'旋转'})[altAction]||''
 }
 const count=(a,b)=>Number(keys.has(a))-Number(keys.has(b))
 function update(dt,t){
  now=t
  const factor=s.sensitivity*dt*camera.fov/66
  const x=count('ArrowRight','ArrowLeft'),y=count('ArrowUp','ArrowDown')
  if(x||y){align=null;yaw+=factor*1.67*x;pitch+=factor*1.32*y;viewDirty=true}
  if(align){
   align.elapsed+=dt
   const f=1-Math.exp(-9*dt),u=align.yaw-yaw
   yaw+=Math.atan2(Math.sin(u),Math.cos(u))*f;pitch+=(align.pitch-pitch)*f;viewDirty=true
   if(align.elapsed>.78||!p.grip)align=null
  }
  if(viewDirty)orient()
  if(p.grip){
   if(keys.has('KeyR')||(aux&&!p.grip.record.vessel))p.turnItem(dt*2.39)
   if(keys.has('KeyQ')||(aux&&p.grip.record.vessel)){p.tiltItem(dt*1.64);auxTime+=dt}
  }else auxTime=0
  const forward=count('KeyW','KeyS')-dir.y,strafe=count('KeyD','KeyA')+dir.x,vertical=count('Space','KeyC')
  const m=p.tick(dt,{forward,strafe,crouch:holdC,run:runTouch||keys.has('ShiftLeft')||keys.has('ShiftRight'),up:vertical})
  if(charging){
   charge=clamp(charge+dt*.91)
   el('gauge').firstElementChild.style.width=charge*100+'%'
   const active=p.grip||p.nearbyBall()
   if(active?.record.sport)arc(p.game.preview(active.i,camera.position,p.look,charge,p.assist,!p.grip))
  }
  if(now-lastPick>.084||s.changed){
   lastPick=now
   lastHit=s.taking||slate.active?null:p.pick()
   prompt(lastHit)
  }
  return m
 }
 Object.assign(actions,{warp,disengage,sound:speak,flight,reset})
 ui=panels(env)
 setup()
 return {ui,update,stop,guide,fromCamera,use,orient,setCrouch,speak,clean,rotate,get yaw(){return yaw},get pitch(){return pitch}}
}
