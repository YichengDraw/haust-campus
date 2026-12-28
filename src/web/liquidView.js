// Screen-space water from the same particles as the tap, basin and cup solve.
// Only the visible particle rectangle is shaded at the higher sample rate.
import sky from './sky.glsl'
import points from './liquidPoints.glsl'
import narrow from './liquidFilter.glsl'
import optical from './liquidSurface.glsl'

const flat='void main(){gl_Position=vec4(position.xy,0.,1.);}'
const copy=`
 uniform sampler2D background,water;
 uniform vec4 screen,crop;
 out vec4 outColor;
 void main(){
   vec2 uv=gl_FragCoord.xy/screen.xy;
   vec3 scene=texture(background,uv).rgb;
   vec2 p=(gl_FragCoord.xy-crop.xy)/crop.zw;
   vec4 liquid=vec4(0.);
   if(all(greaterThanEqual(p,vec2(0.)))&&all(lessThanEqual(p,vec2(1.))))liquid=texture(water,p);
   outColor=vec4(scene*(1.-liquid.a)+liquid.rgb,1.);
 }`

export function createLiquidView({THREE:T,renderer,scene,camera,style,metadata={}}){
 const v3=()=>new T.Vector3(),v4=()=>new T.Vector4()
 const size=new T.Vector2(),oldColor=new T.Color()
 const u={...style.u}
 const put=(k,value)=>{u[k]={value};return value}
 const screen=put('screen',v4()),crop=put('crop',v4())
 const basis=put('toWorld',new T.Matrix3())
 const upCam=put('upCam',v3())
 const taps=new Map((metadata.entities||[]).filter(e=>e.water&&e.bowl).map(e=>{
   const k=e.water==='art'||e.water==='lab'?1:e.water==='basin'?.64:0
   const z=e.p[2]+v3().fromArray(e.bowl).applyQuaternion(new T.Quaternion(...e.q)).z
   return [e.id,{k,z,r:e.radius}]
 }))
 const direction=put('direction',new T.Vector2())
 const bulbs=put('bulbs',Array.from({length:4},v4))
 const glazing=put('glazing',Array.from({length:3},v4))
 const windows=metadata.entities?.filter(r=>r.role==='window')||[]
 const bulbColors=put('bulbColors',Array.from({length:4},v3))
 for(const k of ['background','backgroundZ','front','thick','raw','water'])put(k,null)
 for(const k of ['focal','raster','reach','indoor','waterQuality'])put(k,1)
 const nearest=T.NearestFilter,linear=T.LinearFilter,half=T.HalfFloatType
 const hasFloat=renderer.extensions.has('EXT_color_buffer_float')
 const shader=(vs,fs,params={})=>new T.ShaderMaterial({
   vertexShader:vs,fragmentShader:fs,glslVersion:T.GLSL3,uniforms:u,
   depthWrite:false,depthTest:false,toneMapped:false,blending:T.NoBlending,...params})
 const vertex='#define VERTEX_PASS\n'+points
 const depthPass=shader(vertex,points,{depthTest:true,depthWrite:true})
 const sumPass=shader(vertex,'#define THICKNESS\n'+points,{
   transparent:true,blending:T.CustomBlending,blendEquation:T.AddEquation,blendSrc:T.OneFactor,blendDst:T.OneFactor})
 const filterPass=shader(flat,narrow),surfacePass=shader(flat,sky+optical),copyPass=shader(flat,copy)
 const graph=new T.Scene(),quad=new T.PlaneGeometry(2,2),blit=new T.Mesh(quad,copyPass)
 blit.frustumCulled=false;graph.add(blit)
 const cloud=new T.Mesh(undefined,depthPass);cloud.frustumCulled=false;graph.add(cloud)
 const stats={particles:0,width:0,height:0,passes:0,cpu:0}
 let capacity=0,pointsAttr,velocityAttr
 let base,front,thick,scratch,filtered,result
 let prepared=false,smallFrames=0,priorQuality=-1
 function grow(n){
   if(n<=capacity)return
   capacity=2**Math.ceil(Math.log2(Math.max(n,1024)))
   const geo=new T.InstancedBufferGeometry()
   geo.setIndex(quad.index.clone());geo.setAttribute('position',quad.attributes.position.clone())
   pointsAttr=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4).setUsage(T.DynamicDrawUsage)
   velocityAttr=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4).setUsage(T.DynamicDrawUsage)
   geo.setAttribute('iPoint',pointsAttr);geo.setAttribute('iVel',velocityAttr)
   cloud.geometry.dispose();cloud.geometry=geo
 }
 function buffers(w,h,bw,bh,quality){
   const samples=quality>0?Math.min(quality>1?4:2,renderer.capabilities.maxSamples):0
   if(!base || base.width!==w || base.height!==h || base.samples!==samples){
     base?.dispose()
     const depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType)
     depthTexture.minFilter=depthTexture.magFilter=nearest
     base=new T.WebGLRenderTarget(w,h,{depthTexture,samples,generateMipmaps:false,
       minFilter:linear,magFilter:linear,stencilBuffer:false})
     base.texture.name='liquid.opaque'
   }
   if(!front || front.width!==bw || front.height!==bh){
     for(const t of [front,thick,scratch,filtered,result])t?.dispose()
     const target=(name,type,depthBuffer=false,sample=nearest)=>{
       const t=new T.WebGLRenderTarget(bw,bh,{type,format:T.RGBAFormat,depthBuffer,
         stencilBuffer:false,minFilter:sample,magFilter:sample,generateMipmaps:false})
       t.texture.name='liquid.'+name
       return t
     }
     const real=hasFloat?T.FloatType:half
     front=target('front',real,true)
     thick=target('chord',half)
     scratch=target('scratch',real)
     filtered=target('smooth',real)
     result=target('color',T.UnsignedByteType,false,linear)
   }
 }
 function lighting(x,y,z){
   const indoors=y>=58.13 && y<66 && Math.abs(x)<37.92 ||
     y>=47.43 && y<55.39 && Math.abs(x)>12.55 && Math.abs(x)<38
   u.indoor.value=indoors?.91:.37
   const view=windows.filter(r=>r.p[2]-z<2.1&&r.p[2]-z>-.3)
   const dist=r=>(r.p[0]-x)**2+(r.p[1]-y)**2
   view.sort((a,b)=>dist(a)-dist(b))
   for(let i=0;i<3;i++){
     const pane=view[i]
     if(!pane||dist(pane)>48){glazing[i].w=0;continue}
     const p=pane.p
     glazing[i].set(p[0],p[1],p[2]-.45,.82)
   }
   const lights=[]
   for(const b of metadata.lights||[]){
     const [a,c,d]=b.p
     if(d<z+.1 || d-z>3.4)continue
     const distance=(a-x)**2+(c-y)**2+(d-z)**2
     if(distance>24)continue
     const id=parseInt(b.zone?.slice(5))
     let intensity=1
     if(id>=101 && id<=213 && u.lamps)intensity=u.lamps.value[id%100-1+(id>=200?13:0)]
     if(b.zone==='entrance')intensity=u.lodge?.value??1
     if(intensity>0)lights.push({b,distance,intensity})
   }
   lights.sort((a,b)=>a.distance-b.distance)
   for(let i=0;i<4;i++){
     const light=lights[i]
     if(!light){bulbs[i].w=0;continue}
     const {b,intensity}=light
     bulbs[i].set(...b.p,Math.min(.54,Math.max(.09,.48*Math.sqrt((b.size||.42)*(b.size_y||b.size||.25)))))
     bulbColors[i].fromArray(b.color||[1,1,1]).multiplyScalar(intensity*(u.roomGain?.value??1)).multiply(u.lampTint.value)
   }
 }
 function prepare(list,{quality=1}={}){
   const start=performance.now()
   prepared=false;stats.particles=stats.passes=stats.cpu=0
   let count=0
   for(const g of list)count+=g.count
   if(!count)return null
   grow(count+list.length)
   renderer.getDrawingBufferSize(size)
   const w=size.x,h=size.y
   camera.updateMatrixWorld()
   const m=camera.matrixWorldInverse.elements
   const focal=h*camera.projectionMatrix.elements[5]*.5
   const P=pointsAttr.array,V=velocityAttr.array
   let x0=w,y0=h,x1=0,y1=0,n=0,inlets=0,closest=1e6,cx=0,cy=0,cz=0
   for(const group of list){
     const r=group.radius,p=group.positions,v=group.velocities,bowl=taps.get(group.id),src=group.source?.isVector3?group.source.toArray():group.source
     let gap=Infinity,entry=0
     for(let j=0;j<=3*group.count;j+=3){
       const cap=j===3*group.count
       if(cap && !(gap<Math.max(.011,5.7*r)&&group.rate>0))break
       const x=cap?src[0]:p[j],y=cap?src[1]:p[j+1],z=cap?src[2]-.25*gap:p[j+2]
       if(!cap&&src&&v?.[j+2]<-.05){
         const dz=src[2]-z
         if(dz>0&&dz<gap&&(x-src[0])**2+(y-src[1])**2<.000125){gap=dz;entry=-v[j+2]}
       }
       const d=-(m[2]*x+m[6]*y+m[10]*z+m[14])
       if(d<camera.near || d>camera.far)continue
       const a=m[0]*x+m[4]*y+m[8]*z+m[12],b=m[1]*x+m[5]*y+m[9]*z+m[13]
       const factor=focal/d
       const sx=.5*w+a*factor,sy=.5*h+b*factor
       const pad=8*r*factor+5
       if(sx+pad<0||sy+pad<0||sx-pad>w||sy-pad>h)continue
       x0=Math.min(x0,sx-pad);y0=Math.min(y0,sy-pad)
       x1=Math.max(x1,sx+pad);y1=Math.max(y1,sy+pad)
       if(d<closest){closest=d;cx=x;cy=y;cz=z}
       P[4*n]=a;P[4*n+1]=b;P[4*n+2]=-d;P[4*n+3]=r
       if(cap){
         // Fluid enters at the boundary before the first advected particle.
         // Reconstruct just this short inlet segment from rate and entry speed.
         const width=Math.min(bowl?.r||.007,Math.sqrt(group.rate/(Math.PI*entry)))
         P[4*n+3]=width
         V[4*n]=-m[8]*entry;V[4*n+1]=-m[9]*entry;V[4*n+2]=-m[10]*entry
         V[4*n+3]=-2-Math.max(1.15,1.12*gap/width)
         n++;inlets++
         continue
       }
       const u=v?.[j]||0,t=v?.[j+1]||0,s=v?.[j+2]||0
       V[4*n]=m[0]*u+m[4]*t+m[8]*s
       V[4*n+1]=m[1]*u+m[5]*t+m[9]*s
       V[4*n+2]=m[2]*u+m[6]*t+m[10]*s
       const film=bowl?.k?bowl.k*Math.max(0,Math.min(1,(6-(z-bowl.z)/r)*.42))
          *Math.max(0,Math.min(1,1.46-Math.abs(s)*1.36)):0
       // A falling spill away from the core has less lateral support than a
       // packed stream. Its visual elongation also includes shutter travel.
       const speed2=u*u+t*t+s*s
       const spray=src?Math.min(1,Math.max(0,((x-src[0])**2+(y-src[1])**2-.00019)*3200)):0
       V[4*n+3]=film>.03?film:-spray*Math.min(1,Math.max(0,(speed2-.022)*7.5))
       n++
     }
   }
   if(!n)return null
   for(const a of [pointsAttr,velocityAttr]){
     a.clearUpdateRanges();a.addUpdateRange(0,n*a.itemSize);a.needsUpdate=true
   }
   cloud.geometry.instanceCount=n
   x0=Math.max(0,x0);y0=Math.max(0,y0);x1=Math.min(w,x1);y1=Math.min(h,y1)
   let cw=Math.min(w,Math.ceil((x1-x0+16)/128)*128)
   let ch=Math.min(h,Math.ceil((y1-y0+16)/128)*128)
   // Avoid reallocating the off-screen attachments as a few splashes
   // repeatedly cross the edge of an allocation bucket.
   if(quality===priorQuality && crop.z<=w && crop.w<=h){
     smallFrames=cw*ch<.56*crop.z*crop.w?smallFrames+1:0
     if(smallFrames<18){cw=Math.max(cw,crop.z);ch=Math.max(ch,crop.w)}
   }
   const x=Math.max(0,Math.min(w-cw,Math.floor((x0+x1-cw)*.5)))
   const y=Math.max(0,Math.min(h-ch,Math.floor((y0+y1-ch)*.5)))
   const hysteresis=quality===priorQuality && u.raster.value===2?1.12:1
   const scale=quality>0 && cw*ch<hysteresis*(quality>1?510000:186000)?2:1
   priorQuality=quality
   buffers(w,h,cw*scale,ch*scale,quality)
   screen.set(w,h,camera.near,camera.far);crop.set(x,y,cw,ch)
   basis.setFromMatrix4(camera.matrixWorld);upCam.set(m[8],m[9],m[10])
   u.focal.value=focal;u.raster.value=scale;u.waterQuality.value=quality
   u.background.value=base.texture;u.backgroundZ.value=base.depthTexture
   lighting(cx,cy,cz)
   Object.assign(stats,{particles:n-inlets,inlets,width:cw*scale,height:ch*scale,cpu:performance.now()-start})
   prepared=true
   return base
 }
 function draw(list,{seconds=0,quality=1,output=null}={}){
   if(!prepared)return
   const start=performance.now()
   renderer.getClearColor(oldColor)
   const alpha=renderer.getClearAlpha(),auto=renderer.autoClear
   renderer.autoClear=false;renderer.setClearColor(0,0)
   const pass=(mesh,material,target,clear=false)=>{
     mesh.material=material;material.uniformsNeedUpdate=true
     renderer.setRenderTarget(target)
     if(clear)renderer.clear()
     renderer.render(graph,camera)
     stats.passes++
   }
   try{
     cloud.visible=true;blit.visible=false
     u.front.value=null
     pass(cloud,depthPass,front,true)
     u.front.value=front.texture
     pass(cloud,sumPass,thick,true)
     cloud.visible=false;blit.visible=true
     u.thick.value=thick.texture;u.raw.value=front.texture
     const smooth=(s)=>{
       u.reach.value=s
       direction.set(1,0);pass(blit,filterPass,scratch)
       u.raw.value=scratch.texture
       direction.set(0,1);pass(blit,filterPass,filtered)
       u.raw.value=filtered.texture
     }
     smooth(.89)
     if(quality>0)smooth(.52)
     pass(blit,surfacePass,result)
     u.water.value=result.texture
     pass(blit,copyPass,output)
   }finally{
     renderer.setRenderTarget(null);renderer.setClearColor(oldColor,alpha);renderer.autoClear=auto
     stats.cpu+=performance.now()-start
     prepared=false
   }
 }
 // Optional. Run during the loading screen. Compile both output color
 // spaces without touching the player's canvas or allocating full targets.
 let pending
 function warmup(){
   if(pending)return pending
   grow(2048)
   const isolated=new T.Scene(),screenScene=new T.Scene()
   isolated.add(new T.Mesh(cloud.geometry,[depthPass,sumPass]),new T.Mesh(quad,[filterPass,surfacePass]))
   screenScene.add(new T.Mesh(quad,copyPass))
   const before=renderer.getRenderTarget(),one=new T.WebGLRenderTarget(1,1)
   const submit=scene=>renderer.compileAsync&&renderer.extensions.has('KHR_parallel_shader_compile')?renderer.compileAsync(scene,camera):renderer.compile(scene,camera)
   try{
     renderer.setRenderTarget(one)
     const off=submit(isolated)
     renderer.setRenderTarget(null)
     const on=submit(screenScene)
     pending=Promise.all([off,on]).then(()=>undefined)
   }finally{renderer.setRenderTarget(before);one.dispose()}
   return pending
 }
 function dispose(){
   for(const t of [base,front,thick,scratch,filtered,result])t?.dispose()
   for(const m of [depthPass,sumPass,filterPass,surfacePass,copyPass])m.dispose()
   cloud.geometry.dispose();quad.dispose()
 }
 return {prepare,draw,dispose,stats,warmup}
}
