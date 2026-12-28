// Local axes are +X into the room, +/-Y along the rail, -Z hanging down.
// A strip unfolds by releasing its actual pleated arc length. The damped
// coarse lattice carries the lateral motion; the fine authored folds remain.
import {Vector3,Quaternion,Box3,Sphere,DynamicDrawUsage} from 'three';

const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const sat=v=>clamp(v,0,1);
const WALL_X=-.052; // wall side of the fabric, clear of the projecting sill
const WAVES=7;

// Static furniture on the inside of the window. Project each occupied box
// onto the curtain's local axes once. No per-frame physics-world queries.
function nearbyBoxes(meta,r,inverse,origin) {
  const boxes=[];
  if (!meta?.shapes) return boxes;
  const d=new Vector3(), p=new Vector3(), q=new Quaternion();
  for (const [kind,ai,xyz,rot,size,,zone] of meta.shapes) {
    if (zone!==r.zone || ai>=0 || kind!=='b') continue;
    p.fromArray(xyz).sub(origin).applyQuaternion(inverse);
    if (Math.abs(p.x)>.46+Math.max(...size)) continue;
    q.copy(inverse).multiply(new Quaternion(...rot));
    let x=0,y=0,z=0;
    for (let j=0;j<3;j++) {
      d.set(0,0,0).setComponent(j,size[j]/2).applyQuaternion(q);
      x+=Math.abs(d.x);
      y+=Math.abs(d.y);
      z+=Math.abs(d.z);
    }
    if (p.x-x>.31 || p.x+x<0 || p.y*r.side+y<-.03 ||
        p.y*r.side-y>r.span+.045 || p.z-z>0 || p.z+z< -r.height-.05) continue;
    boxes.push({x:Math.max(WALL_X,p.x-x-.01),y:p.y,w:y+.028,z:p.z,h:z+.009});
  }
  return boxes;
}

