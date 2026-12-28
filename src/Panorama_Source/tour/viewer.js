(()=>{
'use strict';
const {nodes,start,game,refs}=DATA, byID=new Map(nodes.map((n,i)=>[n.id,{...n,index:i}]));
const svg=(id,cls='')=>'<svg aria-hidden="true" class="'+cls+'"><use href="#i-'+id+'"/></svg>';
const floorName=['室外','一层','二层'],area=n=>n.room?floorName[n.floor]+' · '+n.room:n.floor?'教学楼 · '+floorName[n.floor]:'校园';
let item=null,asset='',version=0,requested=null,rotate=false,drawer=null,returnTo=null,filter=0,clean=false;
let yaw=0,pitch=0,fov=80,currentRaf=0,anim=null,hotspots=[],last=0,renderTimer=0;
let engine=makeView(),lost=false,first=true;
const stage=$('stage'),root=$('tour'),markers=$('markers');
const fingers=new Map(), held=new Set(), motionOK=!matchMedia('(prefers-reduced-motion:reduce)').matches;
let width=innerWidth||1,height=innerHeight||1,origin=null,dragged=false,tipTimer,tipHide,delay;
const skyNames={day:'晴日',morning:'晨光',overcast:'阴天',clear:'晴空',gold:'午后',sunset:'夕阳',evening:'黄昏',rain:'雨天'};
function tip(s,ms=2200){
 clearTimeout(tipTimer);clearTimeout(tipHide);
 const e=$('help');e.hidden=false;e.textContent=s;
 requestAnimationFrame(()=>e.classList.add('show'));
 tipTimer=setTimeout(()=>{e.classList.remove('show');tipHide=setTimeout(()=>e.hidden=true,300)},ms);
}
const icon=(id,name)=>$(id).querySelector('use').setAttribute('href','#i-'+name);
function draw(fast=false){
 if(lost||!item)return;
 const v=direction(yaw,pitch),ext=lensSize(width,height,fov);
 engine.render(v,ext,fast,width,height);
 $('home').querySelector('svg').style.transform='rotate('+(-yaw)+'deg)';
 $('plus').disabled=fov<=minFov()+.01;$('minus').disabled=fov>=106-.01;
 if(!clean)project(v,ext);
}
function minFov(){return item&&item.w>5000?21:28}
let occupied=null;
function measureHUD(){
 const rects=[];
 for(const el of document.querySelectorAll('.nameplate,.tools,.bar,#where,.rail,#zen')){
  const {left,top,right,bottom}=el.getBoundingClientRect();
  if(bottom>top)rects.push([left,top,right,bottom]);
 }
 return rects;
}
function nearHUD(x,y,w,h){
 return occupied.some(([a,b,c,d])=>x>a-w&&x<c+w&&y>b-h&&y<d+h);
}
function project(axes,ext){
 if(!occupied)occupied=measureHUD();
 const busy=[],mobile=width<=620||height<470,side=mobile?24:31;
 // First accept markers closest to the optical axis, then suppress collisions.
 const visible=[];
 for(const m of hotspots){
  const d=m.vector;
  const [x,y,z]=axes.map(a=>a[0]*d[0]+a[1]*d[1]+a[2]*d[2]);
  if(z<.01){m.el.hidden=true;continue}
  const px=(1+x/(z*ext[0]))*width*.5,py=(1-y/(z*ext[1]))*height*.5;
  if(px<side||px>width-side||py<side||py>height-side||nearHUD(px,py,side,side)){m.el.hidden=true;continue}
  m.x=px;m.y=py;m.dist=z;visible.push(m);
 }
 visible.sort((a,b)=>b.dist-a.dist);
 for(const m of visible){
  if(busy.some(a=>Math.hypot(a.x-m.x,a.y-m.y)<(mobile?44:56))){m.el.hidden=true;continue}
  busy.push(m);m.el.hidden=false;m.el.style.left=m.x.toFixed(2)+'px';m.el.style.top=m.y.toFixed(2)+'px';
 }
 for(const m of busy){
  const ok=busy.length<=3&&m.x>65&&m.x<width-65&&m.y<height-68&&!nearHUD(m.x,m.y+34,60,18)&&
    !busy.some(a=>a!==m&&Math.abs(a.x-m.x)<107&&Math.abs(a.y-m.y)<63);
  m.el.classList.toggle('show',ok);
 }
}
function animate(){
 if(!currentRaf)currentRaf=requestAnimationFrame(tick);
}
function tick(now){
 currentRaf=0;
 const dt=clamp((now-last)/1000,0,.05);last=now;
 if(rotate)yaw+=5.4*dt;
 if(held.size){
  const d=40*dt*fov/67;
  if(held.has('ArrowLeft'))yaw-=d;
  if(held.has('ArrowRight'))yaw+=d;
  if(held.has('ArrowUp'))pitch+=d;
  if(held.has('ArrowDown'))pitch-=d;
 }
 if(anim){
  const t=clamp((now-anim.start)/anim.ms,0,1),q=.5-Math.cos(Math.PI*t)/2;
  yaw=anim.y+q*anim.dy;pitch=anim.p+q*anim.dp;fov=anim.z+q*anim.dz;
  if(t>=1)anim=null;
 }
 pitch=clamp(pitch,-89.96,89.96);
 const keep=!!(rotate||anim||held.size);
 draw(keep||fingers.size>0);
 if(keep)animate();
}
function stop(){
 rotate=false;anim=null;held.clear();$('auto').setAttribute('aria-pressed','false');
}
function move(toY,toP,toF,ms=385){
 stop();
 toF=clamp(toF,minFov(),106);
 const dy=((toY-yaw)%360+540)%360-180;
 if(!motionOK){yaw+=dy;pitch=toP;fov=toF;draw();return}
 anim={y:yaw,p:pitch,z:fov,dy:dy,dp:toP-pitch,dz:toF-fov,start:performance.now(),ms};
 animate();
}
function home(){if(item)move(item.yaw,item.pitch,item.fov,475)}
function step(n){
 const cur=requested||item;if(cur)go(nodes[(cur.index+nodes.length+n)%nodes.length].id);
}
let nextPoint=-1;
function facePoint(back){
 if(!hotspots.length||clean)return;
 const count=hotspots.length;
 nextPoint=(nextPoint===-1?(back?count-1:0):(nextPoint+(back?-1:1)+count)%count);
 const {link,el}=hotspots[nextPoint];
 move(link.yaw,link.pitch,item.fov,360);
 // Focus after the turn so Enter can follow the indicated route.
 const focus=()=>{if(el.isConnected&&!el.hidden&&!anim)el.focus({preventScroll:true})};
 if(motionOK)setTimeout(focus,415);else focus();
}
function makeMarkers(){
 nextPoint=-1;
 markers.replaceChildren();hotspots=[];
 for(const link of item.links){
  if(!byID.has(link.id))continue;
  const b=document.createElement('button');b.className='place';b.setAttribute('aria-label','前往'+link.label);
  b.dataset.target=link.id;
  if(link.door)b.dataset.door=link.door;
  b.innerHTML='<span class="arrow">'+svg('direction')+'</span><span class="tag"></span>';b.lastChild.textContent=link.label;
  b.addEventListener('click',()=>go(link.id));markers.appendChild(b);
  hotspots.push({el:b,link,vector:direction(link.yaw,link.pitch)[2]});
 }
}
function updateText(n){
 occupied=null;
 $('title').textContent=n.label;$('zone').textContent=area(n);$('view').textContent=n.title;
 $('step').innerHTML=String(n.index+1).padStart(2,'0')+'<i>/</i><span>'+nodes.length+'</span>';
 const hasLight=n.alt&&n.alt.length>0;
 $('light').hidden=!hasLight;
 if(hasLight){
  const to=nextLight();$('light').querySelector('span').textContent=skyNames[to.sky]||to.sky;
  $('light').title='切换到'+(skyNames[to.sky]||to.sky);
  $('light').setAttribute('aria-label',$('light').title);
 }
 $('campus').hidden=!game;
 document.title=n.label+' · 河南科技大学附属小学 · 全景漫游';
}
function nextLight(){
 const alts=[item,...(item.alt||[])];
 return alts[(alts.findIndex(a=>a.id===asset)+1)%alts.length];
}
function hashTarget(){
 let id=location.hash.slice(1).split(/[?&]/)[0];if(/^\d{3}$/.test(id))id='r'+id;
 return byID.has(id)?id:start;
}
function elementReady(key){
 // The parser creates the script before its final base64 chunk arrives.
 // A following sibling means that the entire element has now been parsed.
 const ready=()=>$(key)?.nextSibling||document.readyState!=='loading';
 if(ready())return Promise.resolve($(key));

 return new Promise(r=>{
  const check=()=>{if(ready()){obs.disconnect();document.removeEventListener('DOMContentLoaded',check);r($(key))}};
  const obs=new MutationObserver(check);
  obs.observe(document.body,{childList:true});
  document.addEventListener('DOMContentLoaded',check,{once:true});
 });
}
async function go(id,alt=null,force=false){
 const n=byID.get(id);if(!n)return;
 const imageID=alt?alt.id:n.id;
 if(!force&&item===n&&asset===imageID&&(!requested||requested===item)){closeDrawer();home();return}
 const serial=++version;
 stop();closeDrawer();requested=n;
 clearTimeout(delay);
 $('msg').textContent='正在打开'+n.label;
 $('loading').hidden=!!item;
 delay=setTimeout(()=>{root.classList.add('wait');$('loading').hidden=false},140);
 if(first){$('blank').style.backgroundImage='url('+n.thumb+')';$('blank').classList.add('alive')}
 let pic,localURL;
 try{
  const src=await elementReady('p-'+imageID);
  if(serial!==version)return;
  if(!src)throw Error('缺少画面');
  // Hold just one decoded bitmap. In particular, avoid retaining a second
  // copy of every 8K frame as an entry in the browser's data-URL cache.
  let bytes;
  if(Uint8Array.fromBase64)bytes=Uint8Array.fromBase64(src.textContent);
  else{
   const raw=atob(src.textContent);
   bytes=new Uint8Array(raw.length);
   for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
  }
  const blob=new Blob([bytes],{type:'image/webp'});
  bytes=null;
  if(window.createImageBitmap){
   const sourceWidth=(alt||n).w;
   const cap=engine.type==='Canvas'?4096:
     (navigator.deviceMemory&&navigator.deviceMemory<=4&&navigator.maxTouchPoints?4096:8192);
   const resize=sourceWidth>cap?{resizeWidth:cap,resizeHeight:cap/2,resizeQuality:'high'}:{};
   try{pic=await createImageBitmap(blob,resize)}catch(_){}
  }
  if(!pic){
   pic=new Image();pic.decoding='async';
   localURL=URL.createObjectURL(blob);
   pic.src=localURL;
   if(pic.decode)await pic.decode();
   else await new Promise((ok,no)=>{pic.onload=ok;pic.onerror=no});
  }
  if(serial!==version)return;
  try{engine.upload(pic)}catch(err){engine=makeView(true);engine.upload(pic)}
  if(!item||!force&&item!==n){yaw=n.yaw;pitch=n.pitch;fov=n.fov}
  item=n;requested=null;asset=imageID;root.dataset.scene=n.id;root.dataset.sky=(alt||n).sky;
  updateText(n);makeMarkers();draw();
  try{history.replaceState(null,'','#'+n.id)}catch(e){location.hash=n.id}
  if(first){
   first=false;$('blank').classList.remove('alive');
   setTimeout(()=>{$('blank').style.backgroundImage='none'},540);
   if(width>985&&!clean)tip('拖动环顾  ·  滚轮缩放  ·  点箭头前往下一处',3400);
  }
 }catch(err){
  if(serial===version){requested=null;tip('当前画面打开失败，可从地点册重试。',5200);console.error(id,err)}
 }finally{
  if(serial===version){
   clearTimeout(delay);$('loading').hidden=true;root.classList.remove('wait');
   stage.focus({preventScroll:true});
  }
  if(pic?.close)pic.close();else if(pic)pic.removeAttribute('src');
  if(localURL)URL.revokeObjectURL(localURL);
 }
}
function toggleClean(){
 clean=!clean;root.classList.toggle('clean',clean);
 for(const el of document.querySelectorAll('.hud'))el.inert=clean;
 $('zen').title=clean?'显示界面（H）':'隐藏界面（H）';$('zen').setAttribute('aria-label',clean?'显示界面':'隐藏界面');
 icon('zen',clean?'eye-off':'eye');if(!clean)draw();else $('help').hidden=true;
}
function auto(){
 const set=!rotate;stop();rotate=set;$('auto').setAttribute('aria-pressed',String(set));
 if(set){last=performance.now();animate()}else draw();
}
function buildList(scroll=false){
 const list=$('cards'),q=$('query').value.trim().toLowerCase();
 list.replaceChildren();$('tabs').classList.toggle('searching',!!q);
 for(const t of $('tabs').children)t.setAttribute('aria-pressed',String(+t.dataset.floor===filter));
 const select=nodes.filter(n=>q?[n.label,n.title,n.room,n.id,n.focus,area(n),'教学楼'].slice(0,n.floor?7:6).join(' ').toLowerCase().includes(q):n.floor===filter);
 $('count').textContent=q?'找到 '+select.length+' 处':nodes.length+' 个视点';
 let chosen;
 for(const n of select){
  const b=document.createElement('button');b.className='card';
  b.innerHTML='<div class="pic"><img loading="lazy" width="320" height="200" alt=""></div><strong></strong><small></small>';
  if(n.alt?.length){
   const badge=document.createElement('span');badge.className='lightBadge';badge.textContent=skyNames[n.alt[0].sky]+'对照';
   b.firstChild.appendChild(badge);
  }
  b.querySelector('img').src=n.thumb;b.querySelector('strong').textContent=n.label;b.querySelector('small').textContent=(n.room?n.room+' · ':q?area(n)+' · ':'')+n.title;
  b.addEventListener('click',()=>go(n.id));
  if(item&&item.id===n.id){b.setAttribute('aria-current','true');chosen=b}
  list.appendChild(b);
 }
 if(!select.length)list.innerHTML='<div id="empty">没有找到这个地点，试试“音乐”或“204”。</div>';
 list.scrollTop=0;
 if(scroll&&chosen)requestAnimationFrame(()=>chosen.scrollIntoView({block:'nearest'}));
}
function showAbout(){
 if(!item)return;
 $('here').textContent=item.label+' · '+item.title;
 $('story').textContent=item.focus;
 const view=item.alt?.find(n=>n.id===asset)||item;
 $('readout').textContent=(skyNames[view.sky]||'白天')+' · '+view.w+' × '+view.w/2+'  等距柱状全景';
 const proof=refs[item.source]||refs.model;
 $('evidence').textContent=proof.text;
 $('sources').replaceChildren();
 for(const [name,url] of proof.links||[]){
  const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';
  a.textContent=name;a.insertAdjacentHTML('beforeend',svg('exit'));$('sources').appendChild(a);
 }
 $('footnote').textContent='河南科技大学附属小学 · 洛阳西苑校址。画面由 Blender Cycles 渲染，天空使用 Poly Haven 的 CC0 素材。';
}
function openDrawer(which){
 if(!item)return;
 if(drawer){closeDrawer();return}
 stop();returnTo=document.activeElement;
 drawer=$(which);drawer.hidden=false;$('mask').hidden=false;
 for(const el of document.querySelectorAll('header,footer,.rail,#zen,#markers,#stage'))el.inert=true;
 if(which==='gallery'){
  filter=item.floor;$('query').value='';buildList(true);$('browse').setAttribute('aria-expanded','true');
 }else showAbout();
 drawer.querySelector('.x').focus({preventScroll:true});
}
function closeDrawer(){
 if(!drawer)return;
 for(const el of document.querySelectorAll('header,footer,.rail,#zen,#markers,#stage'))el.inert=clean&&el.classList.contains('hud');
 drawer.hidden=true;drawer=null;$('mask').hidden=true;$('browse').setAttribute('aria-expanded','false');
 if(returnTo&&returnTo.isConnected)returnTo.focus({preventScroll:true});
}
function toggleFull(){
 if(document.fullscreenElement||document.webkitFullscreenElement){
  if(document.exitFullscreen)document.exitFullscreen();else document.webkitExitFullscreen();
 }else{
  const el=document.documentElement;
  const fn=el.requestFullscreen||el.webkitRequestFullscreen;
  if(fn){const job=fn.call(el);job?.catch(()=>tip('当前窗口不支持全屏'))}
 }
}
function fullState(){
 const full=!!(document.fullscreenElement||document.webkitFullscreenElement);
 icon('full',full?'norm':'full');$('full').title=full?'退出全屏（F）':'全屏（F）';$('full').setAttribute('aria-label',full?'退出全屏':'全屏');
}
if(!(document.documentElement.requestFullscreen||document.documentElement.webkitRequestFullscreen))$('full').hidden=true;
for(const name of ['fullscreenchange','webkitfullscreenchange'])document.addEventListener(name,fullState);
const actions={
 browse:()=>openDrawer('gallery'),mask:closeDrawer,info:()=>openDrawer('about'),home,auto,zen:toggleClean,
 prev:()=>step(-1),next:()=>step(1),plus:()=>move(yaw,pitch,fov*.81,230),
 minus:()=>move(yaw,pitch,fov*1.23,230),full:toggleFull,
 light:()=>go(item.id,nextLight()),campus:()=>{if(game&&item)location.href=game+'#'+item.campus}
};
for(const [id,cb]of Object.entries(actions))$(id).addEventListener('click',cb);
document.querySelectorAll('.x').forEach(b=>b.addEventListener('click',closeDrawer));
for(const b of $('tabs').children)b.onclick=()=>{filter=+b.dataset.floor;buildList()};
$('query').addEventListener('input',()=>buildList());
function track(e){fingers.set(e.pointerId,[e.clientX,e.clientY])}
function span(){
 const [a,b]=fingers.values();return b?Math.max(3,Math.hypot(a[0]-b[0],a[1]-b[1])):0
}
let downTime=0,tap=0,tapTask;
stage.addEventListener('pointerdown',e=>{
 if(!item||e.button>0||drawer)return;
 stop();stage.setPointerCapture(e.pointerId);track(e);
 if(fingers.size===1){origin=[e.clientX,e.clientY];downTime=performance.now();dragged=false}
 else dragged=true;
});
stage.addEventListener('pointermove',e=>{
 const p=fingers.get(e.pointerId);if(!p)return;
 if(fingers.size>=2){
  const prev=span();track(e);const next=span();
  fov=clamp(2*deg*Math.atan(Math.tan(fov*rad/2)*prev/next),minFov(),106);
 }else{
  if(!dragged&&Math.hypot(e.clientX-origin[0],e.clientY-origin[1])<3)return;
  dragged=true;const factor=2*Math.tan(fov*rad*.5)/Math.max(width,height);
  yaw+=(e.pointerType==="mouse"?1:-1)*deg*Math.atan((e.clientX-p[0])*factor);
  pitch=clamp(pitch+deg*Math.atan((e.clientY-p[1])*factor),-89.96,89.96);
  track(e);
 }
 animate();
});
function release(e){
 if(!fingers.has(e.pointerId))return;
 fingers.delete(e.pointerId);
 if(!fingers.size){
  animate();
  if(!dragged&&e.type==='pointerup'&&performance.now()-downTime<480){
   const now=performance.now();clearTimeout(tapTask);
   if(now-tap<300){home();tap=0}else{tap=now;tapTask=setTimeout(toggleClean,301)}
  }
 }
}
for(const key of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(key,release);
root.addEventListener('wheel',e=>{
 if(drawer||!item)return;
 e.preventDefault();stop();
 const dy=e.deltaY*(e.deltaMode===1?14:e.deltaMode===2?height:1);
 fov=clamp(fov*Math.exp(clamp(dy*(e.ctrlKey?.007:.0013),-.24,.24)),minFov(),106);
 clearTimeout(renderTimer);animate();
 renderTimer=setTimeout(()=>draw(),130);
},{passive:false});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){if(drawer)closeDrawer();else if(clean)toggleClean();else stop();return}
 if(drawer){
  if(e.key==='Tab'){
   const nodes=[...drawer.querySelectorAll('button,input,a')].filter(e=>e.offsetWidth>0);
   if(e.shiftKey&&document.activeElement===nodes[0]){e.preventDefault();nodes.at(-1).focus()}
   else if(!e.shiftKey&&document.activeElement===nodes.at(-1)){e.preventDefault();nodes[0].focus()}
  }
  return;
 }
 if(e.metaKey||e.altKey||e.ctrlKey||!item)return;
 if(/^Arrow/.test(e.key)){
  e.preventDefault();if(!held.size){stop();last=performance.now()-25}
  held.add(e.key);animate();return;
 }
 const key=e.key.toLowerCase();
 if(key===' '&&document.activeElement.tagName==='BUTTON')return;
 const command={n:()=>facePoint(e.shiftKey),m:actions.browse,' ':auto,r:home,h:toggleClean,f:toggleFull,i:actions.info,'+':actions.plus,'=':actions.plus,'-':actions.minus,pageup:actions.prev,pagedown:actions.next}[key];
 if(command&&!e.repeat){e.preventDefault();command()}
});
document.addEventListener('keyup',e=>{if(held.delete(e.key))animate()});
window.addEventListener('blur',()=>{fingers.clear();held.clear();dragged=true});
window.addEventListener('hashchange',()=>{if(hashTarget()!==item?.id)go(hashTarget())});
window.addEventListener('resize',()=>{width=innerWidth||1;height=innerHeight||1;occupied=null;animate()});
$('sphere').addEventListener('webglcontextlost',e=>{
 e.preventDefault();lost=true;stop();
 engine=makeView(true);lost=false;
 if(item)go(item.id,null,true);
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
go(hashTarget());
})();
