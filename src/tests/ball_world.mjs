// From work/ (or a scratch directory with PYTHONPATH pointing to work/src):
//   node tests/ball_qa.mjs
import * as THREE from 'three';
import R from '@dimforge/rapier3d-compat';
import {execFileSync} from 'node:child_process';
import {createPlay,setupSportBody,setupSportCollider} from '../web/play.js';
import {strict as assert} from 'node:assert';

await R.init();
const data=JSON.parse(execFileSync(process.env.PYTHON||'python',['-B','-c',`
import sys
sys.path.insert(0,'src')
import geometry,scene,sports,json,landscape
s=scene.Scene()
sports.build_sports(s)
s.validate()
nets=[]
for (zone,i,detail,m),v,n,u,f in geometry.buildgroups(s,level=0):
    if i>=0 and s.entities[i]['kind']=='net':
        nets.append(dict(i=i,v=v.ravel().tolist(),f=f.ravel().tolist()))
ground=scene.Scene()
landscape.foundation(ground)
print(json.dumps(dict(entities=s.entities,**s.extras,hits=geometry.phys(ground)+geometry.phys(s),nets=nets),default=scene.dumpable))
`],{maxBuffer:32e6}));
export const V=THREE.Vector3;
export function court(realNets=false,hz=60,adaptive=true) {
  const dt=1/hz, world=new R.World({x:0,y:0,z:-9.81});
  world.timestep=dt;
  world.maxCcdSubsteps=4;
  const actors=data.entities.map(record=>{
    const group=new THREE.Group();
    if (record.kind==='net') return {record,group,body:null};
    const body=world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(...record.p));
    setupSportBody(body,record);
    return {record,body,group};
  });
  const meshes=[];
  if (realNets) for (const {i,v,f} of data.nets) {
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(v,3));
    g.setIndex(f);
    actors[i].group.add(new THREE.Mesh(g));
    meshes.push({id:actors[i].record.target,rest:g.attributes.position.array.slice(),g});
  }
  for (const [kind,i,p,q,size,surf] of data.hits) {
    const a=actors[i], quat=new THREE.Quaternion(...q), [x,y,z]=size;
    let shape;
    if (kind==='s') shape=R.ColliderDesc.ball(x);
    if (kind==='c') {
      shape=R.ColliderDesc.cylinder(y/2,x);
      quat.multiply(new THREE.Quaternion().setFromAxisAngle(new V(1,0,0),Math.PI/2));
    }
    if (kind==='b') shape=R.ColliderDesc.cuboid(x/2,y/2,z/2);
    assert(shape,kind);
    shape.setTranslation(...p).setRotation(quat).setRestitution(0).setFriction(.58)
      .setRestitutionCombineRule(R.CoefficientCombineRule.Max);
    if (a) shape.setMass(a.record.mass);
    const col=world.createCollider(shape,a?.body);
    setupSportCollider(col,a?.record??null,surf);
  }
  const events=[], messages=[];
  const audio={effect:(...args)=>events.push(args),impact:(...args)=>events.push(args)};
  const game=createPlay({THREE,world,actors,metadata:data,audio,notify:x=>messages.push(x)});
  const find=id=>actors.findIndex(a=>a.record.id===id);
  const target=id=>data.sports.find(t=>t.id===id);
  function refresh(id,p,vel=new V()) {
    for (const a of actors) if (a.body && a.record.id!==id) {
      // Leave previously exercised balls resting outside the sample path.
      a.body.setTranslation(new V(-4+actors.indexOf(a)*.45,31,a.record.radius),false);
      a.body.sleep();
    }
    const i=find(id), {body,record}=actors[i];
    body.setTranslation(p,true);
    body.setLinvel(vel,true);
    body.setAngvel(new V(),true);
    game.reset();
    events.length=messages.length=0;
    return {body,record,i};
  }
  const stats={frames:0,steps:0};
  function tick(n=1,holding=-1,sample=null) {
    for(let j=0;j<n;j++) {
      stats.frames++;
      const plan=adaptive?game.substeps(dt,holding):[dt];
      for (const h of plan) {
        stats.steps++;
        world.timestep=h;
        world.step();
        game.step(h,holding);
        sample?.();
      }
      world.timestep=dt;
    }
  }
  function shoot(id,p,eye,dir,power=.55,kick=false,assist=true) {
    const shot=refresh(id,p);
    const args=[shot.i,eye,dir,power,assist];
    const trace=game.preview(...args,kick);
    const {velocity,spin}=game[kick?'kick':'launch'](...args);
    shot.body.setLinvel(velocity,true);
    shot.body.setAngvel(spin,true);
    return {...shot,trace,velocity,spin};
  }
  return {world,game,dt,actors,target,find,refresh,tick,shoot,meshes,events,messages,stats};
}
