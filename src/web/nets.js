// Deform the original rope meshes in place. World coordinates are metres, Z up.
// Rigid posts, scoring planes and broad collision surfaces remain in the engine.
import * as THREE from 'three';

// The ropes consist of short tubes. Weld each set of coincident end rings into
// one simulation knot, while retaining the visual thickness of every strand.
function topology(group, origin) {
  const parts = [], nodes = [], buckets = new Map(), pairs = [], seen = new Set();
  const stride = 512, slab = stride * stride;
  const [cx, cy, cz] = origin;
  function weld(x, y, z) {
    const key = Math.floor((x-cx)*64) + stride*Math.floor((y-cy)*64) + slab*Math.floor((z-cz)*64);
    const bucket = buckets.get(key);
    if (bucket) for (const i of bucket) {
      const p = nodes[i];
      if ((x-p.x)**2 + (y-p.y)**2 + (z-p.z)**2 < .012**2) {
        p.sx += x; p.sy += y; p.sz += z; p.n++;
        return i;
      }
    }
    const i = nodes.length;
    nodes.push({x,y,z,sx:x,sy:y,sz:z,n:1});
    for (let dz=-1; dz<=1; dz++) for (let dy=-1; dy<=1; dy++) for (let dx=-1; dx<=1; dx++) {
      const k = key + dx + stride*dy + slab*dz;
      if (buckets.has(k)) buckets.get(k).push(i);
      else buckets.set(k,[i]);
    }
    return i;
  }
  function edge(i, j) {
    if (i === j) return;
    const key = Math.min(i,j)*65536 + Math.max(i,j);
    if (!seen.has(key)) { seen.add(key); pairs.push(3*i,3*j); }
  }
  group.traverse(child => {
    const g = child.geometry, pos = g?.attributes?.position;
    if (!child.isMesh || !pos) return;
    const rest = pos.array.slice();
    const index = g.index?.array;
    const maps = new Uint32Array(pos.count);
    for (let i=0; i<pos.count; i++) {
      maps[i] = weld(rest[i*3],rest[i*3+1],rest[i*3+2]);
    }
    for (let k=0; k<(index ? index.length : pos.count); k+=3) {
      const i = maps[index ? index[k] : k];
      const j = maps[index ? index[k+1] : k+1];
      const l = maps[index ? index[k+2] : k+2];
      edge(i,j); edge(j,l); edge(l,i);
    }
    for (let i=0;i<maps.length;i++) maps[i] *= 3;
    pos.setUsage(THREE.DynamicDrawUsage);
    if (!g.boundingSphere) g.computeBoundingSphere();
    g.boundingSphere.radius += .65;
    parts.push({pos,rest,maps});
  });
  const base = new Float32Array(3*nodes.length);
  for (const [i,p] of nodes.entries()) {
    base[3*i] = p.sx/p.n; base[3*i+1] = p.sy/p.n; base[3*i+2] = p.sz/p.n;
  }
  const links = new Uint32Array(pairs);
  const lengths = new Float32Array(links.length/2);
  for (let i=0;i<links.length;i+=2) {
    const a = links[i], b = links[i+1];
    lengths[i/2] = Math.hypot(base[a]-base[b],base[a+1]-base[b+1],base[a+2]-base[b+2]);
  }
  return {base,links,lengths,parts};
}

