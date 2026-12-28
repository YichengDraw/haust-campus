// Compare the very first impact across release heights and solver rates.
import {court,V} from './ball_world.mjs';
import assert from 'node:assert/strict';

const percentile=(a,f)=>a.slice().sort((x,y)=>x-y)[Math.round((a.length-1)*f)];
for (const hz of [60,120]) for (const adaptive of [false,true]) {
  const {world,refresh,tick,target,game,stats}=court(false,hz,adaptive);
  for (const id of ['ball01','ball03','ball05']) {
    const record=target(id), small=id==='ball05', base=small?.778:.018;
    const min=small?.18:.5, max=small?.85:2.5;
    const planeZ=base+record.radius;
    const raw=[],drawn=[],e=[],speeds=[],energy=[];
    for (let j=0;j<41;j++) {
      const height=min+(max-min)*j/40;
      const p=new V(...record.p);
      p.z=height+planeZ;
      const {body,i}=refresh(id,p);
      let peak=0,depth=0,visibleDepth=0,incoming=0,outgoing=0;
      let rise=false;
      function sample() {
        const q=body.translation(), z=q.z-planeZ;
        depth=Math.max(depth,-z);
        visibleDepth=Math.max(visibleDepth,planeZ-game.displayZ(i,q));
        const vz=body.linvel().z;
        incoming=Math.max(incoming,-vz);
        outgoing=Math.max(outgoing,vz);
      }
      for (let k=0;k<2*hz;k++) {
        tick(1,-1,sample);
        const z=body.translation().z-planeZ;
        if (body.linvel().z>0) rise=true;
        if (rise) {
          peak=Math.max(peak,z);
          if (body.linvel().z<0) break;
        }
      }
      raw.push(depth*1000);
      drawn.push(visibleDepth*1000);
      e.push(Math.sqrt(peak/height));
      speeds.push(outgoing/incoming);
      energy.push(peak/height);
    }
    const summary=list=>[0,.5,.95,1].map(f=>percentile(list,f).toFixed(3)).join('/');
    console.log(hz,adaptive?'split':'base',record.sport,'min/median/p95/max | depth (mm)',summary(raw),
      '| display (mm)',summary(drawn),'| rebound sqrt(h1/h0)',summary(e),
      '| v_out/v_in',summary(speeds),'| energy h1/h0',summary(energy));
    assert(Math.max(...drawn)<.02);
    if (adaptive) {
      assert(Math.max(...raw)<2);
      assert(Math.max(...energy)<1);
      assert(Math.min(...speeds)>.4);
    }
  }
  console.log(hz,adaptive?'split':'base',stats);
  world.free();
}
