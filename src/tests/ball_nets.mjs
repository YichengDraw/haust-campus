// Test physical shot -> original mesh deformation -> rest and immediate reset.
import {court,V} from './ball_world.mjs';
import assert from 'node:assert/strict';

for (const hz of [60,120]) {
  const {game,world,tick,shoot,target,meshes,stats}=court(true,hz);
  function offset(id) {
    let max=0;
    for (const {id:key,rest,g} of meshes) if (id===key) {
      const a=g.attributes.position.array;
      for(let i=0;i<a.length;i+=3) {
        max=Math.max(max,(a[i]-rest[i])**2+(a[i+1]-rest[i+1])**2+(a[i+2]-rest[i+2])**2);
      }
    }
    return Math.sqrt(max);
  }
  for(const id of ['hoop_s','hoop_n','goal_w','goal_e']) {
    const t=target(id), goal=t.kind==='goal';
    let smallest=Infinity, largest=0, settle=0;
    for(const power of [.25,.6,.95]) {
      const eye=new V(...t.p);
      eye.z=1.598;
      if (goal) eye.x+=t.normal[0]*8.9;
      else eye.y+=t.facing[1]*4.7;
      const dir=new V(...t.p);
      if (goal) dir.z+=1.12;
      dir.sub(eye).normalize();
      const p=eye.clone().addScaledVector(dir,.82);
      p.z=goal?.122:p.z-.19;
      const {body}=shoot(goal?'ball03':'ball01',p,eye,dir,power,goal);
      let peak=0;
      for (let j=0;j<Math.ceil(hz*1.72);j++) {
        tick();
        if (j%2===0) peak=Math.max(peak,offset(id));
      }
      largest=Math.max(largest,peak);
      smallest=Math.min(smallest,peak);
      assert.equal(game.score[t.sport],goal?1:2);
      if (power===.6) {
        assert(offset(id)>0,'net should still be moving before immediate reset');
      } else {
        tick(3*hz);
        settle=Math.max(settle,offset(id));
      }
      assert(Number.isFinite(body.translation().z));
      game.reset();
      assert.equal(offset(id),0);
    }
    console.log(hz,id,'peak m',smallest.toFixed(3),largest.toFixed(3),'rest m',settle.toFixed(5));
    assert(largest>0 && largest<.61 && settle<.001);
  }
  console.log(hz,stats);
  world.free();
}
