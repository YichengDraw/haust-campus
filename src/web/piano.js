/** Single-note upright. Actor frame starts at the left front corner of A0, Z up.
 * No sequencer, recorded audio, MIDI file or scheduled tune. Each strike is a user action.
 */
const W=.0235, DEPTH=.157, WHITE=52, TOTAL=.0235*52;
const whites=[], blacks=[], keys=[];
const NAMES=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'];
function defineKey(x,y,isBlack){
  const midi=21+keys.length;
  const key=Object.freeze({index:keys.length,midi,note:NAMES[midi%12]+(Math.floor(midi/12)-1),black:isBlack,x,y,frequency:440*Math.pow(2,(midi-69)/12)});
  keys.push(key);
  if(isBlack)blacks.push(key);else whites.push(key);
}
for(let i=0;i<WHITE;i++){
  defineKey((i+.5)*W,.04,false);
  const offset=i===0?0:[-.0016,.0016,null,-.0021,0,.0021,null][(i+5)%7];
  if(i<51 && offset!=null)defineKey((i+1)*W+offset,.1105,true);
}
export const PIANO_KEYS=Object.freeze(keys);
export function pianoKey(x,y) {
  if(!Number.isFinite(x)||!Number.isFinite(y)||x<-.001||x>TOTAL+.001||y<-.002||y>DEPTH+.002)return null;
  if(y>=.0648 && y<.1565){
    for (const key of blacks) if(Math.abs(key.x-x)<.00665)return key;
  }
  return whites[Math.min(51,Math.max(0,Math.floor(x/W)))];
}
const buffers=new WeakMap();
function timbre(ctx,key,velocity){
  const f=key.frequency;
  const hair=Math.min(1,Math.max(0,(key.midi-21)/87));
  const duration=1.04+3.25*Math.pow(1-hair,1.25);
  const sr=ctx.sampleRate;
  const data=ctx.createBuffer(1,Math.ceil(duration*sr),sr), arr=data.getChannelData(0);
  const stiffness=.000063+.00136*Math.pow(hair,4);
  const strike=.117+.019*Math.sin(key.midi*.623);
  const N=Math.min(19,Math.floor(.462*sr/f));
  const tau=.22+1.06*(1-hair);
  // The initial pressure wave is followed by the slower decay of paired strings.
  for(let k=1;k<=N;k++){
    const base=f*k*Math.sqrt((1+stiffness*k*k)/(1+stiffness));
    if(base>.469*sr)break;
    const amp=Math.pow(k,-1.13)*Math.sin(Math.PI*k*strike)/Math.sin(Math.PI*strike)*Math.exp(-k*(.107+.12*(1-velocity)+.085*hair));
    const phase=.17*Math.sin(k*1.8);
    const fall=Math.exp(-(1+.245*(k-1))/(sr*tau));
    const len=Math.min(arr.length,Math.ceil(6.75*tau*sr/(1+.245*(k-1))));
    const layers=(k<5 && key.midi>30)?2:1;
    for(let n=0;n<layers;n++){
      const angle=2*Math.PI*base*(1+n*.00092)/sr, c=2*Math.cos(angle);
      let prev=Math.sin(phase-angle), cur=Math.sin(phase);
      let env=amp*(n===0?1:.37);
      for(let i=0;i<len;i++){
        arr[i]+=cur*env;
        let nx=c*cur-prev;prev=cur;cur=nx;env*=fall;
      }
    }
  }
  let state=key.midi*331+1181, lp=0,peak=.00001;
  for(let i=0;i<arr.length;i++){
    const time=i/sr;
    let hit=0;
    if(time<.05){
      state=(1664525*state+1013904223)>>>0;
      lp=lp*.67+(state/2147483648-1)*.33;
      hit=.142*lp*Math.exp(-time/.0095);
    }
    const v=(arr[i]+hit)*Math.min(1,time/.0028)*Math.min(1,(duration-time)/.056);
    arr[i]=v;peak=Math.max(peak,Math.abs(v));
  }
  const norm=.31/peak;
  for(let i=0;i<arr.length;i++)arr[i]*=norm;
  return data;
}
function ring(ctx,key,vel){
  if(!ctx||ctx.state==='closed')return;
  if(ctx.state==='suspended'&&typeof ctx.resume==='function'&&!ctx.startRendering)ctx.resume().catch(()=>{});
  let item=buffers.get(ctx);
  if(!item){
    const out=ctx.createGain();out.gain.value=.77;
    const eq=ctx.createBiquadFilter();eq.type='highshelf';eq.frequency.value=5200;eq.gain.value=-2.5;
    out.connect(eq);eq.connect(ctx.destination);
    item={out,bank:new Map(),voices:[]};buffers.set(ctx,item);
  }
  const cacheKey=key.midi*2+Number(vel>.74);
  if(!item.bank.has(cacheKey)){
    if(item.bank.size>17)item.bank.delete(item.bank.keys().next().value);
    item.bank.set(cacheKey,timbre(ctx,key,vel));
  }
  const src=ctx.createBufferSource(), g=ctx.createGain(), now=ctx.currentTime;
  src.buffer=item.bank.get(cacheKey);g.gain.value=vel;
  src.connect(g);
  if(ctx.createStereoPanner){
    const pan=ctx.createStereoPanner();pan.pan.value=.33*(key.x/TOTAL-.5);g.connect(pan);pan.connect(item.out);
    src.onended=()=>{src.disconnect();g.disconnect();pan.disconnect();};
  }else{g.connect(item.out);src.onended=()=>{src.disconnect();g.disconnect();};}
  item.voices=item.voices.filter(v=>v.end>now);
  // The damper lifts for the new strike and returns on repeated input.
  for(const v of item.voices)if(v.midi===key.midi||item.voices.length>=12&&v===item.voices[0]){
    v.g.gain.cancelScheduledValues(now);v.g.gain.setTargetAtTime(0,now,.012);
    v.end=now;
  }
  item.voices.push({midi:key.midi,g,end:now+src.buffer.duration});
  src.start();
}
const prepared=new WeakMap();
function prepare(group){
  const slots=keys.map(()=>[]);
  let sceneData={slots,frame:0,active:new Map()};
  group.traverse(obj=>{
    const p=obj.geometry?.attributes?.position;
    if(!p || p.itemSize!==3)return;
    const parts=keys.map(()=>[]);let lo=1,hi=-1;
    for(let i=0;i<p.count;i++){lo=Math.min(lo,p.getZ(i));hi=Math.max(hi,p.getZ(i));}
    if(lo<-.022||hi>.017)return;
    const dark=lo>-.001&&hi>.01, light=hi<.001;
    for(let i=0;i<p.count;i++){
      const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
      let key;
      // White key bevels stop at 0.0703 of a key width. Black key bevels start at 0.1063.
      if(dark || (!light && (z>.0001 || z>-.0001 && Math.abs(x/W-Math.round(x/W))>.088 && y>.06))){
        let best=.0086;
        for(const k of blacks)if(Math.abs(x-k.x)<best){best=Math.abs(x-k.x);key=k;}
      }
      if(!key)key=whites[Math.min(51,Math.max(0,Math.floor(x/W)))];
      if(key)parts[key.index].push(i,y,z);
    }
    parts.forEach((part,j)=>{if(part.length)slots[j].push({p,part});});
  });
  prepared.set(group,sceneData);
  return sceneData;
}
export function pianoPress(group,key,velocity=.74){
  if(!group?.traverse||!key||typeof requestAnimationFrame==='undefined')return;
  const data=prepared.get(group)??prepare(group);
  if(!data.slots[key.index]?.length)return;
  data.active.set(key.index,{t:performance.now(),velocity});
  if(data.frame)return;
  function step(now){
    for(const [index,evt] of data.active){
      const dt=Math.max(0,now-evt.t),a=dt<44?Math.sin(Math.PI*.5*dt/44):dt<147?1:dt<294?.5+.5*Math.cos(Math.PI*(dt-147)/147):0;
      const angle=a*(.024+.016*evt.velocity)*(keys[index].black?.88:1), c=Math.cos(angle),sn=Math.sin(angle);
      for(const {p,part} of data.slots[index]){
        for(let j=0;j<part.length;j+=3){
          const i=part[j],y=part[j+1]-.224,z=part[j+2]+.0095;
          p.setY(i,.224+y*c-z*sn);p.setZ(i,-.0095+y*sn+z*c);
        }
        p.needsUpdate=true;
      }
      if(dt>=294)data.active.delete(index);
    }
    data.frame=data.active.size?requestAnimationFrame(step):0;
  }
  data.frame=requestAnimationFrame(step);
}
export function pianoStrike(x,y,ctx,velocity=.74,group=null){
  const key=pianoKey(x,y);if(!key)return null;
  velocity=Number.isFinite(velocity)?Math.min(1,Math.max(.04,velocity)):.74;
  if(group)pianoPress(group,key,velocity);
  if(ctx)ring(ctx,key,velocity);
  return key;
}
