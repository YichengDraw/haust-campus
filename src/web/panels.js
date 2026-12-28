import {byId as el,clamp} from './library.js'
import {windName,windLabels,winds,presetList} from './skyDriver.js'
import {hhmm,monthAndDay} from './solar.mjs'
import links from './links.json'

const glyph=name=>`<svg aria-hidden="true"><use href="#i-${name}"/></svg>`
const icons={mist:'cloud',cloud:'cloud',drizzle:'rain',rain:'rain',storm:'rain',blizzard:'wind',snow:'snow',sleet:'snow',thaw:'snow',dusk:'moon',night:'moon'}
const sel=v=>v?' selected':''
const chosen=(kind,options,active,cls='combo')=>`<div class="${cls}">${options.map(([v,t])=>`<button data-${kind}="${v}" class="${sel(v===active)}">${t}</button>`).join('')}</div>`
const check=(name,label,state)=>`<label class="bar">${label}<input type="checkbox" data-toggle="${name}" ${state?'checked':''}></label>`
const btn=(action,label,cls='chip')=>`<button data-action="${action}" class="${cls}">${label}</button>`
const headline=(label,detail='')=>`<div class="section"><h3>${label}</h3>${detail}</div>`
const prepare=(action,icon,label,tip)=>btn(action,`${glyph(icon)}<span>${label}<small>${tip}</small></span>${glyph('arrow')}`,'prep')
const list=(items)=>`<div class="steps">${items.map(([a,b])=>`<div><strong>${a}</strong><span>${b}</span></div>`).join('')}</div>`
const sliding=(name,label,val,min,max,step,read)=>`<label class="range"><span class="split"><span>${label}</span><output>${read(val)}</output></span><input data-num="${name}" aria-label="${label}" type="range" min="${min}" max="${max}" step="${step}" value="${val}" style="--at:${100*(val-min)/(max-min)}%"></label>`
const n=v=>Number(v).toFixed(1)
const percent=v=>Math.round(v*100)+'%'
const readings={
 minute:hhmm,dayNumber:monthAndDay,cloudCover:percent,kelvin:v=>v+' K',relight:percent,
 force:v=>`${v} 级 · ${windLabels[v]}  ${winds[v].toFixed(1)} m/s`,dir:v=>`${windName(v)}风  ${v}°`,precip:v=>`${n(v)} mm/h`,temp:v=>v+' °C',haze:percent,pressure:percent,
 fov:v=>v+'°',exposure:v=>(v>0?'+':'')+n(v)+' EV',focus:v=>v.toFixed(2)+' m',aperture:v=>v===0?'关闭':n(v),glare:percent,sensitivity:v=>n(v)+' ×',scale:percent,
}
const headings={places:'地点册',weather:'天气与风',sun:'时刻与灯光',camera:'摄影',options:'玩法与设置',flow:'水流实验'}
export const highlights=[
 {id:'fountain',name:'饮水处接水',p:[18.052,56.48,1.94],look:[18.052,55.761,1.325],crouch:true,link:'ground',tip:'点水嘴接水，点杯子拿起。按住 Q 倾倒，Z 扶正。'},
 {id:'wash',name:'水彩清洗池',p:[36.62,64.762,5.59],look:[37.384,64.844,5.021],link:'r209',tip:'点击龙头，在玩法与设置里可以调流量。'},
 {id:'lab',name:'实验台放水',p:[-35.91,51.87,5.59],look:[-36.881,52.15,4.975],link:'r210',tip:'点龙头开关水，瞄准后按 R 转动出水嘴。'},
 {id:'piano',name:'钢琴试音',p:[36.01,48.91,5.59],look:[37.057,48.914,4.755],link:'r213',tip:'用鼠标或手指点琴键，滚轮或双指可放大。'},
 {id:'chalk',name:'讲台写粉笔字',p:[-5.29,59.984,5.664],look:[-4.3785,60.613,5.613],link:'r204',tip:'点绿板写字，点幕布即可收起。'},
 {id:'smart',name:'电子教学屏',p:[19.02,61.241,5.59],look:[20.783,62,5.674],link:'r207',tip:'点击屏幕即可开关。'},
 {id:'ball',name:'投篮',tip:'拿起篮球，对准篮筐，按住 F 蓄力后松开。'},
 {id:'pitch',name:'踢球',tip:'靠近足球，面向球门，按住 F 蓄力后松开。'},
 {id:'pong',name:'乒乓对打',tip:'面向对面半台，按住 F 蓄力，来球时再次击球。'},
 {id:'flagpole',name:'看风与升旗',tip:'点击旗杆升降国旗，按 B 试试不同风力。'},
 {id:'willow',name:'柳荫听雨',weather:'rain',tip:'按 N 听雨落在树叶上，按 B 调风向与雨量。'},
 {id:'balcony',name:'外廊看雪',weather:'snow',tip:'在天气面板里升温，观察雨雪转换与地面积雪。'}
]
const walk=['gate','willow','pitch','pong','court','flagpole','r104','r101','fountain','r204','r207','lab','piano','balcony']
const pages=[['out','校园'],['floor1','一层'],['floor2','二层'],['try','体验']]
const bySpot=Object.fromEntries(highlights.map(x=>[x.id,x]))
const shots='接水  ·  写字  ·  弹琴  ·  试球'
export function panels(env){
 const {state,phys,world,metadata,climate,photo,water,camera,actions,notify}=env
 const {state:air,live,hydro}=climate
 const dock=el('dock'),body=el('content'),hud=el('hud')
 const places=metadata.anchors.slice(),all=Object.fromEntries(places.map(a=>[a.id,a]))
 const outside=places.filter(a=>!a.id.startsWith('r')||a.id==='reception')
 const order=['gate','willow','court','flagpole','flowers','west','ball','pitch','pong','store','reception','ground','steps','balcony','landing']
 let page='out',active='',here='gate',hereLink='gate',tour=-1,holdWater=false
 let saved=null
 const range=(key,label,value,min,max,step=1)=>sliding(key,label,value,min,max,step,readings[key])
 const cloud=()=>`<div class="presets">${presetList.map(p=>`<button data-weather="${p.id}" class="preset${sel(air.id===p.id)}">${glyph(icons[p.id]||'sun')}${p.name}</button>`).join('')}</div>
 ${prepare('sun','sun','时刻与灯光',air.calendar?monthAndDay(air.dayNumber)+'　'+hhmm(air.minute)+'　洛阳':'按日期与北京时间改变日照，调节室内灯光')}
 <div class="sliders">
 ${range('force','风力',air.force,0,12)}
 ${range('dir','来向',air.dir,0,359)}
 ${range('precip','降水量',air.precip,0,100,.1)}
 ${range('temp','气温',air.temp,-20,42,.5)}
 ${range('haze','雾量',air.haze,0,1,.01)}
 </div>
 <div id="meter">正在读取当前落点</div>
 <div class="bar">地表时间 ${chosen('speed',[[1,'实时'],[8,'8×'],[30,'30×']],air.speed)}</div>
 ${check('gust','叠加阵风',air.gust)}
 ${climate.field.available?check('trace','显示气流路径',air.trace):''}
 ${check('keep','切换天气时保持风力与风向',air.keep)}
 ${check('retain','切换时保留地面积水和积雪',holdWater)}
 ${check('flash','雷雨时的闪光',air.flash)}
 <div class="group">${btn('dry','清空雨雪','wide glass2')}${btn('fresh','恢复此天气','wide glass2')}</div>
 <p>风级按 10 米高度的参考风速换算。北风从北向南吹。${climate.field.available?'示踪线沿模型中的气流移动，蓝色表示风弱，金色表示风强。建筑和树冠会改变局部风向。':''}降水量按等量液态水计，−1 至 2 °C 时雨雪混合。地表时间只加快积水、融雪与排水。</p>
 ${prepare('flow','drop','试试水流实验','打开水龙头，观察水柱、溅落与杯中余量')}`
 function sunReadout(){
  const o=live.solar
  return o?`日出 <strong>${hhmm(o.sunrise)}</strong>　正午 ${hhmm(o.noon)}　日落 <strong>${hhmm(o.sunset)}</strong><br>高度 ${o.elevation.toFixed(1)}°　真方位 ${o.bearing.toFixed(1)}°`:'拖动时刻或日期滑块，按洛阳的太阳位置照亮校园。'
 }
 function currentLight(){
  const p=camera.position,room=world.roomOf(p)
  if(room)return [room.id,room.name]
  if(p.x>3.78&&p.x<7.2&&p.y>.4&&p.y<4.59&&p.z<3.3)return ['lodge','值班室']
  return []
 }
 function lightPage(){
  const [id,name]=currentLight()
  const on=id&&world.links.get(id==='lodge'?'lodge':id+'_light')?.[0].on
  return `${check('calendar','按洛阳日照推算',air.calendar)}
   <div class="sliders">
   ${range('minute','北京时间',air.minute,0,1439,1)}
   ${range('dayNumber','日期',air.dayNumber,1,365)}
   ${range('cloudCover','云量',air.cloudCover,0,1,.01)}</div>
   <div id="meter">${sunReadout()}</div>
   ${chosen('moment',[[462,'晨光'],[753,'正午'],[1068,'斜阳'],[1215,'夜晚']],air.calendar?air.minute:-1,'tabs')}
   ${headline('室内照明')}
   ${name?btn('local',name+'　'+(on?'关闭顶灯':'打开顶灯'),'wide glass2'):''}
   <div class="group">${btn('lit','全部开灯','wide glass2')}${btn('dark','全部关灯','wide glass2')}</div>
   <div class="sliders">${range('relight','顶灯亮度',air.relight,.12,1.8,.01)}${range('kelvin','灯光色温',air.kelvin,2700,7200,100)}</div>
   ${check('autoEV','自动测光',state.autoEV)}
   <p>太阳位置按平年和东八区时间估算。可以关掉顶灯，到音乐舞蹈室看窗格的投影。灯具功率和墙面反射率按模型设定。</p>
   <div class="group">${btn('weather','天气与风','wide glass2')}${btn('autoSun','恢复预设','wide glass2')}</div>`
 }
 function locationPage(){
  const group=page==='out'?order.map(id=>all[id]):page==='try'?highlights:places.filter(a=>a.id.startsWith('r'+page.at(-1)))
  return chosen('page',pages,page,'tabs')+
   `<div class="places">${group.map((a,i)=>`<button class="${sel(a.id===here)}" data-place="${a.id}"><b>${page.startsWith('floor')?a.id.slice(1):String(i+1).padStart(2,'0')}</b>${a.name}</button>`).join('')}</div>`+
   (page==='try'?prepare('water','drop','水流实验','调节流量、放慢水花，查看杯内水量'):prepare('try','play','动手体验',shots))+
   prepare('tour','walk',tour===-1?'从校门出发':'继续导览','按自己的节奏走过 14 处校园风景')+
   '<p>校园依据公开影像重建。房号、分班、室内位置和未见区域按比例估建，供漫游定位。</p>'
 }
 function flowPage(){
  return `<div class="places">${highlights.slice(0,3).map(o=>`<button data-place="${o.id}">${glyph('drop')}${o.name}</button>`).join('')}<button data-place="r111">${glyph('drop')}洗手池</button></div>
    <div class="sliders">${range('pressure','出水流量',water.settings.pressure,.1,1,.01)}</div>
    <div class="bar">播放速度 ${chosen('tempo',[[1,'实时'],[.5,'半速'],[.25,'¼×']],state.tempo)}</div>
    <div id="meter">等候接水</div>
    ${check('measure','漫游时显示杯中水量',state.measure)}
    <div class="group">${btn('closeWater','关闭水源','wide glass2')}${btn('resetWater','杯子归位','wide glass2')}</div>
    ${headline('接一杯水',list([['开关','点击水嘴或准星对准后按 E'],['拿起','点击杯身，滚轮调整距离'],['倾倒','按住 Q，松开保持角度'],['扶正','按 Z 或点触屏上的扶正'],['放手','再次点击或按 E']]))}
    <p>接半杯水，走到空地再倾倒。水量改变时，杯子的重量和转动惯量也会变化。地面会留下水痕，可以转身看看反光。较远的水源会暂停计算。</p>
    ${btn('weather','查看雨雪和地面积水','wide glass2')}`
 }
 const chooseQuality=()=>chosen('quality',[[0,'轻量'],[1,'均衡'],[2,'精细']],state.quality,'combo big')
 function options(){
  return `${chooseQuality()}
   ${check('auto','自动调节分辨率',state.auto)}
   <div class="sliders">${range('scale','渲染比例',state.scale,.45,1.75,.05)}
   ${range('sensitivity','视角灵敏度',state.sensitivity,.3,2.5,.1)}</div>
   ${check('audio','环境声与琴音',env.audio.enabled)}
   ${check('assist','球类瞄准辅助',phys.assist)}
   ${check('stats','显示帧率和画面尺寸',state.stats)}
   <div class="group">${btn('camera','摄影','wide glass2')}${btn('flight',phys.free?'回到地面':'自由飞行','wide glass2')}</div>
   ${prepare('flow','drop','水流实验','饮水处 · 实验台 · 水彩池')}
   ${headline('漫游',list(state.mobile?[['移动','拖左摇杆，推到边缘快跑'],['转头 / 变焦','拖动画面 / 双指缩放'],['互动','点物体或点互动按钮'],['球类','长按蓄力，松手击出']]:[
   ['W A S D','移动，按住 Shift 跑步'],['拖动 / 方向键','看向四周'],['空格 / C','跳跃 / 蹲下，飞行时升降'],['鼠标滚轮','变焦，拿物时调节距离'],['点击 / E','点物体或与准星处互动'],['F','按住蓄力，松开投掷或踢球'],
   ['R / Q / Z','旋转 / 倾倒 / 扶正'],['M / B / P','地点 / 天气 / 摄影'],['L / V / J','锁定鼠标 / 飞行 / 隐藏界面'],['N / H / Esc','声音 / 设置 / 返回']
   ]))}
   <p>可以坐上教室里的课凳、给黑板添几笔，或开窗看风吹动窗帘。导览中点下一站就能继续。</p>
   ${headline('球场记分',`<p id="scores"></p><div class="group">${btn('balls','球类复位','wide glass2')}${btn('reset','校园复位','wide glass2')}</div>`)}
   <p>校园复位会还原物件、擦去新笔迹并关闭水源。当前天气保留。</p>`
 }
 function cameraPage(){
  const p=photo.settings
  return `<div class="bar">取景方式 ${chosen('angle',[['wide','广角'],['portrait','特写'],['normal','标准']],state.angle)}</div>
    <div class="sliders">
    ${range('fov','垂直视角',Math.round(camera.fov),16,91)}
    ${range('exposure','曝光补偿',state.exposure,-2.5,2.5,.1)}
    ${range('aperture','景深虚化',p.aperture,0,13,.1)}
    ${range('focus','对焦距离',p.focus,.1,100,.01)}
    ${range('glare','高光扩散',p.glare,0,.65,.01)}
    </div>
    <div class="group">${btn('focus','中心对焦','wide glass2')}${btn('defaultLens','重置镜头','wide glass2')}</div>
    ${headline('照片长边',chosen('pixels',[[1920,'1920'],[2560,'2560'],[3840,'3840']],state.pixels,'combo big'))}
    <p>沿用当前画幅。按快门以精细模式重新绘制，保存不带界面的 PNG。焦距按中心碰撞面估算，可手动微调。</p>
    ${btn('compose','收起面板取景','wide primary')}`
 }
 function display(key,retain=false){
  if(!key){close();return}
  if(!retain)actions.disengage()
  active=key
  const prev=retain?body.scrollTop:0
  dock.hidden=false;dock.dataset.kind=key
  dock.querySelector('h2').textContent=headings[key]
  hud.classList.add('hasDock')
  document.querySelectorAll('[data-open]').forEach(e=>e.classList.toggle('selected',key===e.dataset.open))
  body.innerHTML=({places:locationPage,weather:cloud,sun:lightPage,options,camera:cameraPage,flow:flowPage})[key]()
  body.scrollTop=prev
  if(key==='camera')setPhoto(true)
  else if(state.taking)setPhoto(false)
  metrics()
 }
 function setPhoto(value){
  state.taking=value;hud.classList.toggle('taking',value);el('retake').hidden=!value
  if(value&&!saved)saved=[camera.fov,photo.settings.aperture,photo.settings.focus,photo.settings.glare,state.exposure]
  if(!value&&saved){[camera.fov,photo.settings.aperture,photo.settings.focus,photo.settings.glare,state.exposure]=saved;camera.updateProjectionMatrix();saved=null}
  el('photoBtn').classList.toggle('selected',value)
 }
 function close(){
  active='';hud.classList.remove('hasDock');dock.hidden=true
  document.querySelectorAll('[data-open]').forEach(e=>e.classList.toggle('selected',state.taking&&e.dataset.open==='camera'))
 }
 function toggle(key){if(active===key)close();else display(key)}
 function focus(){
  const p=photo.settings
  p.focus=clamp(phys.focusDepth(),.1,100)
  if(p.aperture<.05)p.aperture=3.2
  if(active==='camera')display(active,true)
  notify('已对焦到 '+p.focus.toFixed(2)+' 米')
 }
 function header(){
  el('skyIcon').setAttribute('href','#i-'+(icons[air.id]||'sun'))
  el('windLabel').textContent=windName(air.dir)+' '+air.force+' 级'
  el('skyName').textContent=air.manual&&air.precip>0?(live.snow>=.99?'雪':live.snow>.01?'雨夹雪':'雨'):air.name
 }
 function setSky(key){
  climate.preset(key,holdWater);state.changed=true;header()
  if(active==='weather')display(active,true)
 }
 function metrics(){
  const meter=el('meter')
  if(active==='weather'){
   const p=phys.free?camera.position:phys.foot,m=hydro.sample(p.x,p.y)
   const wet=m&&p.z<.28
   const field=climate.field,loc=field.local,speed=loc.length()
   const dir=(Math.atan2(-loc.x,-loc.y)*180/Math.PI+field.heading+360)%360
   const room=field.room
   const airInfo=room?`室内 <strong>${n(speed)} m/s</strong>　换气 ${n(room.ach)} 次/时<br>开口 ${n(room.openArea)} m²　压差 ${n(room.dp)} Pa<br>`:field.available?`这里 ${speed>.18?windName(dir)+'风 ':''}<strong>${n(speed)} m/s</strong>　旗面 ${n(field.flag.length())} m/s<br>`:''
   meter.innerHTML=`${airInfo}上游 <strong>${n(live.windVector.length())} m/s</strong>　地表已过 ${Math.floor(live.seconds||0)} 秒<br>${wet?`此处水深 <strong>${(1000*m.depth).toFixed(2)} mm</strong>　积雪 ${n(m.snow*1000)} mm`:'到露天地面查看脚下的水深和积雪'}`
   header()
  }
  if(active==='flow'){
   const d=Array.from(water.slots).sort((a,b)=>camera.position.distanceTo(a.origin)-camera.position.distanceTo(b.origin))[0]
   const cup=phys.grip?.record.vessel?phys.grip:d?.cup
   meter.innerHTML=d?`${d.tap?.record.label||'手持水杯'}　<strong>${d.temp} ℃</strong>　${d.tap?.openWater?n(d.tap.record.lpm*water.settings.pressure):0} L/min<br>${cup?'杯内 '+Math.round(cup.waterMl||0)+' mL　':''}粒子 ${d.frame?.count||0}　${d.hz} Hz`:'选一处水源，点水嘴开始实验。'
   const film=hydro.film?.totals()
   if(film?.retained>.01)meter.innerHTML+=`<br>地面水膜 <strong>${n(film.retained)} mL</strong>　湿区 ${film.area.toFixed(2)} m²`
  }
  if(active==='options'){
   const s=phys.game.score
   el('scores').textContent=`篮球 ${s.basketball} 分　足球 ${s.football} 球　乒乓 ${s.pingpong} 板`
  }
 }
 function route(j){
  if(j>=walk.length)j=-1
  tour=j;el('tourRibbon').hidden=j<0
  if(tour<0)return
  go(walk[j],true)
  el('tourRibbon').firstElementChild.textContent=`${j+1} / ${walk.length}　${all[walk[j]]?.name||bySpot[walk[j]]?.name}`
  el('nextStop').textContent=j+1===walk.length?'走完了':'下一站'
 }
 function go(id,inRoute=false,tryIt=false,save=true){
  if(!inRoute)route(-1)
  if(/^\d{3}$/.test(id))id='r'+id
  const ref=bySpot[id]
  const link=ref?.link||id
  let v=ref?.p?ref:(all[link]||all[links.toCampus[id]]||all.gate)
  if(id==='ball')v={...v,p:[17.65,11.49,1.598]}
  if(id==='pitch')v={...v,p:[-27.36,17.7,1.598],look:[-6.3,17.7,-2.07]}
  if(tryIt&&['ball','pitch','pong'].includes(id)){
   const ball=phys.ids.get({ball:'ball01',pitch:'ball03',pong:'ball05'}[id])
   if(ball)phys.restore(ball)
   if(id==='pong')v={...v,look:[33.31,7.18,.866]}
  }
  const hint=(tryIt||ref?.p||inRoute)?ref?.tip:null
  if(tryIt&&ref?.weather)setSky(ref.weather)
  if(state.taking)setPhoto(false)
  close()
  actions.warp(v)
  if(hint)notify(state.mobile?hint.replace('按住 Q 倾倒，Z 扶正。','长按倾倒，轻点扶正。').replace('按住 F','按住击球键').replace('按 B','在天气面板').replace('按 N','打开声音').replace('按 R','点转动'):hint,5300)
  if(save&&location.hash.slice(1)!==id){
   try{history.replaceState(null,'','#'+id)}catch{}
  }
  locate()
 }
 function locate(){
  const p=camera.position
  const r=world.roomOf(p)
  const spot=bySpot[phys.spawnId]
  let k=r?'r'+r.id:null
  if(spot?.p&&Math.hypot(spot.p[0]-p.x,spot.p[1]-p.y)<1.12&&Math.abs(spot.p[2]-p.z)<1.24)k=spot.id
  if(!k){
   let best=Infinity
   for(const a of outside){
    const d=(p.x-a.p[0])**2+(p.y-a.p[1])**2+14*(p.z-a.p[2])**2
    if(d<best){k=a.id;best=d}
   }
  }
  const text=(all[k]||bySpot[k])?.name||'校园'
  const label=(phys.free?'飞行 · ':'')+text
  if(label!==el('here').textContent)el('here').textContent=label
  here=k;const h=bySpot[k]?.link||k
  if(h!==hereLink||k==='fountain'){
   const pano=k==='fountain'?'h1ee':links.toPanorama[h]||'gate'
   if(el('panorama').getAttribute('href')!=='Panorama.html#'+pano)el('panorama').href='Panorama.html#'+pano
   hereLink=k==='fountain'?k:h
  }
  return text
 }
 function clearTaps(){
  for(const a of water.taps)if(a.openWater)water.toggle(a)
 }
 function resetWater(){
  clearTaps();water.reset()
  for(const a of water.cups)phys.restore(a)
  state.changed=true;notify('水源已关，水杯已归位')
 }
 const commands={
  sun:()=>display('sun'),lit:()=>{phys.setLights('all',true);display('sun',true)},dark:()=>{phys.setLights('all',false);display('sun',true)},
  local:()=>{const [id]=currentLight();if(id){const key=id==='lodge'?'lodge':id+'_light';phys.setLights(id,!world.links.get(key)?.[0].on)}display('sun',true)},
  autoSun:()=>{climate.configure({calendar:false,kelvin:5500,relight:1});state.autoEV=true;phys.setLights('all',true);display('sun',true)},
  try:()=>{page='try';display('places')},tour:()=>route(Math.max(tour,0)),dry:()=>{climate.seed(0,0);notify('已清空地表，按当前天气重新累积')},
  fresh:()=>{air.keep=false;climate.preset(air.id);state.changed=true;display('weather',true)},
  closeWater:()=>{clearTaps();notify('水源已关')},resetWater,flow:()=>display('flow'),water:()=>display('flow'),weather:()=>display('weather'),
  camera:()=>display('camera'),focus,defaultLens:()=>{actions.lens(66);photo.settings.aperture=0;photo.settings.glare=.178;state.exposure=0;state.angle='normal';display('camera',true)},compose:close,
  flight:()=>{close();actions.flight()},reset:()=>{route(-1);close();actions.reset()},balls:()=>{phys.reset(true);notify('球已归位，比分清零')},
 }
 body.addEventListener('click',e=>{
  const b=e.target.closest('button')
  if(!b)return
  const d=b.dataset
  if(d.action)commands[d.action]?.()
  else if(d.place)go(d.place,false,page==='try'&&active==='places')
  else if(d.page){page=d.page;display('places')}
  else if(d.weather)setSky(d.weather)
  else{
   if(d.moment)climate.configure({minute:+d.moment})
   if(d.speed)air.speed=+d.speed
   if(d.tempo)state.tempo=+d.tempo
   if(d.pixels)state.pixels=+d.pixels
   if(d.quality)actions.quality(+d.quality)
   if(d.angle){state.angle=d.angle;actions.lens({normal:66,wide:84,portrait:29}[d.angle])}
   display(active,true)
  }
 })
 body.addEventListener('input',e=>{
  const b=e.target,d=b.dataset,k=d.toggle
  if(k){
   if(k==='calendar'){climate.configure({calendar:b.checked});display('sun',true)}
   else if(k==='autoEV')state.autoEV=b.checked
   else if(k==='audio')actions.sound(b.checked)
   else if(k==='auto')state.auto=b.checked
   else if(k==='stats'){state.stats=b.checked;el('hudStats').hidden=!b.checked}
   else if(k==='assist')phys.assist=b.checked
   else if(k==='measure')state.measure=b.checked
   else if(k==='retain')holdWater=b.checked
   else air[k]=b.checked
   return
  }
  const key=d.num
  if(!key)return
  const v=+b.value
  b.previousElementSibling.querySelector('output').textContent=readings[key](v)
  b.style.setProperty('--at',100*(v-Number(b.min))/(Number(b.max)-Number(b.min))+'%')
  if(key==='pressure')water.settings.pressure=v
  else if(key in air){
   climate.configure({[key]:v});header()
   if(active==='sun'){
    body.querySelector('[data-toggle=calendar]').checked=air.calendar
    el('meter').innerHTML=sunReadout()
    for(const b of body.querySelectorAll('[data-moment]'))b.classList.toggle('selected',air.calendar&&air.minute===+b.dataset.moment)
   }
  }
  else if(key==='fov')actions.lens(v)
  else if(key==='scale'){body.querySelector('[data-toggle=auto]').checked=state.auto=false;state.scale=v;actions.resize()}
  else if(key in photo.settings)photo.settings[key]=v
  else state[key]=v
 })
 el('closeDock').onclick=close
 for(const b of document.querySelectorAll('[data-open]'))b.onclick=()=>toggle(b.dataset.open)
 el('leaveTour').onclick=()=>route(-1)
 el('nextStop').onclick=()=>route(tour+1)
 el('focusBtn').onclick=focus
 el('photoBack').onclick=()=>{setPhoto(false);close()}
 el('shutter').onclick=()=>actions.capture(locate())
 return {toggle,display,go,close,focus,locate,metrics,header,setPhoto,setSky,route,resetWater,get active(){return active},get tour(){return tour},get here(){return here}}
}
