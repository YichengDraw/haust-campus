// Isolated Rapier 0.19.1 path tests. No graphics context or gameplay controller.
import R from '@dimforge/rapier3d-compat';
import {Vector3 as V,Quaternion as Q} from 'three';
import {readFileSync} from 'node:fs';

await R.init();
const UP=new V(0,0,1), DOWN=new V(0,0,-1);
const ZUP=new Q().setFromAxisAngle(new V(1,0,0),Math.PI/2);
export const eyeHeight=1.58, radius=.265, half=.850, offset=.009;
const capsule=new R.Capsule(half-radius,radius);
export const fmt=p=>[p.x,p.y,p.z].map(x=>+x.toFixed(4));
const upBy=half+offset;
const point=(x,y,z)=>new V(x,y,z);

function pose(a,open=a.open) {
  const p=new V(...a.p), q=new Q(...a.q);
  if (open && a.kind==='hinge') q.multiply(new Q().setFromAxisAngle(new V(...(a.axis??[0,0,1])),a.angle));
  if (open && a.kind==='slide') p.add(new V(...a.delta).applyQuaternion(q));
  return {p,q};
}

export function campus({path='routes.json',hz=60,speed=2.15,width=.08,snap=.22,dy=.016}={}) {
  const data=JSON.parse(readFileSync(path,'utf8'));
  const world=new R.World({x:0,y:0,z:-9.81});
  world.timestep=1/hz;
  world.maxCcdSubsteps=4;
  world.numSolverIterations=6;
  const entities=data.entities, doors=new Map(), anchors=Object.fromEntries(data.anchors.map(a=>[a.id,a]));
  const counts=new Map();
  for (const [,ai] of data.shapes) counts.set(ai,(counts.get(ai)??0)+1);
  const bodies=entities.map((a,i)=>{
    if (!counts.has(i)) return null;
    const dynamic=a.kind==='prop', {p,q}=pose(a);
    const desc=dynamic ? R.RigidBodyDesc.dynamic().setCcdEnabled(true).setSoftCcdPrediction(a.sport?0:.1).setLinearDamping(.12).setAngularDamping(.30)
                       : R.RigidBodyDesc.kinematicPositionBased();
    const body=world.createRigidBody(desc.setTranslation(...p).setRotation(q));
    if (a.role==='door') doors.set(a.id,{a,body});
    return body;
  });
  const tags=new Map();
  for (const [i,[kind,ai,pos,rot,size,surface,zone]] of data.shapes.entries()) {
    const a=entities[ai], [x,y,z]=size;
    const p=new V(...pos),q=new Q(...rot);
    let cd;
    if (kind==='b') {
      if (a?.kind==='foldgate') {
        // Movable driver travels by span * value, the cap projects 231 mm.
        const span=x+a.span*(a.value-1);
        p.x=span*.5;
        cd=R.ColliderDesc.cuboid(span*.5,y*.5,z*.5);
      } else cd=R.ColliderDesc.cuboid(x*.5,y*.5,z*.5);
    } else if (kind==='c') {
      cd=R.ColliderDesc.cylinder(y*.5,x);
      q.multiply(ZUP);
    } else if (kind==='s') cd=R.ColliderDesc.ball(x);
    else if (kind==='m') cd=R.ColliderDesc.trimesh(new Float32Array(x),new Uint32Array(y));
    else throw Error('Unsupported hit '+kind);
    const friction={stone:.67,floor:.61,step:.76,wood:.49,grass:.76,metal:.34,rim:.38,glass:.39,table:.24,rail:.43,asphalt:.75,plastic:.35};
    cd.setTranslation(...p).setRotation(q).setFriction(a?.friction??friction[surface]??.57).setRestitution(a?.restitution??0);
    if (a?.kind==='prop') cd.setMass(a.mass/counts.get(ai));
    else cd.setRestitutionCombineRule(R.CoefficientCombineRule.Max);
    const col=world.createCollider(cd,bodies[ai]??undefined);
    tags.set(col.handle,{i,id:a?.id,surface,zone});
  }
  const body=world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setTranslation(0,-5,.86));
  const player=world.createCollider(R.ColliderDesc.capsule(half-radius,radius).setRotation(ZUP),body);
  const ctrl=world.createCharacterController(offset);
  ctrl.setUp(UP);
  ctrl.setSlideEnabled(true);
  ctrl.enableAutostep(.21,width,false);
  ctrl.enableSnapToGround(snap);
  ctrl.setApplyImpulsesToDynamicBodies(true);ctrl.setCharacterMass(47);
  ctrl.setMaxSlopeClimbAngle(.78);ctrl.setMinSlopeSlideAngle(.88);
  for (let i=0;i<hz;i++) world.step();
  function label(c) {
    const t=tags.get(c.handle);
    if (!t) return 'player';
    return [t.i,t.zone,t.surface,t.id].filter(x=>x!==undefined).join('/');
  }
  function setDoor(id,open) {
    const {a,body:b}=doors.get(id), {q}=pose(a,open);
    b.setNextKinematicRotation(q);
  }
  function openRooms(roomId=null) {
    for (const [key,{a}] of doors) {
      if (a.room && (!roomId || a.room===roomId)) setDoor(key,true);
    }
    world.step();
    world.step();
  }
  function support(x,y,z) {
    const from=point(x,y,z+.215);
    const hit=world.castRayAndGetNormal(new R.Ray(from,DOWN),.92,false,undefined,undefined,player);
    if (!hit) return null;
    return {z:from.z-hit.timeOfImpact,tag:label(hit.collider),normal:hit.normal.z};
  }
  function overlaps(x,y,z,extended=false) {
    const p=point(x,y,z+upBy), hits=[];
    world.intersectionsWithShape(p,ZUP,capsule,c=>{
      const contact=c.contactShape(capsule,p,ZUP,0);
      hits.push({tag:label(c),depth:contact?-contact.distance:null,at:fmt(c.translation())});
      return extended;
    },undefined,undefined,player);
    return hits;
  }
  function feet() {
    const p=body.translation();
    return point(p.x,p.y,p.z-upBy);
  }
  function spawn(x,y,z) {
    const p=point(x,y,z+upBy);
    body.setTranslation(p,true);
    body.setNextKinematicTranslation(p);
    world.step();
  }
  function move(dx,dy0,dz=-dy) {
    ctrl.computeColliderMovement(player,point(dx,dy0,dz));
    const applied=ctrl.computedMovement();
    const next=new V().copy(body.translation()).add(applied);
    body.setNextKinematicTranslation(next);
    world.step();
    return applied;
  }
  function contacts() {
    const result=[];
    for (let j=0;j<ctrl.numComputedCollisions();j++) {
      const hit=ctrl.computedCollision(j);
      if (hit?.collider) result.push([label(hit.collider),fmt(hit.normal1)]);
    }
    return result;
  }
  function walk(path,pace=speed,trace=false) {
    let peakUp=0,peakDown=0,frames=0,air=0,stale=0;
    const checkpoints=[];
    for (const [k,[x,y,expectedZ]] of path.entries()) {
      let p=feet(),d=Math.hypot(x-p.x,y-p.y);
      const limit=Math.ceil(d*hz/pace*2.5)+25;
      let j=0;
      for (;d>.018 && j<limit;j++) {
        const scale=Math.min(1,pace/hz/d);
        const moved=move((x-p.x)*scale,(y-p.y)*scale);
        if (!ctrl.computedGrounded()) air++;
        peakUp=Math.max(peakUp,moved.z);
        peakDown=Math.max(peakDown,-moved.z);
        p=feet();
        const next=Math.hypot(x-p.x,y-p.y);
        if (trace && (j%10===0 || Math.abs(moved.z)>.08)) console.log('walk',k,j,fmt(p),fmt(moved));
        stale=next>d-.0002?stale+1:0;
        d=next;
        frames++;
        if (stale>8) break;
      }
      const foot=fmt(p);
      checkpoints.push(foot);
      if (d>.025 || (expectedZ!==undefined && Math.abs(expectedZ-p.z)>.035)) {
        return {ok:false,k,to:[x,y,expectedZ],foot,d,contacts:contacts(),frames,peakUp,peakDown,air,checkpoints};
      }
    }
    return {ok:true,frames,peakUp,peakDown,air,checkpoints};
  }
  return {data,world,player,body,bodies,ctrl,anchors,doors,setDoor,openRooms,support,overlaps,feet,spawn,move,contacts,walk};
}
