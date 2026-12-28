import * as T from 'three'
import {byId,clamp} from './library.js'
const palette=['#f6f5e7','#ffdf78','#ff9086','#88e0fc','#b8efa9']
const make=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h})
const points=100
export function slateTools(metadata,maps,style){
 const sheets=new Map(),el=byId('slate')
 let active=null,doc,live,width,height,ink=0,eraser=false,ctx,background
 const mats=Object.values(metadata.materials)
 function sceneLayer(a){
  if(sheets.has(a))return sheets.get(a)
  const r=a.record
  const w=Math.min(1960,Math.round(688*r.width)),h=Math.round(w*r.height/r.width)
  const canvas=make(w,h),tex=new T.CanvasTexture(canvas)
  tex.anisotropy=4
  const geo=new T.PlaneGeometry(r.width-.009,r.height-.009)
  const mat=new T.ShaderMaterial({uniforms:{stamp:{value:tex},exposure:style.u.exposure,level:{value:1}},
    vertexShader:'varying vec2 at; void main(){at=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 at;uniform float exposure,level;uniform sampler2D stamp;void main(){vec4 c=texture2D(stamp,at);gl_FragColor=vec4(c.rgb*(.32+.56*level)*clamp(sqrt(exposure*.51),.78,1.13),c.a);}',
    transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetUnits:-2})
  const layer=new T.Mesh(geo,mat)
  layer.rotation.x=Math.PI*.5;layer.position.y=-.0021
  layer.userData.drawn=true;layer.visible=false;layer.renderOrder=2
  const room=Number(r.id.split('/')[0])
  layer.onBeforeRender=()=>mat.uniforms.level.value=style.u.lamps.value[(room>200?13:0)+room%100-1]??1
  a.group.add(layer)
  const d={canvas,tex,layer,history:[]}
  sheets.set(a,d);return d
 }
 function stamp(g,stroke,k=0){
  const {color,positions,thickness}=stroke
  if(color==='clear'){
   g.globalAlpha=1;g.fillStyle='#234441';g.fillRect(0,0,width,height);return
  }
  if(color==='original'){g.clearRect(0,0,width,height);return}
  const erase=color==='rub'
  g.strokeStyle=erase?'#234441':color;g.globalAlpha=erase?1:.91
  g.lineJoin='round';g.lineCap='round';g.lineWidth=thickness
  g.beginPath()
  const p=positions
  g.moveTo(p[k],p[k+1]);g.lineTo(p[k]+.04,p[k+1])
  for(let i=k+2;i<p.length;i+=2)g.lineTo(p[i],p[i+1])
  g.stroke()
  g.globalAlpha=1
 }
 function preview(){
  ctx.drawImage(background,0,0)
  ctx.drawImage(doc.canvas,0,0)
 }
 function repaint(){
  const g=doc.canvas.getContext('2d')
  g.clearRect(0,0,width,height)
  for(const item of doc.history)stamp(g,item)
  preview()
 }
 function show(a){
  active=a;doc=sceneLayer(a);width=doc.canvas.width;height=doc.canvas.height
  background=make(width,height)
  const bg=background.getContext('2d')
  bg.fillStyle='#234441';bg.fillRect(0,0,width,height)
  const real=a.group.children.find(m=>m.geometry?.attributes.matId)
  const mat=mats[real.geometry.attributes.matId.getX(0)]
  const tile=metadata.colorTiles[mat?.tex]
  if(tile){
   const [id,u,v,dx,dy]=tile,im=maps[id].image
   bg.drawImage(im,u*im.width,v*im.height,dx*im.width,dy*im.height,0,0,width,height)
  }
  eraser=false
  el.innerHTML=`<div class="inside"><h3>${a.record.label}　<span class="explain">拖动写字，完成后留在教室</span></h3>
  <canvas width="${width}" height="${height}" style="--ratio:${width/height}"></canvas>
  <div class="row"><div class="swatches">${palette.map((c,i)=>`<button data-color="${i}" aria-label="${['白','黄','红','蓝','绿'][i]}粉笔" style="background:${c}"></button>`).join('')}</div>
  <div class="group"><button id="undoWrite" class="chip">撤销</button><button id="rub" class="chip">板擦</button><button id="clearAll" class="chip">擦净</button><button id="recover" class="chip">原板书</button></div>
  <button id="closeSlate" class="primary">完成</button></div></div>`
  live=el.querySelector('canvas');ctx=live.getContext('2d')
  const holder=doc.canvas.getContext('2d')
  function choose(){
   for(const b of el.querySelectorAll('[data-color]'))b.classList.toggle('selected',!eraser&&ink===+b.dataset.color)
   byId('rub').classList.toggle('selected',eraser)
  }
  choose()
  for(const b of el.querySelectorAll('[data-color]'))b.onclick=()=>{ink=+b.dataset.color;eraser=false;choose()}
  byId('rub').onclick=()=>{eraser=!eraser;choose()}
  byId('undoWrite').onclick=()=>{doc.history.pop();repaint()}
  byId('clearAll').onclick=()=>{doc.history.push({color:'clear'});repaint()}
  byId('recover').onclick=()=>{doc.history.push({color:'original'});repaint()}
  byId('closeSlate').onclick=hide
  let pointer=null
  function write(e){
   if(pointer!==e.pointerId)return
   const b=live.getBoundingClientRect(),pts=doc.history.at(-1)
   for(const v of e.getCoalescedEvents?.()?.length?e.getCoalescedEvents():[e]){
    const x=clamp((v.clientX-b.x)/b.width)*width,y=clamp((v.clientY-b.y)/b.height)*height
    pts.positions.push(x,y);stamp(holder,pts,Math.max(0,pts.positions.length-4))
   }
   preview()
  }
  live.onpointerdown=e=>{
   if(pointer!==null)return
   live.setPointerCapture(e.pointerId);pointer=e.pointerId
   doc.history.push({color:eraser?'rub':palette[ink],thickness:(eraser?46:5.2)*clamp(width/1180,.72,1.5),positions:[]})
   write(e)
  }
  live.onpointermove=write
  live.onpointerup=live.onpointercancel=live.onlostpointercapture=e=>{if(pointer===e.pointerId)pointer=null}
  el.hidden=false;preview()
 }
 function hide(){
  if(!active)return
  doc.tex.needsUpdate=true;doc.layer.visible=doc.history.length>0
  el.hidden=true;el.replaceChildren();active=null
 }
 function reset(){
  hide()
  for(const [a,d] of sheets){
   a.group.remove(d.layer);d.layer.geometry.dispose();d.layer.material.dispose();d.tex.dispose()
  }
  sheets.clear()
 }
 return {show,hide,reset,get active(){return active}}
}