export function setupNet(group, record, target) {
  if (!target || (target.kind !== 'hoop' && target.kind !== 'goal')) return () => {};
  const hoop = target.kind === 'hoop';
  const {base,links,lengths,parts} = topology(group, target.p);
  const [cx,cy,cz] = target.p, [gx,gy] = target.normal;
  const w = target.width ? target.width/2+.04 : .23;
  const depth = target.depth || 1.25;
  const offset = new Float32Array(base.length), vel = new Float32Array(base.length);
  const free = new Uint8Array(base.length/3);
  for (let i=0; i<base.length; i+=3) {
    const x=base[i]-cx, y=base[i+1]-cy, z=base[i+2]-cz;
    const back = -gx*x-gy*y, side = Math.abs(gx*y-gy*x);
    const sideBar = side>w-.008 && (back > depth-.25*z-.022 || z>2.02);
    const topBar = z>2.022 && back>.718;
    const fixed = hoop ? z>-.034 : back<.012 || z<.04 || sideBar || topBar;
    free[i/3] = fixed ? 0 : 1;
  }
  // Restoring stiffness describes the pretension of the installed net.
  // Neighbour forces transmit the pulse and nonlinear tension resists stretch.
  const stiffness = hoop ? 133 : 73, wave = hoop ? 395 : 470;
  const drag = hoop ? 8.2 : 6.7, maxMove = hoop ? .245 : .59;
  let life = 0, touching = 0;
  const nearby = [];

  function pullThrough(ball) {
    const v = ball.v, p = ball.p;
    const speed = Math.min(8,Math.abs(v.z));
    if (speed < .18) return;
    const down = Math.sign(v.z)*Math.min(3.2,.48*speed);
    for (let i=0;i<base.length;i+=3) if (free[i/3]) {
      const x = base[i]-cx, y = base[i+1]-cy;
      const radial = Math.hypot(x,y);
      const bottom = Math.min(1,(cz-base[i+2])/.31);
      const local = Math.exp(-((base[i]-p.x)**2 + (base[i+1]-p.y)**2)/.073);
      const push = bottom*local;
      vel[i]   += push*(.11*v.x + .14*speed*x/radial);
      vel[i+1] += push*(.11*v.y + .14*speed*y/radial);
      vel[i+2] += push*down;
    }
    life = 2.3;
  }

  function strike(ball, nx, ny, nz, reach) {
    const p = ball.p, v = ball.v;
    const approach = nx*v.x+ny*v.y+nz*v.z;
    // A physics step may already have reflected the ball before this callback.
    const speed = Math.min(19,approach>=0 ? approach : -.82*approach);
    if (speed < .24) return;
    const x = p.x+nx*reach, y = p.y+ny*reach, z = p.z+nz*reach;
    const spread = .23+speed*.0045;
    const amount = Math.min(13.5,.83*speed);
    const vx=nx*amount+.095*(v.x-nx*approach);
    const vy=ny*amount+.095*(v.y-ny*approach);
    const vz=nz*amount+.095*(v.z-nz*approach);
    for (let i=0;i<base.length;i+=3) if (free[i/3]) {
      const d2 = (x-base[i])**2+(y-base[i+1])**2+(z-base[i+2])**2;
      if (d2>.72) continue;
      const f=Math.exp(-.5*d2/(spread*spread));
      vel[i]+=vx*f; vel[i+1]+=vy*f; vel[i+2]+=vz*f;
    }
    life=2.6;
  }

  // Sample a swept sphere along the most recent motion, so that fast shots
  // can open the narrow throat between display frames.
  function openThroat(ball, ago) {
    const v=ball.v, p=ball.p, r=(ball.r || .12)+.004;
    const bx=p.x-ago*v.x, by=p.y-ago*v.y, bz=p.z-ago*v.z;
    for (let i=0;i<base.length;i+=3) if (free[i/3]) {
      const dz=base[i+2]+offset[i+2]-bz;
      if (Math.abs(dz)>=r) continue;
      const dx=base[i]+offset[i]-bx, dy=base[i+1]+offset[i+1]-by;
      const xy2=dx*dx+dy*dy;
      if (xy2+dz*dz>=r*r) continue;
      const gap=Math.max(.0001,Math.sqrt(xy2));
      const push=Math.min(.065,Math.sqrt(r*r-dz*dz)-gap);
      const mx=dx*push/gap, my=dy*push/gap;
      offset[i]+=mx; offset[i+1]+=my;
      vel[i]+=mx*9; vel[i+1]+=my*9;
      vel[i+2]+=push*Math.max(-8,Math.min(8,v.z))*1.2;
    }
  }

  function step(dt, ago) {
    const damp = Math.exp(-drag*dt);
    for (let k=0;k<links.length;k+=2) {
      const a=links[k], b=links[k+1];
      const x=offset[b]-offset[a], y=offset[b+1]-offset[a+1], z=offset[b+2]-offset[a+2];
      const dx=base[b]-base[a]+x, dy=base[b+1]-base[a+1]+y, dz=base[b+2]-base[a+2]+z;
      const length=Math.sqrt(dx*dx+dy*dy+dz*dz);
      const tension=length>lengths[k/2]*1.08 ? 970*(1-lengths[k/2]*1.08/length) : 0;
      const fx=dt*(wave*x+tension*dx), fy=dt*(wave*y+tension*dy), fz=dt*(wave*z+tension*dz);
      vel[a]+=fx; vel[a+1]+=fy; vel[a+2]+=fz;
      vel[b]-=fx; vel[b+1]-=fy; vel[b+2]-=fz;
    }
    for (let i=0;i<offset.length;i+=3) {
      if (!free[i/3]) {
        vel[i]=vel[i+1]=vel[i+2]=0;
        continue;
      }
      for (let j=i;j<i+3;j++) {
        vel[j] = (vel[j]-stiffness*dt*offset[j])*damp;
        offset[j] += vel[j]*dt;
      }
      const d2 = offset[i]**2+offset[i+1]**2+offset[i+2]**2;
      if (d2>maxMove*maxMove) {
        const f = maxMove/Math.sqrt(d2);
        for (let j=i;j<i+3;j++) { offset[j]*=f; vel[j]*=.5; }
      }
    }
    for (let i=0;i<nearby.length;i++) openThroat(nearby[i],ago);
  }

  function tick(dt, balls) {
    if (!(dt>0)) return;
    dt = Math.min(dt,.08);
    nearby.length=0;
    let contacts=0;
    for (const ball of balls) {
      if (ball.sport!==target.sport) continue;
      const p=ball.p, v=ball.v, r=ball.r || (hoop ? .12 : .105);
      const x=p.x-cx, y=p.y-cy, z=p.z-cz;
      if (hoop) {
        if (x*x+y*y>.39**2 || z>.14 || z<-.61+Math.min(0,v.z*dt)) continue;
        nearby.push(ball);
        if (x*x+y*y<.235**2 && z<-.04 && z>-.57+Math.min(0,v.z*dt)) {
          if (!(touching&1) && !(contacts&1)) pullThrough(ball);
          contacts|=1;
        }
        if (z<.025 && z>-.56) life=Math.max(life,1.6);
      } else {
        const d=-gx*x-gy*y, side=gx*y-gy*x;
        if (d<.004 || d>depth+.26 || Math.abs(side)>w+.19 || z<0 || z>2.22) continue;
        const backDistance=depth-.25*z-d, edgeDistance=w-Math.abs(side);
        const edge=side<0?2:4, sign=Math.sign(side);
        const vx=-gx*v.x-gy*v.y, vy=(gx*v.y-gy*v.x)*sign;
        if (backDistance<r+.04+Math.max(0,vx)*dt*.7 && backDistance>-.21) {
          if (!((touching|contacts)&1)) strike(ball,-gx*.97,-gy*.97,.243,backDistance);
          contacts|=1;
        }
        if (edgeDistance<r+.025+Math.max(0,vy)*dt*.7 && backDistance>-.08) {
          if (!((touching|contacts)&edge)) strike(ball,-gy*sign,gx*sign,0,edgeDistance);
          contacts|=edge;
        }
        if (2.04-z<r+.018+Math.max(0,v.z)*dt*.7 && d<.75) {
          if (!((touching|contacts)&8)) strike(ball,0,0,1,2.04-z);
          contacts|=8;
        }
      }
    }
    touching=contacts;
    if (life<=0) return;
    life-=dt;
    if (life<=0) {
      vel.fill(0); offset.fill(0);
    } else {
      const n = Math.ceil(dt*150), h = dt/n;
      for (let j=n-1;j>=0;j--) step(h,j*h);
    }
    for (const {pos,rest,maps} of parts) {
      const out=pos.array;
      for (let i=0,j=0;i<maps.length;i++,j+=3) {
        const k=maps[i];
        out[j]=rest[j]+offset[k];
        out[j+1]=rest[j+1]+offset[k+1];
        out[j+2]=rest[j+2]+offset[k+2];
      }
      pos.needsUpdate=true;
    }
  }
  tick.reset=()=>{
    if (!life && !touching) return;
    life=touching=0;
    vel.fill(0);
    offset.fill(0);
    for (const {pos,rest} of parts) {
      pos.array.set(rest);
      pos.needsUpdate=true;
    }
  };
  return tick;
}

