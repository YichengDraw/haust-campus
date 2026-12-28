import {court,V} from './ball_world.mjs';
import assert from 'node:assert/strict';

const hz=Number(process.argv[2]||60);
const {game,world,tick:advance,refresh,shoot,target,events}=court(false,hz);
const tick=(n=1,i)=>advance(n*hz/60,i);
const c=id=>new V(...target(id).p);
const held=(eye,dir)=>eye.clone().addScaledVector(dir,.82).add(new V(0,0,-.19));
const rounds={};
let sqMax=0;
function fly(id,targetID,eye,dir,kick,charge,start) {
  const shot=shoot(id,start??held(eye,dir),eye,dir,charge,kick);
  const {trace,body}=shot;
  assert.equal(trace.target,targetID,'Unexpected assist target '+JSON.stringify({targetID,eye,dir,charge}));
  assert.equal(game.score.basketball+game.score.football+game.score.pingpong,0);
  // Sample after the same 50 ms as each unoccluded preview point.
  for (let k=1;k<trace.points.length-2;k++) {
    tick(3);
    const q=trace.points[k];
    sqMax=Math.max(sqMax,q.distanceToSquared(body.translation()));
  }
  tick(18);
  return shot;
}

for (const tid of ['hoop_s','hoop_n']) {
  const z=c(tid), f=target(tid).facing[1];
  let n=0;
  for (const a of [0,.78,-.78,1.48,-1.48]) for (const [d,power] of [[1.65,.2],[3.1,.5],[4.55,.7],[6.8,.65],[8,1]]) {
    const eye=new V(z.x+d*Math.sin(a),z.y+f*d*Math.cos(a),1.598);
    const dir=z.clone().sub(eye).normalize();
    fly('ball01',tid,eye,dir,false,power);
    assert.equal(game.score.basketball,d>6.775?3:2,tid+' angle '+a+' distance '+d);
    tick(85);
    assert.equal(events.length,1);
    assert.equal(events[0][0],'swish');
    n++;
  }
  rounds[tid]=n;
  const p=z.clone();
  p.z-=.45;
  refresh('ball01',p,new V(0,0,4));
  tick(90);
  assert.equal(game.score.basketball,0,'upward passage');
  p.z=z.z+.5;
  p.x+=.234;
  const {body}=refresh('ball01',p,new V(0,0,-1));
  let vz=0;
  for(let k=0;k<28;k++) {tick();vz=Math.max(vz,body.linvel().z);}
  assert(vz>.2,'rim contact');
  assert.equal(game.score.basketball,0,'rim graze');
  const reversed=z.clone(); reversed.z+=.42;
  const back=refresh('ball02',reversed,new V(0,-f*5,0));
  tick(5);
  assert(back.body.linvel().y*f>.35,'backboard');
}

for (const tid of ['goal_w','goal_e']) {
  const z=c(tid), nx=target(tid).normal[0];
  let n=0;
  for (const side of [0,-.44,.44]) for (const [d,power] of [[2.6,.35],[7.2,.31],[12,.49],[19.2,.62],[26,1]]) {
    const eye=new V(z.x+nx*d,z.y+d*side,1.598);
    const dir=z.clone().add(new V(0,.47,.93)).sub(eye).normalize();
    const start=held(eye,dir);
    start.z=z.z+.104;
    fly('ball03',tid,eye,dir,true,power,start);
    assert.equal(game.score.football,1,tid+' side '+side+' distance '+d);
    tick(105);
    assert.equal(events.length,1);
    assert.equal(events[0][0],'net');
    n++;
  }
  rounds[tid]=n;
  for(const [x,y,h,speed,expected] of [[.46,0,.105,3,1],[.4,1.54,.4,6,0],
      [.4,0,2.39,6,0],[-.4,0,.35,-4,0],[.5,1.84,.4,10,0]]) {
    refresh('ball04',z.clone().add(new V(nx*x,y,h)),new V(-speed*nx,0,0));
    tick(32);
    assert.equal(game.score.football,expected,'goal plane '+[x,y,h,speed]);
  }
  const {i}=refresh('ball03',z.clone().add(new V(nx*.38,0,.60)),new V(-nx*6,0,0));
  tick(11,i);
  assert.equal(game.score.football,0,'held goal');
  refresh('ball03',z.clone().add(new V(nx*.13,0,.60)),new V(-nx*3,0,0));
  tick(4);
  assert.equal(game.score.football,0,'partial crossing');
  tick(4);
  assert.equal(game.score.football,1,'full crossing');
}

