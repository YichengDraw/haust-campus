// Run against route_curtains.py's full export, no WebGL or DOM required.
import * as T from 'three';
import {strict as assert} from 'node:assert';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {setupCurtain} from '../web/curtain.js';

const meta=JSON.parse(readFileSync('curtains.json','utf8'));
const start=performance.now();
const list=meta.entities.flatMap((record,i)=>{
  if(record.kind!=='curtain') return [];
  const group=new T.Group();
  group.position.fromArray(record.p);group.quaternion.fromArray(record.q);
  let fabric;
  for(const m of meta.meshes.filter(q=>q.ai===i)) {
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(m.pos.map(n=>n/8192),3));
    g.setAttribute('normal',new T.Int16BufferAttribute(m.n,3,true));
    g.setAttribute('uv',new T.Float32BufferAttribute(m.uv.map(n=>n/16384),2));
    g.setIndex(m.index);
    const mesh=new T.Mesh(g);
    mesh.userData.detail=m.detail;
    group.add(mesh);
    if(!m.detail)fabric=g;
  }
  const p=fabric.attributes.position.array;
  const init=p.slice(),q=fabric.attributes.normal;
  const update=setupCurtain(group,record,meta);
  const live=meta.entities.find(r=>r.id===record.window).open?1:0;
  return [{record,group,init,p,q,update,live}];
});
console.log('setup ms',(performance.now()-start).toFixed(2),'actors',list.length,'open windows',list.filter(a=>a.live).length/2);
const nearest=new T.Vector3(),local=new T.Vector3();
const dt=1/60, animate=(n,f)=>{for(let i=1;i<=n;i++)f(i*dt,i/n);};
const maxDelta=(p,q)=>{let m=0;for(let i=0;i<p.length;i++)m=Math.max(m,Math.abs(p[i]-q[i]));return m;};
const measure=(p,idx0,stride,count)=>{
  let sum=0;
  for(let i=0,k=idx0;i<count;i++,k+=stride)sum+=Math.hypot(p[k]-p[k+stride],p[k+1]-p[k+stride+1],p[k+2]-p[k+stride+2]);
  return sum;
};
let seam=0,arcError=0,verticalError=0,top=0,minWall=1,normError=0,windPeak=0,eyeClear=1;
function assess(a,closed) {
  const {nu,nv,side,span}=a.record,{p,q,init}=a;
  const stride=(nu+1)*3;
  for(let j=0;j<=nv;j++) {
    if(closed)seam=Math.max(seam,Math.abs(side*p[j*stride+nu*3+1]-span));
    const v=measure(p,j*stride,3,nu),l=measure(init,j*stride,3,nu);
    arcError=Math.max(arcError,Math.abs(v/l-1));
  }
  for(let i=0;i<=nu;i++) {
    top=Math.max(top,Math.abs(p[i*3+2]));
    verticalError=Math.max(verticalError,Math.abs(measure(p,i*3,stride,nv)/measure(init,i*3,stride,nv)-1));
  }
  for(let k=0;k<p.length;k+=3) {
    minWall=Math.min(minWall,p[k]);
    const i=k/3;
    normError=Math.max(normError,Math.abs(Math.hypot(q.getX(i),q.getY(i),q.getZ(i))-1));
  }
}
for(const a of list) {
  assert.equal(a.update(dt,1,1,0,1),false);
  assert.equal(maxDelta(a.p,a.init),0);
}
animate(75,(t,u)=>{
  for(const a of list) {
    a.update(dt,1-u*u*(3-2*u),0,0,t);
    if(Math.abs(u-.6)<.001) assess(a,false);
  }
});
animate(108,t=>{for(const a of list)a.update(dt,0,0,0,t);});
for(const a of list) {
  assess(a,true);
  a.closed=a.p.slice();
  assert.equal(a.update(dt,0,1,0,2),false);
}
console.log('closed seam error mm',seam*1000,'relative arc error',arcError,'relative height error',verticalError,'pinned top',top);
assert(seam<.001 && arcError<.03 && verticalError<.012 && top===0);
const timing=[];
animate(128,t=>{
  const before=performance.now();
  for(const a of list)a.update(dt,0,1,1,t);
  timing.push(performance.now()-before);
  for(const a of list)windPeak=Math.max(windPeak,maxDelta(a.p,a.closed));
});
for(const a of list) assess(a,true);
console.log('wind peak m',windPeak,'min wall gap m',minWall+.107,'normal length error',normError,'active arc error',arcError);
assert(windPeak>.06 && windPeak<.37 && minWall>-.053 && normError<.002);
for(const a of list) {
  local.set(.206,a.record.side*.35,-.87);
  nearest.copy(local).applyQuaternion(a.group.quaternion).add(a.group.position);
  a.update(dt,0,1,1,2.2,nearest);
  for(let i=0;i<a.p.length;i+=3) {
    const dz=Math.max(0,a.p[i+2]-local.z+.08,local.z-a.p[i+2]-1.32);
    eyeClear=Math.min(eyeClear,Math.hypot(a.p[i]-local.x,a.p[i+1]-local.y,dz));
  }
}
console.log('observer min separation m',eyeClear);
assert(eyeClear>.216);
animate(240,t=>{for(const a of list)a.update(dt,1,0,0,t);});
for(const a of list) {
  assert.equal(maxDelta(a.p,a.init),0);
  a.update(dt,.2,1,1,2);
  a.update.reset();
  assert.equal(maxDelta(a.p,a.init),0);
}
function cost(f) {
  const samples=[];
  for(let j=0;j<360;j++) {
    const t=performance.now();f(j*dt);
    samples.push(performance.now()-t);
  }
  return summary(samples);
}
function summary(arr) {
  arr.sort((a,b)=>a-b);
  return [.5,.95].map(f=>+arr[Math.floor(arr.length*f)].toFixed(4));
}
console.log('CPU ms median, p95 | 102 idle',cost(t=>list.forEach(a=>a.update(dt,1,.8,0,t))),
  '| default windows',cost(t=>list.forEach(a=>a.update(dt,1,.8,a.live,t))),
  '| all windows full gust',summary(timing));