// A pair of practice paddles. All parts share one coloured mesh, including
// the plywood end grain, rubber faces, handle inlays and rounded butt cap.
function practiceBlade() {
  const position=[], colour=[], faces=[];
  const c=new THREE.Color(), tau=2*Math.PI;
  function vertex(x,y,z,key,gain=1){
    position.push(x,y,z);
    c.setHex(key).multiplyScalar(gain);
    colour.push(c.r,c.g,c.b);
  }
  function join(start,n){
    for(let i=0;i<n;i++){
      const a=start+i,b=start+(i+1)%n;
      faces.push(a,b,b+n,a,b+n,a+n);
    }
  }
  function disc(y0,y1,r,key,edge=key){
    const n=56;
    const step=(y,w,color)=>{
      for(let j=0;j<n;j++){
        const a=tau*j/n;
        vertex(w*Math.cos(a)*1.035,y,w*Math.sin(a),color,1.+.06*Math.sin(a));
      }
    };
    const start=position.length/3;
    step(y0,r*.986,key);step(y0+.0004,r,edge);
    step(y1-.0004,r,edge);step(y1,r*.986,key);
    for(let j=0;j<3;j++)join(start+n*j,n);
    const mid=position.length/3;
    vertex(0,y0,0,key,1.07);vertex(0,y1,0,key,1.07);
    for(let i=0;i<n;i++){
      const a=start+i,b=start+(i+1)%n;
      faces.push(mid,a,b,mid+1,b+n*3,a+n*3);
    }
  }
  disc(-.0033,.0033,.074,0xdab282,0xa16d45);
  disc(-.0012,.0012,.0741,0x674630);
  disc(-.0061,-.0033,.0726,0xc22425,0x861c18);
  disc(.0033,.0061,.0726,0x18202a,0x10171e);
  const n=24;
  const sections=[[.042,.010,.005],[.058,.018,.009],[.083,.014,.0105],
      [.146,.015,.011],[.168,.018,.012],[.172,.017,.0113],[.174,.013,.009]];
  for(const [j,[x,w,h]] of sections.entries()){
    const start=position.length/3;
    for(let i=0;i<n;i++){
      const a=i*tau/n,z=Math.sin(a);
      const wood=Math.abs(z)>.75?0x955a35:Math.abs(z)<.16?0x53342d:Math.abs(z)<.39?0xf3ce8e:0xc38950;
      vertex(x,Math.cos(a)*h,z*w,j>4?0x20252a:wood,1+.11*Math.sin(i*2.39));
    }
    if(j)join(start-n,n);
  }
  const cap=position.length/3;
  vertex(.174,0,0,0x20252a);
  for(let j=0;j<n;j++)faces.push(cap,cap-n+j,cap-n+(j+1)%n);
  const mesh=new THREE.BufferGeometry();
  mesh.setAttribute('position',new THREE.Float32BufferAttribute(position,3));
  mesh.setAttribute('tint',new THREE.Float32BufferAttribute(colour,3));
  mesh.setIndex(faces);mesh.computeVertexNormals();
  return mesh;
}

