// The playground uses the same SI units and Z-up axes as the rigid bodies.
// Only the launch vector is assisted. All subsequent flight and contact is live.
import { setupNet, setupCourtVisuals } from './nets.js';

// Rapier 0.19 CoefficientCombineRule. Ordinary surfaces use Max with value 0.
const AVERAGE = 0, MIN = 1;
const SURFACES = { net: .06, rim: .63, glass: .71 };
const BALLS = {
  // Quadratic drag (/m), Magnus coefficient, linear and angular damping (/s).
  basketball: { drag: .011, lift: .0031, linear: .035, angular: .37, roll: .0125, start: .019 },
  football:   { drag: .010, lift: .0043, linear: .041, angular: .52, roll: .029, start: .034 },
  pingpong:   { drag: .121, lift: .0090, linear: .024, angular: .27, roll: .014, start: .017 }
};
const clamp = (v,a,b) => Math.max(a,Math.min(v,b));
const flat = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
const lerp = (a,b,t) => a+(b-a)*t;

export function setupSportBody(body,record) {
  const ball=BALLS[record?.sport];
  if (!body || !ball) return;
  body.setLinearDamping(ball.linear);
  body.setAngularDamping(ball.angular);
  body.enableCcd(true);
  body.setSoftCcdPrediction(0);
}

export function setupSportCollider(collider,record,surface) {
  if (BALLS[record?.sport]) {
    collider.setRestitution(record.restitution);
    collider.setFriction(record.friction);
    collider.setRestitutionCombineRule(AVERAGE);
  } else if (!record && Object.hasOwn(SURFACES,surface)) {
    collider.setRestitution(SURFACES[surface]);
    collider.setRestitutionCombineRule(MIN);
    if (surface==='net') collider.setFriction(.75);
  }
}

// Sample the same local velocity for the launch preview and for Rapier.
// A loaded flow lattice already includes attenuation at the ground and walls.
function localWind(p,sky) {
  const flow=sky.flow;
  if(sky.field?.available){
    sky.field.sample(p.x,p.y,p.z,flow);
  }else{
    const indoor=p.y>47.66&&p.y<66.1&&p.z<7.66&&(Math.abs(p.x)>12.6||p.y>55.4);
    const gain=indoor?.018:Math.log1p(clamp(p.z,0,50)/.08)/Math.log1p(10/.08);
    flow.set(sky.x*gain,sky.y*gain,0);
  }
  return flow;
}

// Quadratic drag and Magnus lift act on velocity relative to moving air.
function air(v,w,b,dt,p,sky,flow=localWind(p,sky),exposure=1) {
  const x=v.x-flow.x, y=v.y-flow.y, z=v.z-flow.z;
  dt*=sky.density;
  const d=1/(1+dt*b.drag*exposure*Math.sqrt(x*x+y*y+z*z)), k=b.lift*dt;
  v.x=flow.x+(x+k*(w.y*z-w.z*y))*d;
  v.y=flow.y+(y+k*(w.z*x-w.x*z))*d;
  v.z=flow.z+(z+k*(w.x*y-w.y*x))*d;
}

