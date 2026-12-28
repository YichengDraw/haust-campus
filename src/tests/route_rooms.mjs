// Find a candidate aisle in each room. Only an actual walk counts as a pass.
import R from '@dimforge/rapier3d-compat';
import {Vector3 as V, Quaternion as Q} from 'three';
import {writeFileSync} from 'node:fs';
import {campus,eyeHeight,radius,half} from './route_world.mjs';

const hz=Number(process.argv[2]||60), speed=Number(process.argv[3]||2.15);
const c=campus({hz,speed,dy:.96/hz});
const {data,world,anchors,player,spawn,walk}=c;
const rotation=new Q().setFromAxisAngle(new V(1,0,0),Math.PI/2);
const results=[];
c.openRooms();

function aisle(room,step,clearance) {
  const a=anchors['r'+room.id], [x,y]=a.p, z=room.origin[2];
  const shape=new R.Capsule(half-radius-.065,radius+clearance);
  // Plan above the 74 mm podium edges. Follow-up walks use the full capsule.
  const position=(i,j)=>new V(x+i*step,y+j*step,z+half+.085);
  const goal=56.75, direction=room.south?1:-1;
  const endRow=Math.round((goal-y)/step);
  const toDoor=room.doors.map(([u])=>room.origin[0]-direction*u);
  const key=(i,j)=>j*1000+i;
  const queue=[{i:0,j:0,parent:null}], visited=new Set([0]);
  const increments=[[0,direction],[1,direction],[-1,direction],[1,0],[-1,0],[1,-direction],[-1,-direction],[0,-direction]];
  let end=null;
  for(let count=0;count<queue.length&&!end;count++) {
    const node=queue[count];
    for (const [di,dj] of increments) {
      const i=node.i+di,j=node.j+dj,k=key(i,j);
      if (visited.has(k)) continue;
      visited.add(k);
      const p=position(i,j);
      if(p.x<room.xmin+.32||p.x>room.xmax-.32||p.y<48.12||p.y>65.49) continue;
      if(Math.abs(goal-p.y)<1.27 && !toDoor.some(d=>Math.abs(d-p.x)<.8))continue;
      if((j-endRow)*direction>0) continue;
      if(world.intersectionWithShape(p,rotation,shape,undefined,undefined,player))continue;
      const next={i,j,parent:node};
      if(j===endRow) {end=next;break;}
      queue.push(next);
    }
  }
  if (!end) return null;
  const raw=[];
  for (let n=end;n;n=n.parent) raw.unshift(position(n.i,n.j));
  // Straighten visible sections to avoid staircasing on a square lattice.
  const way=[raw[0]];
  for (let i=0;i<raw.length-1;) {
    let j=raw.length-1;
    for(;j>i+1;j--) {
      const d=raw[j].clone().sub(raw[i]);
      if (!world.castShape(raw[i],rotation,d,shape,0,1,true,undefined,undefined,player)) break;
    }
    way.push(raw[j]);
    i=j;
  }
  return way.map(({x,y})=>[x,y]);
}

for(const room of data.rooms) {
  const a=anchors['r'+room.id], start=[a.p[0],a.p[1],a.p[2]-eyeHeight];
  const attempts=[];
  // A turn perpendicular to the low platform in 107 leaves the stool clear.
  // Rooms 106 and 208 also get a final fine pass through the narrowest aisle.
  const plans=[[.11,.03],[.066,.012],[.041,.002]];
  if (room.id==='107') plans.unshift([0,0]);
  if (['106','208'].includes(room.id)) plans.push([.013,.009]);
  for (const [step,padding] of plans) {
    const path=step?aisle(room,step,padding):[
      start.slice(0,2),[19.315,61.575],[19.24,60.016],[19.96,60.016],[19.96,56.75]
    ];
    const trial={step,padding,path,ok:false};
    attempts.push(trial);
    if(!path) continue;
    spawn(...start);
    trial.out=walk(path.slice(1));
    if(!trial.out.ok)continue;
    trial.back=walk(path.slice(0,-1).reverse());
    if (!trial.back.ok)continue;
    trial.ok=true;
    break;
  }
  const best=attempts.at(-1);
  results.push({id:room.id,name:room.name,ok:best.ok,attempts});
  if(!best.ok) console.log('FAILED room',room.id,'attempts',attempts.map(t=>t.path?[t.out?.foot,t.back?.foot]:null));
}
console.log('room round trips',results.filter(v=>v.ok).length,'/',results.length);
writeFileSync('roomwalk-'+hz+'-'+speed+'.json',JSON.stringify(results,null,2));
world.free();
