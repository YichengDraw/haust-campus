// Air in a classroom. Cp = (p - p_ref)/(rho * U10^2/2). The exterior LES
// supplies one-sided pressure samples at four heights of each opening.
// A single room-pressure unknown balances mass fluxes on both facades.
// Sign convention: positive mass enters the room. Coordinates in SI.
const {abs,sqrt,exp,sin,cos,max,min,PI}=Math
const clamp=(a,x=0,y=1)=>min(y,max(x,a))
const coeff=.62, grav=9.80665, rho=T=>99550/(287.05*(273.15+T))
const sinc=d=>abs(d)<1e-7?1:sin(d)/d
const vec=n=>new Float64Array(n)
function profile(count,length,center,width){
 const v=vec(count),span=PI/length
 for(let i=0;i<count;i++){
  const k=i*span
  // Average over finite openings; Lanczos window suppresses spectral ringing.
  v[i]=(i===0?1:2)*cos(center*k)*sinc(width*.5*k)*sinc(i*PI/count)
 }
 return v
}
// Neumann boundary-value solution in a rectangular room. The two longitudinal
// walls have prescribed normal flux, while the floor, roof and side walls have
// zero penetration. The zero mode is the spatially uniform throughflow.
function series(a){
 const W=a.x1-a.x0,D=a.y1-a.y0,H=a.z1-a.z0
 const nx=min(32,max(12,Math.round(W*2.165))),nz=9
 const X=vec(nx),Z=vec(nz),ax=vec(nx),az=vec(nz)
 const sx=vec(nx),cx=vec(nx),sz=vec(nz),cz=vec(nz)
 const m=nx*nz,ka=vec(m),invK=vec(m),invDen=vec(m),atten=vec(m)
 const A=vec(m),B=vec(m)
 for(let i=0;i<nx;i++)ax[i]=PI*i/W
 for(let j=0;j<nz;j++)az[j]=PI*j/H
 for(let j=0,p=0;j<nz;j++)for(let i=0;i<nx;i++,p++){
  const k=sqrt(ax[i]**2+az[j]**2)
  ka[p]=k;invK[p]=k?1/k:0
  atten[p]=exp(-k*D)
  invDen[p]=k?1/(1-atten[p]*atten[p]):0
 }
 for(const o of a.ports){
  o.coz=o.fields.map(f=>profile(nz,H,f.z-a.z0,o.h/4))
  o.gap=-1
 }
 function recompute(dens){
  A.fill(0);B.fill(0)
  for(const o of a.ports){
   if(!o.fraction)continue
   if(o.gap!==o.fraction){
    o.gap=o.fraction
    const w=o.w*o.fraction
    const center=o.x+(o.door?0:o.slide*(w-o.w)*.5)
    o.cox=profile(nx,W,center-a.x0,w)
   }
   Z.fill(0)
   for(let j=0;j<4;j++){
    const q=-o.ny*o.fields[j].mass/(dens*W*H)
    for(let k=0;k<nz;k++)Z[k]+=q*o.coz[j][k]
   }
   const plane=o.ny<0?A:B
   for(let j=0,p=0;j<nz;j++)for(let i=0;i<nx;i++,p++)plane[p]+=o.cox[i]*Z[j]
  }
  a.zeroError=abs(A[0]-B[0])*W*H
  a.through=.5*(A[0]+B[0])
 }
 function velocity(x,y,z,out){
  if(a.dirty){recompute(a.density);a.dirty=false}
  x-=a.x0;y=clamp(y-a.y0,0,D);z=clamp(z-a.z0,0,H)
  for(let i=0;i<nx;i++){cx[i]=cos(x*ax[i]);sx[i]=ax[i]*sin(x*ax[i])}
  for(let j=0;j<nz;j++){cz[j]=cos(z*az[j]);sz[j]=az[j]*sin(z*az[j])}
  let vx=0,vy=a.through,vz=0
  for(let j=0,p=0;j<nz;j++){
   for(let i=0;i<nx;i++,p++){
    if(p===0)continue
    let ka0=ka[p]
    let l=exp(-ka0*y),r=exp(-ka0*(D-y)),cross=atten[p]
    // Scaled hyperbolic functions keep well conditioned under high orders.
    const common=(B[p]*(r+cross*l)-A[p]*(l+cross*r))*invDen[p]*invK[p]
    vx-=sx[i]*cz[j]*common;vz-=cx[i]*sz[j]*common
    vy+=cx[i]*cz[j]*(A[p]*(l-cross*r)+B[p]*(r-cross*l))*invDen[p]
   }
  }
  out.x=vx;out.y=vy;out.z=vz
 }
 return {velocity,recompute,A,B}
}
// Swirling fans are a local, recirculating streamfunction approximation.
// Diverging downwash and upward return share a common volume flux.
function fanVelocity(a,x,y,z,out){
 const H=a.z1-a.z0,h=clamp(z-a.z0,0,H)
 const lo=exp(-4.6*h),hi=exp(-5.8*(H-h))
 const shape=(1-lo)*(1-hi),ds=4.6*lo*(1-hi)-5.8*hi*(1-lo)
 for(const fan of a.fans){
  if(!(fan.speed>.007))continue
  const X=x-fan.p.x,Y=y-fan.p.y,F=fan.p.z-a.z0
  const d=F-h,s=.514+.112*d,p=(X*X+Y*Y)/(s*s)
  if(p>17)continue
  const u=.218*fan.speed*exp(-p-.134*d)
  const rad=.5*u*(ds+shape*(.134-.224*p/s))
  const swirl=.247*shape*u/s
  out.x+=X*rad-Y*swirl
  out.y+=Y*rad+X*swirl
  out.z-=u*(1-p)*shape
 }
}
export function airNetwork(meta,ids,pressure){
 const {n,ports}=meta.wind
 if(!ports?.length||!pressure)return null
 const stride=ports.length*4
 if(pressure.length!==stride*n*2)throw Error('Air pressure bank size does not match the geometry')
 const rooms=meta.rooms.map(r=>({id:r.id,x0:r.xmin,x1:r.xmax,y0:r.south?47.7:58.1,y1:r.south?55.4:65.9,z0:r.origin[2],z1:r.origin[2]+r.h,
   volume:r.w*r.d*r.h,fans:[],ports:[],strips:[],temperature:NaN,density:1.2,through:0,ach:0,dp:0,residual:0,wind:false,active:false,zeroError:0}))
 const byId=new Map(rooms.map(r=>[r.id,r]))
 const holes=new Map()
 for(let i=0;i<ports.length;i++){
  const info=ports[i],room=byId.get(info.room)
  const o={...info,actor:ids.get(info.id),fields:[],room}
  if(!o.actor||!room)throw Error('Aperture not found: '+info.id)
  for(let j=0;j<4;j++){
   const z=info.z+info.h*((j+.5)/4-.5)
   const f={index:i*4+j,z,port:o,cp:0,mass:0}
   o.fields.push(f);room.strips.push(f)
  }
  room.ports.push(o);holes.set(info.id,o)
 }
 for(const a of ids.values())if(a.record.kind==='fan')byId.get(a.record.id.slice(0,3))?.fans.push(a)
 for(const a of rooms)a.potential=series(a)
 const lookup=(x,y,z)=>{
  if(y<47.7||y>65.9||x< -37.8||x>37.8||z<.31||z>7.58)return null
  for(const a of rooms)if(x>=a.x0&&x<a.x1&&y>=a.y0&&y<a.y1&&z>=a.z0-.024&&z<=a.z1+.024)return a
  return null
 }
 function pressureForDirection(w,leaf){
  const base=Math.floor(w),i=(base%n)*stride,j=((base+1)%n)*stride
  const slot=n*stride,t=w-base
  for(const a of rooms)for(const f of a.strips){
   const q=f.index+i,r=f.index+j
   f.cp=(((1-t)*pressure[q]+t*pressure[r])*(1-leaf)+((1-t)*pressure[slot+q]+t*pressure[slot+r])*leaf)/2048
  }
 }
 let clock=0,prev=NaN,lastSpeed=-1
 function update(dt,temp,wind,force=false){
  clock+=dt
  if(clock<.072&&!force&&abs(lastSpeed-wind)<.55&&temp===prev)return
  const reset=(!Number.isFinite(prev)||abs(temp-prev)>7||dt===0)
  const elapsed=clock
  clock=0;lastSpeed=wind;prev=temp
  const outside=rho(temp),dynamic=.5*outside*wind*wind,so=Math.sqrt(2*outside)
  for(const a of rooms){
   const neutral=20.3+.235*(temp-20.3)
   if(reset||!Number.isFinite(a.temperature))a.temperature=neutral
   const ti=a.temperature
   const inside=a.density=rho(ti),si=Math.sqrt(2*inside)
   let low=Infinity,high=-Infinity,open=0
   for(const o of a.ports){
    const f=clamp(o.actor.value||0)
    const area=o.w*o.h
    o.fraction=o.door?sin(min(PI*.5,abs(o.actor.record.angle)*f)):f
    o.area=area*o.fraction
    o.flow=o.exchange=0
    if(o.area<1.e-6){o.fraction=0;for(const b of o.fields)b.mass=0;continue}
    open+=o.area
    for(const b of o.fields){
     const ext=b.head=dynamic*b.cp+(inside-outside)*grav*(b.z-a.z0)
     low=min(low,ext);high=max(high,ext)
    }
   }
   a.wind=open>0;a.active=a.wind||a.fans.some(q=>q.speed>.007)
   a.dirty=true
   let incoming=0,leaving=0
   a.pressure=a.dp=a.residual=a.zeroError=a.through=0
   if(open>0){
    a.dp=high-low
    for(let iter=0;iter<35&&high-low>2.e-10;iter++){
     const p=(high+low)*.5
     let f=0
     for(const b of a.strips){
      if(!b.port.fraction)continue
      const dp=b.head-p
      f+=b.port.area*(dp>0?so:-si)*sqrt(abs(dp))
     }
     if(f>0)low=p;else high=p
    }
    const p=a.pressure=(low+high)*.5
    for(const o of a.ports)if(o.fraction)for(const b of o.fields){
     const dp=b.head-p
     const rate=b.mass=coeff*o.area*.25*(dp>0?so:-si)*sqrt(abs(dp))
     o.flow+=rate/inside;o.exchange+=abs(rate)/inside
     if(rate>=0)incoming+=rate;else leaving-=rate
    }
   }
   a.residual=incoming-leaving
   a.inflow=incoming/inside;a.outflow=leaving/inside
   const ventilation=.5*(a.inflow+a.outflow)/a.volume
   a.ach=3600*ventilation;a.openArea=open
   // First-order thermal storage. Outdoor weather and indoor setpoint are
   // boundary conditions, not measurements of the actual building.
   const tau=1/1560
   const total=tau+ventilation
   a.temperature+=(1-exp(-elapsed*total))*((tau*neutral+ventilation*temp)/total-a.temperature)
  }
 }
 function sample(x,y,z,out){
  const a=lookup(x,y,z)
  if(!a)return false
  out.x=out.y=out.z=out.rms=0
  if(a.wind)a.potential.velocity(x,y,z,out)
  if(a.active&&a.fans.length)fanVelocity(a,x,y,z,out)
  out.rms=.121*sqrt(out.x*out.x+out.y*out.y+out.z*out.z)
  return true
 }
 return {rooms,byId,holes,update,sample,lookup,pressureForDirection}
}