export function createPlay({ THREE, world, actors, metadata, audio, notify }) {
  const V=THREE.Vector3;
  const targets=(metadata.sports??[]).filter(t=>t.kind!=='ball').map(t=>({
    ...t, center:new V(...t.p)
  }));
  const floors=[...(metadata.sportFloors??[]),...targets.filter(t=>t.kind==='table')];
  const sky={x:0,y:0,density:1,hydro:null,wet:false,field:null,flow:new V()};
  function setAir(vec,rho=1.204,hydro=null,wet=false,field=null){
    sky.x=vec.x;sky.y=vec.y;sky.density=rho/1.204;
    sky.hydro=hydro;sky.wet=!!wet;sky.field=field;
    for(const b of balls){
      if(!b.body.isSleeping()||b.held||!b.body.isEnabled())continue;
      const p=b.body.translation(), flow=localWind(p,sky);
      if (canStart(b,flow,contactExposure(b,p))) b.body.wakeUp();
    }
  }
  const score={basketball:0,football:0,pingpong:0,rally:0};
  const nets=[], balls=[], byIndex=new Map();
  actors.forEach(({record,body,group},index)=>{
    if (record.kind==='net' && group) {
      nets.push(setupNet(group,record,targets.find(t=>t.id===record.target)));
    }
    if (!body || !BALLS[record.sport]) return;
    const p=new V().copy(body.translation());
    const b={index,body,sport:record.sport,r:record.radius,model:BALLS[record.sport],
      p,v:new V(),w:new V(),prev:p.clone(),eye:p.clone(),lastVz:0,held:false};
    balls.push(b);
    byIndex.set(index,b);
  });

  const visuals=setupCourtVisuals(actors[balls[0]?.index]?.group?.parent,balls,floors);
  const dt=world.timestep, g=-world.gravity.z;
  // The tabletop is narrower than a flow voxel. A ball at rest on it
  // sees a local surface layer, unlike a freely flying ball at the same z.
  function contactExposure(b,p){
    if(b.sport!=='pingpong')return 1;
    for(const t of targets){
      if(t.kind==='table'&&Math.abs(p.z-t.center.z-b.r)<.004&&
         Math.abs(p.x-t.center.x)<t.width/2&&Math.abs(p.y-t.center.y)<t.length/2)return .078;
    }
    return 1;
  }
  function canStart(b,flow,exposure){
    const a=b.model.drag*sky.density*flow.length()*exposure;
    const support=Math.max(0,g-a*flow.z);
    return support===0||a*Math.hypot(flow.x,flow.y)>support*b.model.start;
  }

  // Only remove rolling energy at sustained contact. Rapier supplies the
  // impact, tangential slip and rebound. Scale both speeds to avoid introducing
  // slip on the next substep. Rolling resistance is expressed relative to g.
  function contact(b,h,bed){
    const {body,p,v,w,r,model}=b, flow=localWind(p,sky);
    const exposure=contactExposure(b,p);
    const speed=Math.max(Math.hypot(v.x,v.y),r*Math.hypot(w.x,w.y));
    if(speed<.009&&!canStart(b,flow,exposure)){
      if(w.x||w.y){w.x=w.y=0;body.setAngvel(w,false)}
      v.x=v.y=0;
      return;
    }
    air(v,w,model,h,p,sky,flow,exposure);
    const after=Math.max(Math.hypot(v.x,v.y),r*Math.hypot(w.x,w.y));
    const puddle=bed?clamp(bed.depth/r,0,.86):0;
    const snow=bed?clamp(bed.snow/r,0,1):0;
    const rolling=g*(model.roll+.042*puddle+.125*snow);
    const viscous=Math.min(3.1,5.2*puddle+2.3*snow);
    const f=Math.max(0,1-h*rolling/Math.max(after,1e-8))*Math.exp(-h*viscous);
    v.x*=f; v.y*=f; w.x*=f; w.y*=f;
    body.setAngvel(w,false);
  }

  const previewStride=Math.round(.05/dt);
  const gravityOffset=.5*g*dt*dt*(1+1/world.numSolverIterations);
  // Semi-implicit Euler on Rapier's solver substeps. Damping is applied to
  // the final velocity once per world step. Contacts are deliberately absent.
  function predict(b,p,v,w,n,points) {
    const q=p.clone(), speed=v.clone(), spin=w.clone();
    const lin=1/(1+b.model.linear*dt), ang=1/(1+b.model.angular*dt);
    if (points) points.push(q.clone());
    for (let i=1;i<=n;i++) {
      q.addScaledVector(speed,dt);
      q.z-=gravityOffset;
      speed.z-=g*dt;
      speed.multiplyScalar(lin);
      spin.multiplyScalar(ang);
      air(speed,spin,b.model,dt,q,sky);
      if (points) {
        if (q.z<=b.r+.018 && speed.z<0) break;
        if (i%previewStride===0 || i===n) points.push(q.clone());
      }
    }
    return q;
  }

  // Solve a requested time of flight with a short shooting iteration, taking
  // drag and spin into account. The chosen time controls the entry angle.
  function arc(b,p,end,seconds,rotation) {
    const frames=Math.max(2,Math.round(seconds/dt)), time=frames*dt;
    const offset=end.clone().sub(p);
    const spin=new V(offset.y,-offset.x,0).normalize().multiplyScalar(rotation);
    const velocity=offset.clone().divideScalar(time);
    velocity.z+=.5*g*time;
    const gain=(1+.53*b.model.drag*offset.length())/time;
    for (let j=0;j<6;j++) {
      const miss=predict(b,p,velocity,spin,frames);
      miss.sub(end);
      if (miss.lengthSq()<1e-7) break;
      velocity.addScaledVector(miss,-gain);
    }
    return {velocity,spin,frames};
  }

  function aimHoop(b,p,eye,dir,power,t) {
    const c=t.center, to=c.clone().sub(eye), range=to.length();
    const alignment=to.dot(dir)/range;
    const d=flat(p,c);
    if (d<.43 || d>11.5 || eye.z>c.z+.35 || p.y*t.facing[1]<c.y*t.facing[1]-.23 ||
        alignment<Math.cos(.097+.26/range)) return null;
    // A softly lofted near shot and a flatter long shot. A slight aiming
    // error remains visible in the point of entry, especially left/right.
    const end=c.clone(), lateral=clamp(dir.x*to.y-dir.y*to.x,-1,1)*.037;
    end.x+=to.y/range*lateral;
    end.y-=to.x/range*lateral;
    const dz=end.z-p.z;
    const time=Math.sqrt(2*(Math.max(.1,dz)+Math.max(1.29,d*(1.29-.36*power)))/g);
    const shot=arc(b,p,end,time,10+8*power);
    if (shot.velocity.length()>7.10+6.9*power) return null;
    return shot;
  }

  function aimGoal(b,p,eye,dir,power,t,kick) {
    const c=t.center, nx=t.normal[0], depth=(p.x-c.x)*nx;
    if (depth<.45 || depth>36 || dir.x*nx>-.29 || eye.z>3.1) return null;
    const ray=(c.x-eye.x)/dir.x;
    if (ray<=0) return null;
    const side=eye.y+ray*dir.y-c.y, height=eye.z+ray*dir.z-c.z;
    if (Math.abs(side)>t.width/2+.045*ray || height<-.55-.09*ray || height>t.height+.24+.052*ray) return null;
    const end=c.clone();
    end.y+=clamp(.78*side,-1.24,1.24);
    end.z+=clamp(.12+.76*height,.27,1.73);
    const d=flat(p,end), horizontal=kick?8.2+power*15:5.8+power*8.5;
    const time=Math.max(.17,d/horizontal*(1+.006*d));
    if (time>2.15) return null;
    const shot=arc(b,p,end,time,kick?4+11*power:8);
    if (shot.velocity.length()>(kick?10+19*power:8+10*power)) return null;
    return shot;
  }

  function tableAt(p,eye,dir,t) {
    const c=t.center, side=Math.sign(eye.y-c.y);
    return side && (p.y-c.y)*side>.015 && Math.abs(p.x-c.x)<1.42 &&
      Math.abs(p.y-c.y)<2.65 && p.z>c.z && p.z<c.z+1.55 &&
      Math.abs(eye.x-c.x)<2.1 && Math.abs(eye.y-c.y)<3.8 &&
      (c.y-eye.y)*dir.y>0 && dir.y*side<-.42;
  }

  function aimTable(b,p,eye,dir,power,t) {
    if (!tableAt(p,eye,dir,t)) return null;
    const c=t.center, side=Math.sign(eye.y-c.y);
    const end=c.clone();
    end.z+=b.r;
    end.y-=side*(.49+.48*power);
    const ray=(end.y-eye.y)/dir.y;
    const offset=eye.x+ray*dir.x-c.x;
    if (Math.abs(offset)>1.25 || dir.z>.30) return null;
    end.x+=clamp(.64*offset,-.56,.56);
    const time=.505+.066*(flat(p,end)-1.7)-power*.136;
    return arc(b,p,end,Math.max(p.z<c.z+.22?.445:.375,time),-15-25*power);
  }

  // Allow a player to start a return just before the first bounce on
  // their side. The cue anticipates the strike. Only a real rebound can
  // trigger it, and the solver uses the actual ball position at contact.
  function receiving(b,eye,dir){
    const q=b.table;
    return q?.phase==='receive'&&!q.bounces&&q.elapsed>.29&&q.elapsed<.69&&
      tableAt(b.p,eye,dir,q.t)&&q.side===Math.sign(eye.y-q.t.center.y);
  }
  function plan(index,eye,dir,power,assist,kick,anticipate=false) {
    const b=byIndex.get(index);
    if (!b) return null;
    const p=new V().copy(b.body.translation());
    if(anticipate&&assist&&kick&&receiving(b,eye,dir))p.copy(b.table.contact);
    power=clamp(power,0,1);
    if (assist) for (const t of targets) if (t.sport===b.sport) {
      const aim=t.kind==='hoop'?aimHoop:t.kind==='goal'?aimGoal:aimTable;
      const shot=aim(b,p,eye,dir,power,t,kick);
      if (shot) return {...shot,target:t.id,p};
    }
    const tiny=b.sport==='pingpong', foot=b.sport==='football';
    const speed=tiny?2.5+7*power : kick?(foot?6+18*power:4+9*power) : (foot?4+10*power:4.9+10.7*power);
    const velocity=dir.clone().normalize();
    if (kick && !tiny) velocity.z=Math.max(.075,velocity.z+.20*power);
    velocity.normalize().multiplyScalar(speed);
    const spin=new V(dir.y,-dir.x,0).normalize().multiplyScalar((tiny?-33:13)*(.61+.78*power));
    return {p,velocity,spin,target:null,frames:Math.round((tiny?.9:1.6)/dt)};
  }

  function preview(index,eye,dir,power,assist=true,kick=false) {
    const shot=plan(index,eye,dir,power,assist,kick,true);
    if (!shot) return null;
    const points=[];
    const b=byIndex.get(index);
    if(visuals&&b.sport==='pingpong'){
      const table=targets.find(t=>t.kind==='table'&&tableAt(shot.p,eye,dir,t));
      if(table)visuals.prepare(shot.p,table,Math.sign(eye.y-table.center.y),power);
    }
    predict(b,shot.p,shot.velocity,shot.spin,shot.frames,points);
    visuals?.aim(points.at(-1),shot.target&&targets.find(t=>t.id===shot.target));
    return {points,target:shot.target};
  }

  function clearFlight(b) {
    b.entry=null;
    b.upward=null;
    b.throat=null;
    b.counted=false;
    b.floorZ=-Infinity;
    if (b.table) score.rally=0;
    b.table=null;
  }

  // Rapier can leave a sphere overlapping a surface for one integration
  // interval. Clamp only the drawn centre, never its physical state.
  function displayZ(index,p) {
    const b=byIndex.get(index);
    return b && !b.held ? Math.max(p.z,b.floorZ??-Infinity) : p.z;
  }

  // Split only the frame containing a descending impact on an authored
  // playing surface. The analytic prediction matches Rapier's symplectic
  // gravity advance; Rapier alone applies contact impulses and friction.
  // A small overlap inside the solver slop avoids intermittent contact from
  // 32-bit rounding. Close simultaneous arrivals share the same split.
  function substeps(h,holdingIndex=-1) {
    const times=[];
    const a=gravityOffset/(dt*dt), minStep=.00026;
    for (const {index,body,r} of balls) {
      if (index===holdingIndex || !body.isEnabled() || body.isSleeping()) continue;
      const p=body.translation(), v=body.linvel(), speed=-v.z;
      if (speed<.35) continue;
      for (const {p:[x,y,z],width,length} of floors) {
        const gap=p.z-z-r;
        // Within the predictive-contact band a second tiny step would
        // consume the bounce twice. Let the ordinary solver take it.
        if (gap<=.002 || gap>=speed*h+a*h*h) continue;
        const t=2*(gap+.00015)/(Math.sqrt(speed*speed+4*a*(gap+.00015))+speed);
        if (t>h-minStep || Math.abs(p.x+v.x*t-x)>width/2 ||
            Math.abs(p.y+v.y*t-y)>length/2) continue;
        times.push(Math.max(t,minStep));
      }
    }
    if (!times.length) return [h];
    const parts=[];
    let previous=0;
    for (const t of times.sort((a,b)=>a-b)) {
      if (t-previous<minStep) continue;
      parts.push(t-previous);
      previous=t;
    }
    parts.push(h-previous);
    return parts;
  }

  function fire(index,eye,dir,power,assist,kick) {
    const shot=plan(index,eye,dir,power,assist,kick);
    if (!shot) return null;
    const b=byIndex.get(index);
    const {p,velocity,spin}=shot;
    const table=b.sport==='pingpong' && targets.find(t=>t.kind==='table' && tableAt(p,eye,dir,t));
    visuals?.release();
    if(table&&assist&&kick&&receiving(b,eye,dir)){
      b.table.pending={eye:eye.clone(),dir:dir.clone(),power};
      return {velocity:b.v.clone(),spin:b.w.clone()};
    }
    const continuing=table && b.table?.t===table && b.table.phase==='receive' && b.table.bounces===1;
    const rally=continuing?score.rally:0;
    clearFlight(b);
    b.eye.copy(eye);
    b.prev.copy(p);
    b.lastVz=velocity.z;
    b.held=false;
    if (table) {
      score.rally=rally;
      visuals?.strike(p,table,Math.sign(eye.y-table.center.y),power);
      b.table={t:table,side:Math.sign(eye.y-table.center.y),phase:'out',bounces:0,crossed:false,elapsed:0};
    }
    return {velocity,spin};
  }

  function basket(b,t,h) {
    const c=t.center, {prev:a,p,v}=b, z=p.z-c.z;
    if (b.throat===t) {
      // The narrowing mesh absorbs horizontal speed after the ball clears the rim.
      if (z<-.53 || v.z>=0 || flat(p,c)>.38) b.throat=null;
      else {
        const pull=Math.exp(-17*h);
        v.x=v.x*pull+(c.x-p.x)*h*39;
        v.y=v.y*pull+(c.y-p.y)*h*39;
        v.z*=Math.exp(-3.2*h);
      }
    }
    if (b.counted || Math.abs(z)>1 || flat(p,c)>1) return;
    if ((a.z>c.z)!==(p.z>c.z)) {
      const f=(c.z-a.z)/(p.z-a.z);
      const gap=Math.hypot(lerp(a.x,p.x,f)-c.x,lerp(a.y,p.y,f)-c.y);
      if (gap<=t.radius-b.r+.011) {
        if (a.z<=c.z) b.upward=t;
        else if (b.upward!==t) b.entry=t;
      }
    }
    if (b.entry!==t) return;
    if (v.z>0 || flat(p,c)>t.radius+.035) b.entry=null;
    else if (z<=-b.r) {
      b.throat=t;
      b.entry=null;
      b.counted=true;
      const three=flat(b.eye,c)>6.775 || Math.abs(b.eye.x-c.x)>6.625;
      score.basketball+=three?3:2;
      audio?.effect('swish',clamp(-v.z/5,.54,1.27));
      notify?.((three?'三分命中！':'投篮命中！')+'  篮球 '+score.basketball+' 分');
    }
  }

  function goal(b,t) {
    const {prev:a,p}=b, c=t.center, nx=t.normal[0];
    const before=(a.x-c.x)*nx, now=(p.x-c.x)*nx;
    // The whole ball must clear the far edge of the 94 mm painted line.
    if (before>=0 && now<0) {
      const f=before/(before-now);
      const y=lerp(a.y,p.y,f)-c.y, z=lerp(a.z,p.z,f)-c.z;
      if (Math.abs(y)<=t.width/2-b.r+.006 && z>=b.r-.014 && z<=t.height-b.r+.006) b.entry=t;
    }
    if (b.entry!==t) return;
    if (now>0) b.entry=null;
    else if (now<=-b.r-.047) {
      b.entry=null;
      b.counted=true;
      score.football++;
      audio?.effect('net',clamp(Math.abs(b.v.x)/10,.58,1.25));
      notify?.('进球！  足球 '+score.football+' 球');
    }
  }

  function rally(b,h) {
    const q=b.table, c=q.t.center, side=q.side;
    const {p,prev,v}=b;
    q.elapsed+=h;
    const dist=(p.y-c.y)*side, z=p.z-c.z, x=p.x-c.x;
    if (z<-.03 || Math.abs(dist)>2.49 || Math.abs(x)>1.4 || q.elapsed>1.75) {
      clearFlight(b);
      return;
    }
    if (q.phase==='reply') {
      if (q.elapsed<.117) {
        if(visuals){
          const rem=.117-q.elapsed, at=p.clone().addScaledVector(v,rem);
          at.z-=.5*g*rem*rem;
          visuals.ready(at,q.t,-side,q.elapsed/.117);
        }
        return;
      }
      visuals?.strike(p,q.t,-side,.66,true);
      // A virtual practice partner volleys from the actual rebound position.
      const end=c.clone();
      end.x+=.23*Math.sin(score.pingpong*1.91);
      end.y+=side*.85;
      end.z+=b.r;
      const hit=arc(b,p,end,.63,-16);
      v.copy(hit.velocity);
      b.w.copy(hit.spin);
      b.body.setAngvel(hit.spin,true);
      q.contact=end.clone().addScaledVector(hit.velocity,.046);
      q.contact.z=end.z+.123;
      q.phase='receive';
      q.bounces=0;
      q.elapsed=0;
      audio?.impact('pingpong',4.1);
      return;
    }
    if (q.phase==='receive'&&q.pending) {
      const {eye,dir,power}=q.pending;
      if (q.bounces===1&&q.elapsed-q.onTable>=.051) {
        const shot=fire(b.index,eye,dir,power,true,true);
        if(shot){
          v.copy(shot.velocity);b.w.copy(shot.spin);
          b.body.setAngvel(shot.spin,true);
          audio?.impact('pingpong',v.length());
        }
        return;
      }
      if(visuals)visuals.prepare(q.contact,q.t,q.side,power*clamp((.689-q.elapsed)*5,.05,1));
    }
    if (q.phase==='out' && dist<=0 && (prev.y-c.y)*side>0) {
      const u=(c.y-prev.y)/(p.y-prev.y);
      q.crossed=lerp(prev.z,p.z,u)>=c.z+q.t.netHeight+b.r-.005 &&
        Math.abs(lerp(prev.x,p.x,u)-c.x)<q.t.width/2+.1525;
    }
    const bounce=b.lastVz<-.20 && v.z>.15 && z<b.r+.11 &&
      Math.abs(x)<q.t.width/2+.01 && Math.abs(dist)<q.t.length/2+.01;
    if (!bounce) return;
    if (q.phase==='receive') {
      if (dist<=0 || ++q.bounces>1) clearFlight(b);
      else q.onTable=q.elapsed;
    } else if (q.crossed && dist<0) {
      q.phase='reply';
      q.elapsed=0;
      score.pingpong++;
      score.rally++;
      notify?.('乒乓球落台 · 连续 '+score.rally+' 板');
    } else clearFlight(b);
  }

  function step(h,holdingIndex=-1) {
    for (const b of balls) {
      const {body,p,v,w,prev}=b;
      p.copy(body.translation());
      v.copy(body.linvel());
      if (!body.isEnabled() || b.index===holdingIndex || b.held || p.distanceToSquared(prev)>(48*h)**2) {
        clearFlight(b);
        b.held=b.index===holdingIndex;
        b.eye.copy(p);
      } else if (!body.isSleeping()) {
        const oldFloor=b.floorZ;
        b.floorZ=-Infinity;
        for (const floor of floors) {
          const [x,y,z]=floor.p;
          if (p.z>z+b.r+.25 || p.z<z-.05 || Math.abs(p.x-x)>floor.width*.5 ||
              Math.abs(p.y-y)>floor.length*.5) continue;
          if (prev.z>=z+b.r-.003 || oldFloor===z+b.r) b.floorZ=z+b.r;
        }
        w.copy(body.angvel());
        const bed=sky.wet&&sky.hydro&&p.z<b.r+.05&&p.y<47.6?sky.hydro.sample(p.x,p.y):null;
        const gap=p.z-b.floorZ;
        const grounded=(gap>=-.007&&gap<.0012)||(p.z-b.r>=-.005&&p.z-b.r<=.004);
        if(grounded&&Math.abs(v.z)<.095) contact(b,h,bed);
        else air(v,w,b.model,h,p,sky);
        if(bed&&b.lastVz<-.54&&v.z>.13){
          sky.hydro.disturb(p.x,p.y,Math.min(.54,-b.lastVz*.115));
          const damp=Math.exp(-Math.min(.46,.51*bed.depth/b.r+.86*bed.snow/b.r));
          v.x*=damp;v.y*=damp;v.z*=damp;
        }
        if (b.sport==='basketball') {
          for (const t of targets) if (t.kind==='hoop') basket(b,t,h);
        } else if (b.sport==='football' && !b.counted) {
          for (const t of targets) if (t.kind==='goal') goal(b,t);
        } else if (b.table) rally(b,h);
        body.setLinvel(v,false);
      }
      prev.copy(p);
      b.lastVz=v.z;
    }
    for (const tick of nets) tick(h,balls);
    visuals?.step(h);
  }

  function reset() {
    score.basketball=score.football=score.pingpong=score.rally=0;
    for (const b of balls) {
      clearFlight(b);
      b.held=false;
      b.prev.copy(b.body.translation());
      b.eye.copy(b.prev);
      b.lastVz=0;
    }
    for (const tick of nets) tick.reset?.();
    visuals?.reset();
  }

  return {
    score,step,reset,preview,displayZ,substeps,setAir,
    launch:(i,eye,dir,power,assist=true)=>fire(i,eye,dir,power,assist,false),
    kick:(i,eye,dir,power,assist=true)=>fire(i,eye,dir,power,assist,true)
  };
}
