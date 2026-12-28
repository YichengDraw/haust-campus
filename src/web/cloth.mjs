/* XY ground, Z up. Thin fabric in air with distance, shear and long chord
 * constraints. Acceleration from local normal stress uses the relative wind
 * at each moving vertex, in m/s. The hoist edge has prescribed positions. */
const H=14,W=25,N=W*H,LX=2.121/(W-1),LZ=1.414/(H-1)
const {max,min,cos,sin,sqrt,abs}=Math
function weights(q){
 const x=q%1,j=q|0,u=1-x
 return [[max(0,j-1),-.5*u*u*x],[j,1-2.5*x*x+1.5*x*x*x],[j+1,x*(.5+2*x-1.5*x*x)],[j+2,-.5*x*x*u]]
}
export function clothGrid(fps=120){
 const pos=new Float32Array(N*3),prev=new Float32Array(N*3),e=[],T=1/fps
 const join=(i,j,l,gain)=>{e.push(i*3,j*3,l,gain,i%W===0?0:1,j%W===0?0:1)}
 let series=0
 function init(){
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
   const j=3*(y*W+x)
   pos[j]=x*LX*.972;pos[j+1]=.128*sin(.414*x+.12*y)*min(1,x*.19)
   pos[j+2]=-y*LZ-.13*x*LX+.029*sin(x*.61+.741*y)*x/(W-1)
  }
  prev.set(pos)
 }
 init()
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  const i=y*W+x
  if(x+1<W)join(i,i+1,LX,.996)
  if(y+1<H)join(i,i+W,LZ,.992)
  if(x+1<W&&y+1<H){join(i,i+W+1,Math.hypot(LX,LZ),.55);join(i+1,i+W,Math.hypot(LX,LZ),.55)}
  if(x+2<W)join(i,i+2,LX*2,.075)
  if(y+2<H)join(i,i+2*W,LZ*2,.052)
 }
 // Long, unilateral strain tethers along warp lines resist accumulated extension.
 const edges=new Float32Array(e)
 const warp=new Float32Array(W)
 for(let a=0;a<W;a++)warp[a]=a*LX*1.009

 function step(time,wx,wy,iterations=5,wz=0,density=1.213){
  const v=Math.hypot(wx,wy), dirX=v<1e-6?1:wx/v,dirY=wy/max(v,1e-6)
  const gustA=sin(time*2.96),gustB=sin(time*3.73+.78)
  const inv=1/T, damp=Math.exp(-T*(.499+.052*v))
  // Drag on a thin moving surface. A semi-implicit update bounds impulses in storm gusts.
  for(let y=0;y<H;y++)for(let x=1;x<W;x++){
   const j=3*(x+W*y),r=x===W-1?j:j+3,l=j-3,f=y===0?j:j-3*W,b=y===H-1?j:j+3*W
   const ax=pos[r]-pos[l],ay=pos[r+1]-pos[l+1],az=pos[r+2]-pos[l+2]
   const bx=pos[b]-pos[f],by=pos[b+1]-pos[f+1],bz=pos[b+2]-pos[f+2]
   let nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx
   const invN=1/sqrt(nx*nx+ny*ny+nz*nz+1e-16)
   nx*=invN;ny*=invN;nz*=invN
   const px=pos[j],py=pos[j+1],pz=pos[j+2]
   let vx=(px-prev[j])*inv*damp,vy=(py-prev[j+1])*inv*damp,vz=(pz-prev[j+2])*inv*damp
   const wake=v*.16*(.53*sin(time*7.48-x*.303+y*.109)-.41*sin(11.74*time-.639*x-.273*y)+.22*gustA+.15*gustB)
   const lift=v*(.084*cos(5.38*time-.257*x+.179*y)+.042*gustA)
   const rx=wx-dirY*wake-vx,ry=wy+dirX*wake-vy,rz=lift+wz-vz
   const vn=rx*nx+ry*ny+rz*nz,s=sqrt(rx*rx+ry*ry+rz*rz)
   const drag=T*.5*density/.115
   const force=drag*1.13*abs(vn),shear=drag*.067*s, share=shear/(1+shear)
   const normal=vn*(force/(1+force)-share)
   vx+=rx*share+nx*normal;vy+=ry*share+ny*normal;vz+=rz*share+nz*normal-9.80665*T
   prev[j]=px;prev[j+1]=py;prev[j+2]=pz
   pos[j]=px+vx*T;pos[j+1]=py+vy*T;pos[j+2]=pz+vz*T
  }
  for(let k=0;k<iterations;k++){
   const flip=(k+series)%2,d=flip?-6:6,end=flip?-6:edges.length
   for(let j=flip?edges.length-6:0;j!==end;j+=d){
    const a=edges[j]|0,b=edges[j+1]|0
    let dx=pos[b]-pos[a],dy=pos[b+1]-pos[a+1],dz=pos[b+2]-pos[a+2]
    const wa=edges[j+4],wb=edges[j+5]
    const l=sqrt(dx*dx+dy*dy+dz*dz+1e-16),q=edges[j+3]*(1-edges[j+2]/l)/max(1,wa+wb)
    dx*=q;dy*=q;dz*=q
    pos[a]+=dx*wa;pos[a+1]+=dy*wa;pos[a+2]+=dz*wa
    pos[b]-=dx*wb;pos[b+1]-=dy*wb;pos[b+2]-=dz*wb
   }
   for(let row=0;row<H;row++){
    let base=3*row*W
    for(let x=2;x<W;x++){
     const i=base+3*x,px=pos[i]-pos[base],py=pos[i+1]-pos[base+1],pz=pos[i+2]-pos[base+2]
     const l2=px*px+py*py+pz*pz
     if(l2>warp[x]*warp[x]){
      const mult=warp[x]/sqrt(l2)
      pos[i]=pos[base]+px*mult;pos[i+1]=pos[base+1]+py*mult;pos[i+2]=pos[base+2]+pz*mult
     }
    }
   }
   if(k===iterations-1)for(let y=0;y<H;y++)for(let x=1;x<W;x++){
    const j=3*(x+W*y),px=pos[j]+.054,py=pos[j+1],r2=px*px+py*py
    if(r2<.0036){const f=.06/sqrt(r2+1e-11);pos[j]=px*f-.054;pos[j+1]=py*f}
   }
  }
  series++
 }
 function sampler(uv){
  const n=uv.length/2,indices=new Int16Array(n*16),wts=new Float32Array(n*16)
  for(let i=0;i<n;i++){
   const u=weights(max(0,min(1,uv[i*2]))*(W-1)),v=weights(max(0,min(1,1-uv[i*2+1]))*(H-1))
   let idx=i*16
   for(const [y,t] of v)for(const [x,s] of u){
    indices[idx]=3*(min(W-1,x)+min(H-1,y)*W);wts[idx++]=s*t
   }
  }
  return function apply(output){
   for(let i=0;i<n;i++){
    let x=0,y=0,z=0
    for(let a=0;a<16;a++){const t=i*16+a,j=indices[t],w=wts[t];x+=pos[j]*w;y+=pos[j+1]*w;z+=pos[j+2]*w}
    output[i*3]=x;output[i*3+1]=y;output[i*3+2]=z
   }
  }
 }
 return {step,init,pos,prev,sampler,T,edges}
}
export function driveFlag(actor){
 const c=clothGrid(180),m=actor.group.children.find(m=>m.geometry.attributes.uv),g=m.geometry
 const sample=c.sampler(g.attributes.uv.array),baseYaw=2*Math.atan2(actor.q.z,actor.q.w)
 let phase=0,heading=baseYaw
 g.computeBoundingSphere();g.boundingSphere.center.set(0,0,-1);g.boundingSphere.radius=3.6
 m.userData.simFlag=true
 return function update(dt,sec,windVector,vertical=0,density=1.213){
  const speed=windVector.length(),angle=speed>.35?Math.atan2(windVector.y,windVector.x):heading
  const diff=Math.atan2(sin(angle-heading),cos(angle-heading));heading+=diff*(1-Math.exp(-dt*min(3.,.86+speed*.12)))
  // The hoist rings swivel about the mast. Simulate stress in the moving frame.
  actor.group.rotation.z=heading
  const residual=angle-heading
  phase+=min(dt,.065)
  while(phase>=c.T){c.step(sec-phase,speed*cos(residual),speed*sin(residual),speed>13?11:6,vertical,density);phase-=c.T}
  sample(g.attributes.position.array);g.attributes.position.needsUpdate=true;g.computeVertexNormals()
 }
}
