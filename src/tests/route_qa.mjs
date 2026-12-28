// Run after route_export.py. The walk tests use only KinematicCharacterController.
import {campus,eyeHeight,fmt} from './route_world.mjs';
import {writeFileSync} from 'node:fs';
const hz=Number(process.argv[2]||60), speed=Number(process.argv[3]||2.15);
const c=campus({hz,speed,dy:.96/hz}), report={hz,speed,anchors:[],routes:[],obstructions:[]};
const {world,anchors,support,overlaps,spawn,walk}=c;
for (const a of Object.values(anchors)) {
  const [x,y,eye]=a.p, z=eye-eyeHeight, footing=support(x,y,z);
  const initial=overlaps(x,y,z,true);
  const record={id:a.id,name:a.name,footing,delta:footing?z-footing.z:null,initial,free:0};
  if (footing && !initial.length) {
    for(let j=0;j<8;j++) {
      const theta=j*Math.PI*.25;
      spawn(x,y,z);
      const q=walk([[x+.44*Math.cos(theta),y+.44*Math.sin(theta)]]);
      if(q.ok) record.free++;
    }
  }
  report.anchors.push(record);
  if(initial.length || !record.free || !footing || Math.abs(record.delta)>.012)
    console.log('anchor',a.id,'free',record.free,'dz',record.delta,'hits',initial.map(h=>h.tag));
}
console.log('anchors',report.anchors.filter(a=>a.free>0).length,'/',report.anchors.length);
function run(label,from,points,expectContact=false) {
  const initial=overlaps(...from,true);
  spawn(...from);
  const r=walk(points);
  const valid=!initial.length && (expectContact ? !r.ok && r.contacts.length>0 : r.ok);
  const result={label,valid,initial,from,...r};
  report[expectContact?'obstructions':'routes'].push(result);
  if(!valid) console.log('FAILED',label,initial,r.foot,r.to,r.contacts);
  return result;
}
// Test the authored entrance width, then walk around the pole and up the plaza.
run('entry',[.11,-7.27,0],[[1.06,-1],[1.06,1.65],[-.34,7.91],[0,35.2],[2.55,42.85],
    [2.04,46.7],[1.58,48.3],[1.58,53.7],[1.58,56.64,.36]]);
run('rectified-court',[-5.41,36.15,0],[[-5.08,47.16],[-8.12,47.62],[-8.12,51.4],[-7.9,56.16,.36]]);
run('gate-centre',[.11,-.94,0],[[.11,.9]],true);
for(const x of [-10.94,-7.89,-1.58,1.58,7.89,10.94]) {
  run('plaza '+x,[x,53.3,0],[[x,56.1,.36],[x,53.3,0]]);
}
run('flag steps',[2.52,46.146,0],[[1.23,46.146],[2.52,46.146,0]]);
run('flag pedestal',[2.52,46.146,0],[[-.17,46.146]],true);
for (const sign of [-1,1]) {
  const lower=sign*13.74, upper=sign*15.66;
  const p=[[lower,56.2,.36],[lower,50.01,2.185],[upper,50.01,2.185],[upper,56.2,4.01]];
  run('stairs '+sign+' up',p[0],p.slice(1));
  run('stairs '+sign+' down',p[3],p.slice(0,-1).reverse());
  run('stair round trip '+sign,p[0],[...p.slice(1),...p.slice(0,-1).reverse()]);
}
for(const z of [.36,4.01]) run('gallery '+z,[-36.6,56.75,z],[[36.6,56.75,z]]);
run('reception closed',[4.48,3.48,.102],[[3.18,3.37,0]],true);
c.setDoor('visitorRoom',true);world.step();world.step();
run('reception open',[2.73,3.35,0],[[4.48,3.35,.102],[5.70,3.05,.102],[4.56,2.79],[4.56,1.89],
    [4.56,3.35],[2.73,3.35,0]]);
run('reception cabinet',[5.9,3.05,.102],[[6.9,3.05]],true);
run('reception chair',[5.15,2.95,.102],[[5.15,1.95]],true);
run('reception desk',[4.56,2.4,.102],[[4.56,1.05]],true);
run('store open half',[-46,39.743,0],[[-44.258,39.743,.095],[-43.42,39.42],
    [-43.42,41.26],[-43.42,37.55],[-43.42,39.743],[-46,39.743,0]]);
run('store closed half',[-46,39.11,0],[[-44.258,39.11,.095]],true);
c.setDoor('store_door1',true);world.step();world.step();
run('store both open',[-46,39.42,0],[[-44.258,39.42,.095],[-43.34,39.42],[-46,39.42,0]]);
run('store shelves',[-44.258,39.42,.095],[[-42.6,39.42]],true);
run('store mats',[-44.258,39.42,.095],[[-44.258,40.99]],true);
run('store rack',[-44.258,39.42,.095],[[-44.258,38.09]],true);
c.openRooms();
for(const z of [.36,4.01]) run('gallery open '+z,[-36.6,56.75,z],[[36.6,56.75,z]]);
for (const [group,tests] of Object.entries({routes:report.routes,obstructions:report.obstructions}))
  console.log(group,tests.filter(a=>a.valid).length,'/',tests.length);
writeFileSync('routes-'+hz+'-'+speed+'.json',JSON.stringify(report,null,2));
world.free();