export function setupCurtain(group,r,metadata) {
  const {side,span,height,gathered,nu,nv}=r;
  const cols=nu+1,rows=nv+1,count=cols*rows;
  const parts=[];
  group.traverse(m=>{
    if(!m.isMesh) return;
    const g=m.geometry, pos=g.attributes.position;
    const normal=g.attributes.normal;
    pos.setUsage(DynamicDrawUsage);
    // Raycasting must also see the extended leading edge when drawn closed.
    g.boundingBox=new Box3(new Vector3(-.065,side>0?-.04:-span-.05,-height-.08),
                           new Vector3(.36,side>0?span+.05:.04,.09));
    g.boundingSphere=g.boundingBox.getBoundingSphere(new Sphere());
    parts.push({pos,normal,uv:g.attributes.uv,rest:pos.array.slice()});
  });
  const sheet=parts.find(p=>p.pos.count===count);
  if(!sheet) throw Error('Curtain grid missing for '+r.id);
  const details=parts.filter(p=>p!==sheet);
  const {pos,normal,uv}=sheet;
  const originalNormals=normal?.array.slice();
  normal?.setUsage(DynamicDrawUsage);
  const normalScale=normal?.normalized?32767:1;

  // UVs survive vertex reordering and quantization in the web exporter.
  const map=new Uint32Array(count);
  const base=new Float32Array(3*count);
  for(let k=0;k<count;k++) {
    const i=Math.round(uv.getX(k)*nu/1.4), j=Math.round((1-uv.getY(k))*nv/5);
    const idx=j*cols+i;
    map[idx]=3*k;
    base[idx*3]=pos.getX(k);
    base[idx*3+1]=pos.getY(k);
    base[idx*3+2]=pos.getZ(k);
  }
  const out=base.slice();
  const arc=new Float32Array(count), extra=new Float32Array(count);
  const reach=new Float32Array(rows), vertical=new Float32Array(count);
  for(let j=0;j<rows;j++) {
    let slack=0;
    for (let i=0;i<cols;i++) {
      const k=j*cols+i, n=3*k;
      if(i) {
        const dx=base[n]-base[n-3], dy=side*(base[n+1]-base[n-2]);
        arc[k]=Math.hypot(dx,dy);
        extra[k]=Math.max(0,arc[k]-dy);
        slack+=extra[k];
      }
      if(j) {
        const u=n-3*cols;
        vertical[k]=(base[n]-base[u])**2+(base[n+1]-base[u+1])**2+(base[n+2]-base[u+2])**2;
      }
    }
    reach[j]=sat((span-side*base[3*(j*cols+nu)+1])/slack);
  }
  // The rings translate rigidly along the fixed rod. Edge welting follows
  // the nearest seam knot without changing the cross section of the cord.
  for (const part of details) {
    const indices=part.indices=new Int32Array(part.pos.count);
    for(let i=0;i<indices.length;i++) {
      const n=i*3, x=part.rest[n],y=part.rest[n+1],z=part.rest[n+2];
      if(z>.0027) {
        indices[i]=-1-clamp(Math.round(7*y*side/gathered-.45),0,6);
        continue;
      }
      let dist=Infinity,best=0;
      function check(k) {
        const d=(base[k]-x)**2+(base[k+1]-y)**2+(base[k+2]-z)**2;
        if (d<dist) {dist=d;best=k;}
      }
      for(let j=0;j<rows;j++) check((j*cols+nu)*3);
      if(z<-.85*height)for(let l=0;l<cols;l++) check((nv*cols+l)*3);
      indices[i]=best;
    }
  }
  const origin=new Vector3(...r.p), inv=new Quaternion(...r.q).invert();
  const observer=new Vector3();
  const boxes=nearbyBoxes(metadata,r,inv,origin);
  const spread=new Float32Array(rows), speed=new Float32Array(rows);
  const wave=new Float32Array(rows*WAVES), velocity=new Float32Array(rows*WAVES);
  const phase=origin.x*.41+origin.y*.73+origin.z*.67;
  const pressure=(r.inner?.58:1)*((side===1)!==!!r.inner?1:.73);
  let last=0,sleeping=true,atRest=true;

  function reset() {
    wave.fill(0);velocity.fill(0);speed.fill(0);spread.fill(0);
    last=0;sleeping=true;
    if(atRest) return;
    for(const p of parts) {
      p.pos.array.set(p.rest);
      p.pos.needsUpdate=true;
    }
    if(normal){normal.array.set(originalNormals);normal.needsUpdate=true;}
    atRest=true;
  }

  // A moving rail draws the heading first. Lower rows follow with greater
  // inertia. Adjacent columns transmit ripples; the upper row stays pinned.
  function integrate(h,draw,wind,t) {
    spread[0]=draw;
    let residual=0;
    for(let j=1;j<rows;j++) {
      const v=j/nv, f=35-19*v;
      speed[j]+=(f*f*(draw-spread[j])-1.58*f*speed[j])*h;
      const limit=.075*height;
      spread[j]=sat(clamp(spread[j]+speed[j]*h,spread[j-1]-limit,spread[j-1]+limit));
      residual=Math.max(residual,Math.abs(draw-spread[j]),Math.abs(speed[j])*.03);
      for(let i=0;i<WAVES;i++) {
        const k=j*WAVES+i;
        const neighbor=wave[i?k-1:k]+wave[i===WAVES-1?k:k+1]+wave[k-WAVES]+wave[j===nv?k:k+WAVES]-4*wave[k];
        const u=i/(WAVES-1), strain=v*(.54+.46*spread[j])*(.47+.53*u);
        const gust=wind*(.68+.31*Math.sin(t*3.05+phase-3.2*v+2*u)
                           +.18*Math.sin(t*5.37-1.61*phase-4.8*v+4.2*u));
        const pull=.189*gust*strain + speed[j]*.008*strain;
        velocity[k]+=h*((pull-wave[k])*(48+16*(1-v))+44*neighbor-6.1*velocity[k]);
        residual=Math.max(residual,Math.abs(wave[k]),Math.abs(velocity[k])*.10);
      }
    }
    for(let k=WAVES;k<wave.length;k++) wave[k]+=h*velocity[k];
    return residual;
  }

  function writeGrid(near) {
    for(let j=0;j<rows;j++) {
      const first=j*cols, release=spread[j]*reach[j];
      // Assign a fraction of each horizontal segment's unused length to
      // rail travel. Solve its depth with the original segment as hypotenuse.
      let dx=0, dy=0,average=0;
      for(let i=0;i<cols;i++) {
        const k=first+i,n=3*k;
        if(i) {
          const slack=extra[k]*(1-release);
          dx+=Math.sign(base[n]-base[n-3])*Math.sqrt(slack*(2*arc[k]-slack));
          dy+=extra[k]*release;
        }
        out[n]=base[3*first]+dx;
        out[n+1]=base[n+1]+side*dy;
        average+=out[n]-base[n];
      }
      average/=cols;
      for(let i=0;i<cols;i++) {
        const k=first+i,n=3*k, u=i/nu;
        const band=u*(WAVES-1), l=Math.min(WAVES-2,Math.floor(band)), index=j*WAVES+l;
        const billow=wave[index]+(wave[index+1]-wave[index])*(band-l);
        const y=out[n+1], z=base[n+2]+(j?out[n-cols*3+2]-base[n-cols*3+2]:0);
        // Offset the two overlapping centre hems so they cannot z-fight.
        const seam=side*.011*spread[j]*sat(12*u-11);
        let x=out[n]-average+billow+seam;
        for (const b of boxes) {
          if(x>b.x && Math.abs(z-b.z)<b.h && Math.abs(y-b.y)<b.w) x=b.x;
        }
        if(near && j) {
          const d=(observer.y-y)**2+Math.max(0,z-observer.z+.04,observer.z-z-1.37)**2;
          if(d<.225**2) x=Math.min(x,observer.x-Math.sqrt(.225**2-d));
        }
        out[n]=Math.max(WALL_X,x);
        if(j) {
          const prior=n-cols*3, horizontal=(out[n]-out[prior])**2+(y-out[prior+1])**2;
          out[n+2]=out[prior+2]-Math.sqrt(Math.max(vertical[k]*.76,vertical[k]-horizontal));
        }
        const r=map[k];
        pos.array[r]=out[n];pos.array[r+1]=out[n+1];pos.array[r+2]=out[n+2];
      }
    }
    pos.needsUpdate=true;
    // Use finite differences on the original grid, preserving the sign of
    // the two face windings and the exporter's normalized signed-short normals.
    if(normal) {
      const arr=normal.array;
      for(let j=0;j<rows;j++)for(let i=0;i<cols;i++) {
        const k=j*cols+i,n=3*k;
        const a=i?n-3:n,b=i===nu?n:n+3,c=j?n-cols*3:n,d=j===nv?n:n+cols*3;
        const x=out[b]-out[a],y=out[b+1]-out[a+1],z=out[b+2]-out[a+2];
        const X=out[d]-out[c],Y=out[d+1]-out[c+1],Z=out[d+2]-out[c+2];
        const nx=y*Z-z*Y, ny=z*X-x*Z, nz=x*Y-y*X;
        const scale=-side*normalScale/Math.sqrt(nx*nx+ny*ny+nz*nz+1e-16);
        const r=map[k];
        arr[r]=nx*scale;arr[r+1]=ny*scale;arr[r+2]=nz*scale;
      }
      normal.needsUpdate=true;
    }
    for(const part of details) {
      const arr=part.pos.array, rest=part.rest;
      for(let j=0;j<part.indices.length;j++) {
        const i=j*3,k=part.indices[j];
        if(k<0) {
          const f=(-k-1+.45)/7*nu, n=Math.floor(f), u=f-n;
          const a=n*3+1,b=a+3;
          arr[i+1]=rest[i+1]+(out[a]-base[a])*(1-u)+(out[b]-base[b])*u;
        } else {
          arr[i]=rest[i]+out[k]-base[k];
          arr[i+1]=rest[i+1]+out[k+1]-base[k+1];
          arr[i+2]=rest[i+2]+out[k+2]-base[k+2];
        }
      }
      part.pos.needsUpdate=true;
    }
  }

  function update(dt,openness,wind=0,openWindow=0,time=0,eye=null) {
    const draw=1-sat(openness);
    const dist2=eye?origin.distanceToSquared(eye):0;
    const breeze=dist2>19**2?0:sat(wind)*sat(openWindow)*pressure;
    let near=false;
    if(eye && dist2<8) {
      observer.copy(eye).sub(origin).applyQuaternion(inv);
      const lateral=observer.y*side;
      near=observer.x>=0 && observer.x<.55 && lateral>-.24 &&
        lateral<span+.24 && observer.z> -height-.25 && observer.z<1.5;
    }
    if(sleeping && last===draw && breeze<.0001 && !near) return false;
    last=draw;
    const duration=Math.min(.10,Math.max(dt,.001)), ticks=Math.ceil(duration*120);
    let residual=0;
    for(let i=0;i<ticks;i++) residual=integrate(duration/ticks,draw,breeze,time-duration*(1-(i+1)/ticks));
    sleeping=residual<.0001 && !near && breeze<.0001;
    if(sleeping && draw===0) {reset();return true;}
    if(sleeping) {
      spread.fill(draw);speed.fill(0);
      wave.fill(0);velocity.fill(0);
    }
    writeGrid(near);
    atRest=false;
    return true;
  }
  update.reset=reset;
  return update;
}
