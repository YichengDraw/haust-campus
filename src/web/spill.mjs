// Surface receiver for the three-dimensional particle solver. SI units.
// A pressure-gradient update on staggered face fluxes with semi-implicit
// laminar drag tends to q = -g h³ grad(H) / (3 nu) at low Reynolds number.
// Inertial transport, a weak capillary head and small surface asperities
// allow the wet front to spread, dissipate momentum and leave a static film.
// Local flat floors only. Four recent impact neighbourhoods share an atlas.
const S=128,M=S*S,step=.014,inv=1/step,area=step*step,extent=S*step,g=9.80665
const {min,max,abs,floor,round,hypot,sqrt}=Math
const clamp=(x,a,b)=>min(max(x,a),b)
const field=()=>new Float64Array(M)
const index=(a,x,y)=>[(x-a.x)*inv+63.5,(y-a.y)*inv+63.5]
function patch(x,y,z,time){
 const h=field(),qx=field(),qy=field(),head=field(),frac=field(),bed=field()
 for(let i=0;i<M;i++){
  const a=i%S,b=i>>7
  bed[i]=(.053*Math.sin(a*.412+b*.51)+.028*Math.cos(a*.137-b*.725)+.039*Math.sin(a*15.32+b*7.5))*.001
 }
 return {x,y,z,time,h,qx,qy,head,frac,bed,pixels:0,volume:0,inflow:0,vapor:0,energy:0,evap:0}
}
function inject(a,x,y,vol,u,v,w){
 const [cx,cy]=index(a,x,y)
 const ix=round(cx),iy=round(cy)
 const k=clamp(w*.075,.02,.49)
 // A compact Gaussian spreads the normal impact over a few grid cells.
 const sigma=1.28+min(1.62,.246*w)
 let sum=0
 const e=-.5/(sigma*sigma)
 for(let j=-4;j<=4;j++)for(let i=-4;i<=4;i++)sum+=Math.exp(((ix+i-cx)**2+(iy+j-cy)**2)*e)
 const coeff=vol/(area*sum)
 for(let j=-4;j<=4;j++)for(let i=-4;i<=4;i++){
  const p=(iy+j)*S+ix+i
  const dx=ix+i-cx,dy=iy+j-cy
  const dh=coeff*Math.exp((dx*dx+dy*dy)*e)
  a.h[p]+=dh
  const f=k/sqrt(.51+dx*dx+dy*dy)
  a.qx[p]+=dh*(.38*u+dx*f)*.5;a.qx[p-1]+=dh*(.38*u+dx*f)*.5
  a.qy[p]+=dh*(.38*v+dy*f)*.5;a.qy[p-S]+=dh*(.38*v+dy*f)*.5
 }
 a.volume+=vol;a.inflow+=vol
}
function evolve(a,dt){
 const {h,qx,qy,head,frac,bed}=a
 const cap=.00000737/(area),ratio=dt/step
 for(let j=1;j<S-1;j++)for(let p=j*S+1;p<j*S+S-1;p++){
  head[p]=h[p]+bed[p]-cap*(h[p+S]+h[p-S]+h[p-1]+h[p+1]-4*h[p])
 }
 function flux(q,p,o){
  const ht=max(0,max(h[p]+bed[p],h[o]+bed[o])-max(bed[p],bed[o])-.00014)
  if(ht<1e-7)return 0
  const mob=min(.02,ht)
  const drift=-g*mob*ratio*(head[o]-head[p])
  const f=(.997*q+drift)/(1+dt*(.000003+.013*abs(q))/(mob*mob))
  return clamp(f,-mob*.68,mob*.68)
 }
 // Face-sharing volumes and a donor limiter preserve mass and positivity.
 for(let j=1;j<S-1;j++)for(let i=1,p=j*S+1;i<S-1;i++,p++){
  if(i<S-2)qx[p]=flux(qx[p],p,p+1)
  if(j<S-2)qy[p]=flux(qy[p],p,p+S)
  const q=ratio*(max(qx[p],0)+max(qy[p],0)-min(qx[p-1],0)-min(qy[p-S],0))
  frac[p]=q>h[p]?h[p]/q:1
 }
 let mass=0,pixels=0,energy=0,lost=0
 for(let j=1;j<S-1;j++)for(let i=1,p=j*S+1;i<S-1;i++,p++){
  qx[p]*=qx[p]>0?frac[p]:frac[p+1]
  qy[p]*=qy[p]>0?frac[p]:frac[p+S]
  let wet=max(0,h[p]+(qx[p-1]+qy[p-S]-qx[p]-qy[p])*ratio)
  const evap=min(wet,a.evap*dt);lost+=evap
  h[p]=wet-=evap
  mass+=wet
  if(wet>1e-5){pixels++;energy+=abs(qx[p])+abs(qy[p])}
 }
 a.volume=mass*area;a.pixels=pixels;a.vapor+=lost*area;a.energy=energy
}
export function filmSolver(){
 const all=[]
 let time=0,left=0,revision=0,sent=0,archived=0,evaporated=0
 function select(x,y,z){
  let a=all.find(b=>abs(b.z-z)<.012&&abs(b.x-x)<.776&&abs(b.y-y)<.776)
  if(!a){
   a=patch(x,y,z,time)
   if(all.length<4)all.push(a)
   else{
    let slot=0
    for(let i=1;i<all.length;i++)if(all[i].time<all[slot].time)slot=i
    const old=all[slot]
    archived+=old.volume;evaporated+=old.vapor;all[slot]=a
   }
  }
  a.time=time
  return a
 }
 function impact(data,origin,z,volume){
  // Particles are local to a translating, world-axis-aligned cup domain.
  for(let i=0;i<data.length;i+=6){
   const vz=data[i+5],drop=max(0,data[i+2]+origin.z-z)
   const ballistic=drop>.007?(vz+sqrt(vz*vz+2*g*drop))/g:0
   const x=data[i]+origin.x+data[i+3]*ballistic,y=data[i+1]+origin.y+data[i+4]*ballistic
   const a=select(x,y,z)
   inject(a,x,y,volume,data[i+3],data[i+4],max(0,g*ballistic-vz))
   sent+=volume
  }
  revision++
 }
 function advance(dt,temp,rh,speed){
  if(!dt||!all.length)return false
  time+=dt;left+=min(.105,dt)
  if(left<1/95)return false
  const n=min(10,floor(left*95))
  left-=n/95
  let change=false
  for(const a of all){
   if(a.volume<1e-11)continue
   a.evap=(.045+.0016*max(0,temp)+.015*min(speed,12))*(1-rh/100)/3600000
   if(time-a.time>3&&a.energy<4e-5){
    if(time-a.last<.42)continue
    const period=min(time-a.last,.5)
    a.evap*=period*95
    evolve(a,1/95)
   }else for(let i=0;i<n;i++)evolve(a,1/95)
   a.last=time;change=true
  }
  if(change)revision++
  return change
 }
 function totals(){
  const deposited=all.reduce((s,a)=>s+a.volume,0),vapor=all.reduce((s,a)=>s+a.vapor,evaporated)
  return {delivered:sent*1e6,retained:deposited*1e6,archived:archived*1e6,evaporated:vapor*1e6,
   residual:(sent-archived-deposited-vapor)*1e6,area:all.reduce((s,a)=>s+a.pixels*area,0),patches:all.length}
 }
 function reset(){all.length=0;left=time=sent=archived=evaporated=0;revision++}
 return {advance,impact,reset,totals,all,get revision(){return revision}}
}
export function floorFilm(T,hydro,u){
 const f=filmSolver()
 hydro.film=f
 const data=new Uint16Array(256*512*4)
 const texture=new T.DataTexture(data,256,512,T.RGBAFormat,T.HalfFloatType)
 texture.magFilter=texture.minFilter=T.LinearFilter
 texture.generateMipmaps=false;texture.name='Water · campus and local spills'
 const half=T.DataUtils.toHalfFloat
 const loc=u.wetPatch.value
 let outdoor=-1,rev=-1
 function pack(a,k){
  loc[4*k]=a.x;loc[4*k+1]=a.y;loc[4*k+2]=a.z;loc[4*k+3]=1/extent
  const h=a.h,x0=(k%2)*S,y0=256+(k>>1)*S
  for(let j=1;j<S-1;j++)for(let i=1,p=j*S+1;i<S-1;i++,p++){
   const k=4*((y0+j)*256+x0+i)
   data[k]=half(h[p])
   data[k+1]=half((h[p-1]-h[p+1])*.5*inv)
   data[k+2]=half((h[p-S]-h[p+S])*.5*inv)
   data[k+3]=half(min(1,(abs(a.qx[p])+abs(a.qy[p]))/max(.0001,h[p])))
  }
 }
 function step(dt,state,speed){
  f.advance(dt,state.temp,state.rh,speed)
  if(outdoor!==hydro.texture.version){
   outdoor=hydro.texture.version
   data.set(hydro.texture.image.data)
   texture.needsUpdate=true
  }
  if(rev!==f.revision){
   rev=f.revision
   u.wetCount.value=f.all.length
   f.all.forEach(pack);texture.needsUpdate=true
  }
 }
 u.waterMap.value=texture
 return step
}

