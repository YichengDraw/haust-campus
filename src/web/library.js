import * as T from 'three'
import {gunzipSync,strFromU8} from 'fflate'
import {MeshoptDecoder} from '../vendor/meshopt/meshopt_decoder.module.js'

const raf=()=>new Promise(requestAnimationFrame)
export const UP=new T.Vector3(0,0,1)
export const V=a=>new T.Vector3().fromArray(a)
export const Q=a=>new T.Quaternion().fromArray(a)
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x))
export const smooth=(x,y,h)=>x+(y-x)*(1-Math.exp(-h))
export const ease=x=>x*x*(3-2*x)
export const byId=id=>document.getElementById(id)
export function bytes(id) {
 const el=byId('bin-'+id)
 if(!el) throw Error('找不到场景数据 '+id)
 const s=el.textContent.trim()
 el.remove()
 if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s)
 const str=atob(s),out=new Uint8Array(str.length)
 for(let i=0;i<out.length;i++)out[i]=str.charCodeAt(i)
 return out
}
export function unpackScene(){
 const metadata=JSON.parse(strFromU8(gunzipSync(bytes('model'))))
 return {metadata,buffer:bytes('scene')}
}
export async function imageAsset(name) {
 const blob=new Blob([bytes(name)],{type:name.endsWith('.webp')?'image/webp':'image/jpeg'})
 if(globalThis.createImageBitmap)try{return await createImageBitmap(blob,{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'})}catch(e){}
 const url=URL.createObjectURL(blob),pic=new Image()
 pic.src=url;await pic.decode();URL.revokeObjectURL(url);return pic
}
export async function texture(name,mode,renderer){
 const im=await imageAsset(name)
 const t=new T.Texture(im);t.name=name;t.flipY=false
 if(mode==='map'){t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy())}
 if(mode==='lighting'){t.generateMipmaps=false;t.minFilter=T.LinearFilter}
 if(mode==='sky'){t.wrapS=T.RepeatWrapping;t.wrapT=T.ClampToEdgeWrapping}
 t.needsUpdate=true
 return t
}
export async function texturePack(meta,renderer,progress){
 const maps=[]
 const radiance=meta.transfer?['gi0.webp','gi1.webp','gi2.webp','gi3.webp']:['ambient.webp']
 const names=[...meta.atlases,...radiance]
 for(let j=0;j<names.length;j+=2){
  const list=await Promise.all(names.slice(j,j+2).map((n,k)=>texture(n,j+k<5?'map':'lighting',renderer)))
  for(const tx of list){renderer.initTexture(tx);maps.push(tx)}
  progress(maps.length/(names.length+2))
 }
 if(meta.probes){
  const probes=await texture('probes.jpg','probe',renderer)
  renderer.initTexture(probes);maps.probes=probes
 }
 // A single array sampler leaves four full RGB layers for diffuse transfer.
 const skies=await Promise.all(meta.sky.map(s=>imageAsset(s[0])))
 const {width:w,height:h}=skies[0],stride=w*h*4
 const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h
 const ctx=canvas.getContext('2d',{willReadFrequently:true,alpha:false})
 const stack=new Uint8Array(stride*skies.length)
 for(let i=0;i<skies.length;i++){
  ctx.drawImage(skies[i],0,0);stack.set(ctx.getImageData(0,0,w,h).data,i*stride);skies[i].close?.()
 }
 const sky=new T.DataArrayTexture(stack,w,h,skies.length)
 sky.wrapS=T.RepeatWrapping;sky.wrapT=T.ClampToEdgeWrapping
 sky.generateMipmaps=true;sky.magFilter=T.LinearFilter;sky.minFilter=T.LinearMipmapLinearFilter
 sky.needsUpdate=true;sky.name='时段天空'
 renderer.initTexture(sky);maps.sky=sky;progress(1)
 return maps
}
function linear(v){return v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4)}
export function materials(meta){
 const keys=Object.keys(meta.materials)
 const data=new Float32Array(keys.length*4*6)
 for(let i=0;i<keys.length;i++){
  const k=keys[i],m=meta.materials[k],off=24*i
  const rgb=[1,3,5].map(x=>linear(parseInt(m.color.slice(x,x+2),16)/255)*(m.gain??1))
  const col=meta.colorTiles[m.tex],bump=meta.normalTiles[m.normal]
  const fixture=k==='milky'?-1:k==='bulbWarm'?-2:k==='home_window'||k==='home_cobalt'?-3:k==='home_amber'?-4:k==='in_r_tube'||k==='in_r_louvre'||k==='bulb'?-5:k==='in_r_projection'?-6:k==='waxOld'||k==='concreteClass'?-7:k==='floorWood'?-8:0
  const type=m.leaf?2:m.glass?1:k.toLowerCase().includes('mirror')?3:0
  data.set([...rgb,m.alpha,
    m.rough,m.metal,m.emit,type,
    ...(col?col.slice(1):[0,0,0,0]),
    ...(bump?bump.slice(1):[0,0,0,0]),
    col?col[0]:-1,bump?m.nStrength??.7:0,bump?.[0]?m.roughGain??1:0,m.cutoff??(m.rgba?.011:0),
    fixture||m.clearcoat||0,m.translucent??0,m.spec??.45,m.ior??1.46],off)
 }
 const t=new T.DataTexture(data,6,keys.length,T.RGBAFormat,T.FloatType)
 t.needsUpdate=true;t.magFilter=t.minFilter=T.NearestFilter
 return t
}
function decode(buffer,rec){
 const {offset,length,split,nv,ni}=rec
 const data=gunzipSync(buffer.subarray(offset,offset+length))
 const vtx=new Uint8Array(nv*32)
 const I=nv>65535?Uint32Array:Uint16Array
 const f=new I(ni)
 MeshoptDecoder.decodeVertexBuffer(vtx,nv,32,data.subarray(0,split))
 MeshoptDecoder.decodeIndexBuffer(new Uint8Array(f.buffer),ni,f.BYTES_PER_ELEMENT,data.subarray(split))
 const si=new Int32Array(vtx.buffer),u16=new Uint16Array(vtx.buffer)
 const p=new Float32Array(nv*3),n=new Int16Array(nv*3),uv=new Float32Array(nv*2)
 const mat=new Uint16Array(nv),lm=new Uint16Array(nv*2),light=new Uint8Array(nv*3)
 for(let a=0,i=0,j=0,k=0;a<nv;a++,i+=8,j+=3,k+=2){
  p[j]=si[i]/8192;p[j+1]=si[i+1]/8192;p[j+2]=si[i+2]/8192
  uv[k]=si[i+3]/16384;uv[k+1]=si[i+4]/16384
  let x=vtx[i*4+20]/127.5-1,y=vtx[i*4+21]/127.5-1,z=1-Math.abs(x)-Math.abs(y)
  const b=Math.max(-z,0)
  x+=x>=0?-b:b;y+=y>=0?-b:b
  const inv=32767/Math.sqrt(x*x+y*y+z*z)
  n[j]=Math.round(x*inv);n[j+1]=Math.round(y*inv);n[j+2]=Math.round(z*inv)
  mat[a]=u16[i*2+11];lm[k]=u16[i*2+12];lm[k+1]=u16[i*2+13]
  light[j]=vtx[4*i+28];light[j+1]=vtx[4*i+29];light[j+2]=vtx[4*i+30]
 }
 const geom=new T.BufferGeometry()
 geom.setIndex(new T.BufferAttribute(f,1))
 geom.setAttribute('position',new T.BufferAttribute(p,3));geom.setAttribute('normal',new T.BufferAttribute(n,3,true))
 geom.setAttribute('uv',new T.BufferAttribute(uv,2));geom.setAttribute('matId',new T.BufferAttribute(mat,1))
 geom.setAttribute('lightUV',new T.BufferAttribute(lm,2,true));geom.setAttribute('illum',new T.BufferAttribute(light,3,true))
 geom.boundingBox=new T.Box3(V(rec.lo),V(rec.hi));geom.boundingSphere=geom.boundingBox.getBoundingSphere(new T.Sphere())
 return geom
}
export function concertina(actor,k){
 for(const mesh of actor.group.children){
  const g=mesh.geometry,pos=g.attributes.position
  if(!mesh.userData.slider){
   const r=actor.record,step=r.span/r.steps
   const ix=new Float32Array(pos.count*4)
   for(let j=0;j<pos.count;j++){
    const x=pos.getX(j),y=pos.getY(j),z=pos.getZ(j)
    ix[j*4]=x
    ix[j*4+2]=z
    ix[j*4+3]=x<r.span-.23&&Math.abs(Math.abs(z-.758)-.487)<.049&&Math.abs(y)>.131?Math.sign(z-.758):0
    ix[j*4+1]=x>r.span-.232?r.span:clamp(Math.round(x/step),0,r.steps)*step
   }
   mesh.userData.slider=ix
  }
  const ix=mesh.userData.slider
  const rise=Math.sqrt(.487**2+(actor.record.span/actor.record.steps)**2*(1-k*k))-.487
  for(let j=0;j<pos.count;j++){
   pos.setX(j,ix[j*4]+(k-1)*ix[j*4+1])
   pos.setZ(j,ix[j*4+2]+rise*ix[j*4+3])
  }
  pos.needsUpdate=true
  g.boundingBox=null;g.boundingSphere=null
  g.computeBoundingBox();g.computeBoundingSphere()
 }
}
const Z=UP
export function setPose(a,k){
 const g=a.group,r=a.record
 if(r.kind==='hinge')g.quaternion.copy(a.q).multiply(a.extra.setFromAxisAngle(a.axis,r.angle*k))
 else if(r.kind==='slide')g.position.copy(a.p).addScaledVector(a.movement,k)
 else if(r.kind==='foldgate')concertina(a,k)
 else if(r.kind==='screenRoll')g.scale.z=1-.971*k
 else if(r.kind==='flag')g.position.z=a.p.z-7.25*k
 a.value=k
}
function spawn(r,i){
 const g=new T.Group();g.name=r.id;g.position.fromArray(r.p);g.quaternion.fromArray(r.q);g.userData.index=i
 const value=r.kind==='foldgate'?(r.value??1):Number(!!r.open)
 const a={record:r,group:g,body:null,shapes:[],i,p:g.position.clone(),q:g.quaternion.clone(),value,initial:value,
   target:value,start:value,angle:0,on:r.on!==false,elapsed:0,duration:r.duration??.48,moving:false,
   extra:new T.Quaternion(),axis:r.axis?V(r.axis).normalize():Z,movement:r.delta?V(r.delta).applyQuaternion(g.quaternion):null}
 return a
}
export async function geometry(meta,data,scene,style,progress){
 const actors=meta.entities.map(spawn),chunks=[],trees=new Map(),objects=[]
 const groups=new Map(),q=new T.Quaternion(),mt=new T.Matrix4(),p=new T.Vector3(),sc=new T.Vector3()
 for(const a of actors)scene.add(a.group)
 const linkset=new Map()
 for(const a of actors)if(a.record.link){
  let l=linkset.get(a.record.link)
  if(!l)linkset.set(a.record.link,l=[])
  l.push(a)
 }
 const leafBuckets=new Map()
 for(const tree of meta.plants){
  const s=tree.far?60:24
  const key=tree.id+':'+Math.floor(tree.p[0]/s)+':'+Math.floor(tree.p[1]/s)
  if(!leafBuckets.has(key))leafBuckets.set(key,[])
  leafBuckets.get(key).push(tree)
 }
 let t=performance.now()
 function add(mesh,c,a,plant=null){
  const z=c.zone
  const isTree=plant!==null,kind=plant?.family
  const room=/^(room|shell)_([0-9]+)/.exec(z)
  const u=mesh.userData
  u.index=c.actor;u.zone=z;u.indoor=room&&room[1]==='room'
  u.room=room?Number(room[2]):0
  u.surface=plant?.far?4:isTree?kind==='willow'?2:1:a?.record.kind==='flag'?3:0
  u.planeTree=kind==='plane';u.label=c.zone;u.detail=c.detail;u.cutout=c.cutout;u.blend=c.blend
  mesh.name=a?.record.id??z;mesh.visible=true;mesh.matrixAutoUpdate=false
  mesh.castShadow=!c.blend;mesh.receiveShadow=true
  mesh.layers.enable(2);if(c.blend)mesh.layers.disable(2)
  if(a){
   a.group.add(mesh)
   if(a.record.kind==='screenRoll')u.projector=linkset.get(a.record.link)?.find(v=>v.record.kind==='toggle')
   u.actor=a
  }else scene.add(mesh)
  if(isTree){mesh.computeBoundingSphere();mesh.computeBoundingBox()}
  const box=(isTree?mesh.boundingBox:mesh.geometry.boundingBox)?.clone()
  u.bounds=box;u.center=box.getCenter(new T.Vector3())
  if(a)u.center.applyQuaternion(a.q).add(a.p)
  u.maxDist=isTree?plant.far?160:kind==='mondo'?26:kind==='peony'||kind==='rose'?38:104:
    c.detail?u.room?11:20:
    u.indoor?24:a?.record.role==='window'?54:a?.record.kind==='prop'?30:280
  u.extent=box.getSize(new T.Vector3()).length()*.5
  mesh.onBeforeRender=style.setObject
  chunks.push(mesh)
  if(!isTree)objects.push(mesh)
 }
 await MeshoptDecoder.ready
 let j=0,illumination=null,at=0
 if(meta.transfer){
  const count=meta.transfer.nv
  illumination=new Uint8Array(count*12)
  MeshoptDecoder.decodeVertexBuffer(illumination,count,12,gunzipSync(bytes('gi.bin')))
 }
 for(const c of meta.chunks){
  const g=decode(data,c)
  if(illumination){
   const b=new T.InterleavedBuffer(illumination.subarray(at,at+c.nv*12),12)
   for(let i=0;i<4;i++)g.setAttribute('bounce'+i,new T.InterleavedBufferAttribute(b,3,i*3,true))
   at+=c.nv*12
  }
  if(c.zone.startsWith('@')){
   const id=c.zone.slice(1)
   for(const bucket of leafBuckets.values())if(bucket[0].id===id){
    const mesh=new T.InstancedMesh(g,style.material(c),bucket.length)
    for(let i=0;i<bucket.length;i++){
     const b=bucket[i];mt.compose(p.fromArray(b.p),q.fromArray(b.q),sc.fromArray(b.scale));mesh.setMatrixAt(i,mt)
    }
    add(mesh,c,null,bucket[0])
   }
  }else add(new T.Mesh(g,style.material(c)),c,c.actor>=0?actors[c.actor]:null)
  j++
  if(performance.now()-t>44){progress(j/meta.chunks.length);await raf();t=performance.now()}
 }
 for(const a of actors)setPose(a,a.initial)
 scene.updateMatrixWorld(true)
 const rooms=meta.rooms.map(r=>({...r,x0:r.xmin,x1:r.xmax,y0:r.south?47.7:58.10,y1:r.south?55.4:65.9,z0:r.origin[2],z1:r.origin[2]+r.h}))
 const roomOf=v=>rooms.find(r=>v.x>=r.x0&&v.x<r.x1&&v.y>=r.y0&&v.y<=r.y1&&v.z>r.z0-.05&&v.z<=r.z1+.08)
 function visible(view,quality=1,all=false){
  const x=view.x,y=view.y,z=view.z,room=roomOf(view),id=room?Number(room.id):0
  for(const mesh of chunks){
   const u=mesh.userData
   if(all){mesh.visible=!u.blend&&!u.detail;continue}
   const a=u.actor,r=a?.record
   if(a&&r.kind==='prop'){
    mesh.visible=a.group.position.distanceToSquared(view)<(quality===0?19:40)**2
    continue
   }
   const dx=x-u.center.x,dy=y-u.center.y,dz=z-u.center.z
   const q=quality===0?.66:quality===2?1.33:1
   const far=u.maxDist*q+u.extent
   mesh.visible=(dx*dx+dy*dy+dz*dz<far*far)
   if(!mesh.visible)continue
   if(u.indoor&&id!==u.room){
    if(id&&(Math.abs(dz)>2.9||dx*dx+dy*dy>(quality===2?15:10)**2))mesh.visible=false
    if(!id&&u.detail&&Math.abs(dz)>3.38)mesh.visible=false
   }
  }
 }
 return {actors,objects,chunks,links:linkset,roomOf,visible,rooms}
}