for (const tid of ['table_1','table_2','table_3','table_4']) {
  const z=c(tid);
  let n=0;
  for (const side of [-1,1]) for (const power of [.23,.52,.95]) {
    const eye=new V(z.x+.17,z.y+1.9*side,1.598);
    const dir=z.clone().sub(eye).normalize();
    const {body,i}=fly('ball05',tid,eye,dir,false,power);
    assert.equal(game.score.pingpong,1,'failed to land '+[tid,side,power]);
    assert.equal(game.score.rally,1);
    assert.equal(events[0][0],'pingpong','return stroke');
    assert(body.linvel().y*side>0,'return direction');
    let returned=false;
    for(let k=0;k<68;k++) {
      tick();
      if((body.translation().y-z.y)*side>.86 && body.linvel().z>.1) {
        const shot=game.kick(i,eye,dir,.55);
        body.setLinvel(shot.velocity,true);
        body.setAngvel(shot.spin,true);
        returned=true;
        break;
      }
    }
    assert(returned,'return did not bounce on player side '+[tid,side,power]);
    tick(40);
    assert.equal(game.score.rally,2,'rally dropped '+[tid,side,power]);
    assert.equal(game.score.pingpong,2);
    tick(170);
    assert.equal(game.score.rally,0,'rally timed out');
    n++;
  }
  rounds[tid]=n;
}
assert(Math.sqrt(sqMax)<.012,'free-flight deviation '+Math.sqrt(sqMax));
const eye=new V(18,9.9,1.598), dir=c('hoop_s').sub(eye).normalize();
const unassisted=shoot('ball01',held(eye,dir),eye,dir,.55,false,false);
assert.equal(unassisted.trace.target,null);
assert(unassisted.velocity.normalize().angleTo(dir)<1e-6);
assert.equal(game.preview(-1,eye,dir,.2),null);
assert.equal(game.kick(-1,eye,dir,.2),null);
const misaligned=new V(1,0,0);
assert.equal(game.preview(unassisted.i,eye,misaligned,.8).target,null);
// Start with both table balls at their actual authored resting positions.
// Feed a new swing from the player only after the opponent's reply bounces.
let longRallies=0;
for (const [id,tid] of [['ball05','table_1'],['ball06','table_3']]) {
  const p=c(id), z=c(tid), side=Math.sign(p.y-z.y);
  const eye=new V(z.x,z.y+side*2,1.598), dir=z.clone().sub(eye).normalize();
  for (const power of [.1,.5,1]) {
    const {body,i}=shoot(id,p,eye,dir,power,true);
    for (let k=0;k<22*60 && game.score.rally<13;k++) {
      tick();
      const q=body.translation(), v=body.linvel(), dist=(q.y-z.y)*side;
      if (dist>1.01 && dist<1.38 && v.z>.2 && v.y*side>0 && q.z>z.z+.09) {
        const next=game.kick(i,eye,dir,power);
        body.setLinvel(next.velocity,true);
        body.setAngvel(next.spin,true);
      }
    }
    assert.equal(game.score.rally,13,'long table rally '+[id,power]);
    longRallies++;
  }
}
game.reset();
assert.deepEqual(game.score,{basketball:0,football:0,pingpong:0,rally:0});
console.log(hz,'shots',rounds,'13-shot rallies',longRallies,'peak preview error (mm)',(Math.sqrt(sqMax)*1000).toFixed(2));
world.free();
