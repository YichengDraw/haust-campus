// Check spring-free rigid prop stability and clearance at the two shifted lecterns.
import {campus} from './route_world.mjs';
import {Vector3 as V,Quaternion as Q} from 'three';
import {writeFileSync} from 'node:fs';
const hz=90, c=campus({hz});
const {world,bodies,data}=c;
const props=data.entities.flatMap((a,i)=>a.kind==='prop'&&!a.sport?[{a,b:bodies[i]}]:[]);
function advance(n){ for(let i=0;i<n;i++)world.step(); }
function metric({a,b}) {
  let contacts=0,overlap=0;
  for(let i=0;i<b.numColliders();i++) {
    const own=b.collider(i);
    world.contactPairsWith(own,other=>world.contactPair(own,other,manifold=>{
      for(let j=0;j<manifold.numContacts();j++) {
        const depth=-manifold.contactDist(j);
        if(depth>-.003) contacts++;
        overlap=Math.max(overlap,depth);
      }
    }));
  }
  return {name:a.id,asleep:b.isSleeping(),contacts,overlap,position:new V().copy(b.translation()),
    speed:new V().copy(b.linvel()).length(),spin:new V().copy(b.angvel()).length()};
}
advance(4*hz);
const before=props.map(metric);
for (let j=0;j<14;j++) {
  for(const {b} of props) {
    b.setGravityScale(0,true);
    b.setLinvel(new V(0,0,.675),true);
    b.setAngvel(new V(),true);
  }
  world.step();
}
const raised=props.map(metric);
for(const {b} of props) {
  b.setLinvel(new V(),true);
  b.setAngvel(new V(),true);
  b.setGravityScale(1,true);
}
advance(8*hz);
const after=props.map(metric);
const items=before.map((f,i)=>({
  id:f.name,start:f,finish:after[i],rise:raised[i].position.z-f.position.z,
  deviation:f.position.distanceTo(after[i].position)
}));
for(const [name,q] of Object.entries({before,after}))console.log(name,q.length,'resting',q.filter(r=>r.asleep).length,
  'supported',q.filter(r=>r.contacts).length,'peak overlap mm',(Math.max(...q.map(r=>r.overlap))*1000).toFixed(3));
console.log('min lift mm',(Math.min(...items.map(t=>t.rise))*1000).toFixed(3),'peak drift mm',(Math.max(...items.map(t=>t.deviation))*1000).toFixed(3));
for(const t of items)if(!t.finish.contacts||t.finish.overlap>.005||!t.finish.asleep||t.deviation>.01||t.rise<.098)
  console.log(t.id,t.finish.asleep,t.finish.contacts,t.finish.overlap,t.deviation,t.rise);
const widths={};
for (const id of ['106','208']) {
  const room=data.rooms.find(m=>m.id===id);
  let near=-Infinity, face=Infinity;
  for(const [kind,ai,p,q,[w,d,h],surface,zone] of data.shapes) {
    if(zone!=='room_'+id || kind!=='b' || ai>=0) continue;
    if (Math.abs(w-1.242)<.001 && Math.abs(d-.632)<.001) face=Math.min(face,p[0]-d/2);
    if (Math.abs(w-1.2)>.001 || Math.abs(d-.4)>.001 || p[0]>room.origin[0]+6.5 ||
        p[1]>62.83 || p[1]<59.12) continue;
    for(const s of [-1,1]) for(const j of [-1,1]) {
      const v=new V(w*s/2,d*j/2,0).applyQuaternion(new Q(...q));
      near=Math.max(near,p[0]+v.x);
    }
  }
  widths[id]={face,near,clear:face-near};
  console.log('lectern',id,'conservative projected clearance mm',((face-near)*1000).toFixed(1));
}
writeFileSync('props90.json',JSON.stringify({items,widths},null,2));
world.free();