export function setupCourtVisuals(scene,balls,floors){
  if(!scene?.isScene)return null;
  const shadowPlane=new THREE.PlaneGeometry(2,2);
  const shadowStyle=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms:{strength:{value:1}},
    vertexShader:`varying vec2 st;
    void main(){ st=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`uniform float strength; varying vec2 st;
    void main(){
      float r=dot(st,st);
      gl_FragColor=vec4(.009,.013,.018,strength*.43*(1.-smoothstep(.0,1.,r))*exp(-2.1*r));
    }`
  });
  const contacts=balls.map(b=>{
    const m=new THREE.Mesh(shadowPlane,shadowStyle.clone());
    m.name='贴地阴影';m.visible=false;m.renderOrder=2;
    scene.add(m);
    return {b,m};
  });
  function contactShadows(){
    for(const {b,m} of contacts){
      const {x,y,z}=b.p;
      m.visible=false;
      if(b.held||!b.body.isEnabled()||z>1.6)continue;
      let h=-Infinity;
      for(const floor of floors){
        const [fx,fy,fz]=floor.p;
        if(fz>h&&z>=fz-.004&&Math.abs(x-fx)<floor.width/2&&Math.abs(y-fy)<floor.length/2)h=fz;
      }
      const gap=Math.max(0,z-b.r-h);
      if(gap>3.7*b.r)continue;
      const span=1.45*b.r+.21*gap;
      m.position.set(x,y,h+(h>.5?.0017:.0032));
      m.scale.set(span,span,1);
      m.material.uniforms.strength.value=Math.pow(1-gap/(3.7*b.r),2.15);
      m.visible=true;
    }
  }
  // Match the court's ambient colour even at dusk and under storm clouds.
  const light=scene.children.find(m=>m.material?.uniforms?.ambientColor)?.material.uniforms;
  const geometry=practiceBlade();
  const template=new THREE.ShaderMaterial({
    transparent:true,depthWrite:true,side:THREE.DoubleSide,
    uniforms:{alpha:{value:1}},
    vertexShader:`attribute vec3 tint;
      uniform vec3 ambientColor,sun,sunColor;
      varying vec3 vColour;
      void main(){
        vec3 n=normalize(mat3(modelMatrix)*normal);
        vec3 diffuse=ambientColor*(.43+.18*abs(n.z))+.025+sunColor*.085*abs(dot(n,sun));
        vColour=pow(tint*diffuse,vec3(.474));
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`uniform float alpha; varying vec3 vColour;
      void main(){ gl_FragColor=vec4(vColour,alpha); }`
  });
  function paddle(){
    const m=new THREE.Mesh(geometry,template.clone());
    for(const [k,v] of Object.entries({ambientColor:[.34,.39,.45],sun:[.6,-.32,.72],sunColor:[1,.96,.85]}))
      m.material.uniforms[k]=light?.[k]??{value:new THREE.Vector3(...v)};
    m.name='练习拍';m.visible=false;m.renderOrder=8;m.material.forceSinglePass=true;
    scene.add(m);
    return {m,age:1,side:1,rest:new THREE.Vector3(),charge:0,held:0};
  }
  const near=paddle(),far=paddle();
  // Project a thin broken ring at the predicted contact or crossing.
  // The ring only exists while an assisted shot is being aimed.
  const mark=new THREE.Mesh(shadowPlane,new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,side:THREE.DoubleSide,
    vertexShader:shadowStyle.vertexShader,
    fragmentShader:`varying vec2 st;
    void main(){
      float r=length(st);
      float d=max(.025,fwidth(r)*.9);
      float gaps=smoothstep(.06,.17,min(abs(st.x),abs(st.y)));
      float line=1.-smoothstep(.038,.038+d,abs(r-.78));
      gl_FragColor=vec4(.75,1.,.83,.86*line*gaps);
    }`
  }));
  mark.name='预瞄落点';mark.visible=false;mark.renderOrder=12;
  mark.material.forceSinglePass=true;
  scene.add(mark);
  let life=0;
  function aim(end,t){
    mark.visible=!!t;
    if(!t)return;
    mark.position.copy(end);
    const flat=t.kind==='table',goal=t.kind==='goal';
    const size=flat?.087:goal?.239:.084;
    mark.scale.set(size,size,1);
    mark.rotation.set(0,goal?Math.PI/2:0,0);
    if(flat)mark.position.z=t.center.z+.003;
    life=.10;
  }
  function pose(bat,p,table,side,power,lead){
    bat.side=side;
    bat.rest.copy(p);
    bat.rest.z=Math.max(p.z,table.center.z+.079);
    bat.rest.y+=side*(.027+.48*(bat.rest.z-p.z));
    bat.charge=power;
    bat.held=lead;
    bat.age=0;
    draw(bat);
  }
  function draw(bat){
    const {m,side,age,rest,charge,held}=bat;
    if(age>=.325){m.visible=false;return}
    const f=held?0:Math.min(1,age/.317);
    const arc=1-(1-f)**2.1;
    const lift=Math.sin(Math.PI*f);
    const back=held?(.28+.72*charge):0;
    const amp=.76+.24*charge;
    m.position.set(
      rest.x-side*(.124*back-.108*lift+.25*f**3),
      rest.y+side*(.103*back-.282*arc*amp),
      rest.z+.037*back+.19*lift*amp+.056*arc);
    m.rotation.set(.415-.744*arc+.066*back,.093-.39*lift+.043*back,
      (side<0?0:Math.PI)-.54*back+.71*arc,'ZYX');
    m.material.uniforms.alpha.value=1-Math.min(1,Math.max(0,(f-.53)/.47));
    m.visible=true;
  }
  function step(dt){
    for(const bat of [near,far]){
      if(!bat.m.visible)continue;
      bat.age+=dt;
      if(bat.held&&bat.age>.18)bat.m.visible=false;
      else draw(bat);
    }
    if(mark.visible&&(life-=dt)<=0)mark.visible=false;
    contactShadows();
  }
  return {
    step,aim,
    release(){mark.visible=false},
    reset(){mark.visible=near.m.visible=far.m.visible=false;contactShadows()},
    prepare(p,table,side,power){pose(near,p,table,side,power,true)},
    strike(p,table,side,power,reply=false){pose(reply?far:near,p,table,side,power,false)},
    ready(p,table,side,progress){pose(far,p,table,side,1-progress,true)}
  };
}
