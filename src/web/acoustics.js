/**
 * Original environmental Foley for the Xiyuan campus, generated locally.
 * No sample downloads, audio input, timers, worklets or external libraries.
 * Distances are metres, dt is seconds, impact speed is normal speed in m/s.
 */
const TAU = 2*Math.PI;
const RATE = 24000;
const clamp = (v, lo=0, hi=1) => Math.min(hi, Math.max(lo, Number.isFinite(v) ? v : 0));
const mix = (a,b,t) => a+(b-a)*t;
const rnd = (a,b) => mix(a,b,Math.random());
const coef = f => 1-Math.exp(-TAU*Math.min(f,10900)/RATE);
function randomStream() {
  let seed = Math.floor(Math.random()*4294967295) | 1;
  return () => {
    seed ^= seed<<13; seed ^= seed>>>17; seed ^= seed<<5;
    return seed/2147483648;
  };
}

// Transients are combined into a single mono buffer. A body is an ensemble of
// independently decaying, inharmonic modes. Surface contact excites filtered
// friction noise and individual grains. All envelopes begin and end at zero.
class Sound {
  constructor(seconds) {
    this.samples = new Float32Array(Math.ceil(seconds*RATE));
    this.random = randomStream();
  }
  // Decay is the time to lose 60 dB of amplitude, in seconds.
  mode(t, f, decay, weight, bend=0, attack=.00045) {
    const a=this.samples, n=Math.min(a.length-Math.round(t*RATE),Math.ceil(decay*RATE));
    const start=Math.round(t*RATE), rise=Math.max(1,attack*RATE);
    const loss=Math.exp(-6.90776/(RATE*decay)), drift=Math.exp(-17/(RATE*decay));
    const w=f*TAU/RATE;
    let phase=0, env=weight, motion=bend;
    for(let j=0;j<n;j++) {
      a[start+j]+=Math.sin(phase)*env*Math.min(1,j/rise);
      phase+=w*(1+motion); motion*=drift; env*=loss;
    }
  }
  modes(t, rows, level=1, scale=1, length=1) {
    for (const [freq, decay, vol, bend] of rows)
      this.mode(t, freq*scale*rnd(.985,1.015), decay*length, vol*level, bend);
  }
  // High-pass followed by two low-pass poles, with optional porous/rough contact.
  rub(t,duration,level,lo,hi,peak=.055,shape=2.65,grain=0) {
    const a=this.samples, draw=this.random, start=Math.round(t*RATE);
    const n=Math.min(a.length-start,Math.ceil(duration*RATE));
    if(n<2 || !level) return;
    const L=coef(lo), H=coef(hi);
    // Compensate for the bandwidth of the low-pass so bass has weight.
    const gain=level*Math.sqrt((2-H)/H)*1.6;
    const attack=Math.max(1,n*peak), release=Math.max(1,n-attack-1);
    let slow=0, mid=0, tap=0, rough=1;
    const power=Math.max(1,Math.min(4,Math.floor(shape))), blend=clamp(shape-power);
    for(let j=0;j<n;j++) {
      const value=draw();
      slow+=L*(value-slow); mid+=H*(value-slow-mid); tap+=H*(mid-tap);
      if (grain) rough += .085*(1+grain*draw()*3-rough);
      const x=Math.max(0,(n-1-j)/release);
      const base=power===1?x:power===2?x*x:power===3?x*x*x:x*x*x*x;
      const e=j<attack ? j/attack : base*(1-blend+blend*x);
      a[start+j]+=tap*gain*rough*e;
    }
  }
  scatter(t,duration,count,amplitude,lo,hi,grain=.01) {
    for(let k=0;k<count;k++) {
      const u=Math.random();
      this.rub(t+u*duration,grain*rnd(.42,1.55),amplitude*rnd(.4,1.2)*(1-.58*u),
               lo*rnd(.67,1.14),hi*rnd(.7,1.2),.045,2.3,.47);
    }
  }
  // Short glide with random flutter for hinge friction, rubber and distant birds.
  rasp(t,d,f0,f1,level,flutter=.086,rough=.28) {
    const a=this.samples, draw=this.random, start=Math.round(t*RATE);
    let phase=0, y=0, amplitude=0;
    const n=Math.min(a.length-start,Math.ceil(d*RATE));
    for(let j=0;j<n;j++) {
      const u=j/n;
      y+=.017*(draw()-y); amplitude+=.06*(draw()-amplitude);
      phase+=TAU/RATE*mix(f0,f1,u*(2-u))*(1+y*flutter*6+.017*Math.sin(24*u));
      const env=Math.min(1,u*13)*(1-u*u)*Math.min(1,(1-u)*8);
      a[start+j]+=level*env*(1+rough*amplitude*3)*(Math.sin(phase)+.12*Math.sin(2*phase+y));
    }
  }
  buffer(ctx, amplitude) {
    const a=this.samples, n=a.length;
    // DC rejection and very short edge taper. Preserve relative transient dynamics.
    let acc=0, pk=1e-6;
    for(let i=0;i<n;i++) {
      acc+=.0052*(a[i]-acc);
      const v=(a[i]-acc)*Math.min(1,i/6,(n-i-1)/76);
      a[i]=v; pk=Math.max(pk,Math.abs(v));
    }
    const trim=amplitude/pk;
    const out=ctx.createBuffer(1,n,RATE), channel=out.getChannelData(0);
    for(let i=0;i<n;i++) channel[i]=a[i]*trim;
    return out;
  }
}

// [peak at a firm impact, duration, noise floor, cutoff, noise duration, resonances]
// Relative mode amplitudes and decay are design parameters, not measured responses.
const OBJECTS = {
  basketball: [.54,.41,165,2870,.055,[
    [83,.195,.44,.44],[131,.23,.69,.24],[199,.267,.84,.108],[407,.109,.22,-.08],[791,.077,.08]]],
  football: [.46,.26,190,2050,.067,[
    [77,.139,.76,.32],[114,.121,.57,.13],[182,.153,.43,.17],[318,.079,.28],[677,.065,.11]]],
  pingpong: [.315,.157,760,9400,.018,[
    [707,.044,.16],[1221,.058,.22],[2495,.092,.73,.032],[3826,.063,.49,-.024],[5299,.083,.19]]],
  metal: [.39,1.18,450,9700,.036,[
    [291,.416,.43],[617,.739,.46],[1188,1.092,.55],[1690,.51,.18],[2318,.71,.26],[3326,.339,.43],[5767,.217,.13]]],
  glass: [.31,1.08,1140,10400,.027,[
    [886,.21,.19],[1903,.868,.55],[2730,.96,.36],[2762,.583,.13],[4325,.721,.29],[7268,.492,.15]]],
  wood: [.41,.29,217,4570,.051,[
    [136,.112,.58],[261,.192,.63],[486,.157,.44],[1026,.109,.31],[1909,.061,.19]]],
  paper: [.177,.31,770,9600,.115,[]],
  plastic: [.325,.23,340,6900,.04,[
    [316,.099,.57,.106],[613,.122,.37,.032],[954,.158,.47],[1308,.107,.28],[2696,.112,.24]]],
  chair: [.408,.39,123,4720,.065,[
    [128,.138,.58],[219,.165,.64],[373,.148,.28],[542,.27,.36],[1464,.117,.14]]],
  stone: [.46,.24,222,7300,.049,[
    [124,.091,.63],[241,.084,.48],[508,.082,.36],[1195,.062,.22],[2682,.052,.16]]]
};

function contact(ctx,key,hard) {
  const [peak,dur,lo,hi,d,modes]=OBJECTS[key];
  const a=new Sound(dur);
  const k=hard?1:.55;
  a.rub(0,d,.42*k,lo,hi*(.54+.46*k),.032,3.7,.46);
  a.modes(0,modes,1,rnd(.977,1.031),rnd(.9,1.065));
  if(key==='basketball'||key==='football') {
    const ball=key==='basketball';
    a.rub(.002,.114,.41,37,ball?500:385,.06,3.8,.33);
    a.rub(.011,.036,.18*k,660,ball?5940:3500,.12,2.9,.46);
    a.scatter(.002,.017,8,.103*k,910,6850,.006);
    if(ball) a.mode(.009,232,.263,.33,.146);
    else a.rub(.009,.074,.29,300,1020,.14,2.8,.53);
  } else if(key==='paper') {
    a.rub(.01,.241,.49,330,2810,.18,2.38,.54);
    a.scatter(.018,.175,54,.49,1670,9270,.009);
    a.rub(.045,.086,.25,880,6010,.21,2.7,.6);
  } else if(key==='pingpong') {
    a.rub(0,.013,.63*k,2730,9650,.047,3.8);
    a.mode(.0009,385,.056,.233,.06);
  } else if(key==='chair') {
    const j=rnd(.027,.073);
    a.modes(j,modes,.54,.901,.81);
    a.rub(j,.109,.29,278,2678,.079,3.1,.68);
    a.rasp(.009,.068,792,461,.063,.28,.6);
  } else {
    a.rub(.001,.051,.38,64,740,.07,3.1);
    a.scatter(.008,.031,5,.135*k,801,hi,.008);
    if(key==='plastic') a.modes(.023,modes,.32,.92,.69);
  }
  return a.buffer(ctx,peak);
}

// Sole/body/street coupling. Surfaces differ in decay, grains and spectral colour.
const FLOORS = {
  stone:    [99,168,435,4600,.114,.17,5,.057],
  floor:    [89,173,356,2970,.128,.15,2,.032],
  step:     [113,207,471,4910,.117,.21,6,.052],
  grass:    [71,127,269,3020,.16,.104,47,.184],
  court:    [91,192,396,2540,.129,.174,3,.04],
  wood:     [92,219,514,3280,.193,.211,3,.043],
  dirt:     [78,137,310,4400,.159,.136,42,.238],
  asphalt:  [102,159,360,5340,.137,.161,27,.119]
};
function sole(ctx,ground,run,left) {
  const [f1,f2,f3,top,dec,peak,count,grain]=FLOORS[ground];
  const a=new Sound(.398), toe=(run?.068:.108)*rnd(.84,1.13);
  const pitch=(left?.969:1.034)*rnd(.966,1.039);
  const soft=ground==='grass'||ground==='dirt';
  const modes=[[f1,dec,.93,.31],[f2,dec*.863,.65,.109],[f3,dec*.77,soft?.083:.24,.015]];
  a.modes(.003,modes,.74,pitch);
  a.modes(toe,modes,.318,pitch*1.07,.783);
  a.rub(0,dec,.78,31,510,.086,3.42,.43);
  a.rub(.001,.067,soft?.14:.43,460,top,.046,3.31,.32);
  a.rub(toe,dec*.78,soft?.56:.37,75,soft?980:1402,.056,2.47,.71);
  a.rub(toe+.012,.093,.16,690,top,.119,2.72,.8);
  a.scatter(.015,toe+.09,count,grain,757,top*1.45,soft?.014:.007);
  if(ground==='wood') a.mode(.01,291,.208,.36,.014);
  if(ground==='grass') a.rub(.019,.221,.312,584,4880,.261,1.86,.841);
  if(ground==='court' && run) a.rasp(.088,.075,991,641,.098,.24,.63);
  if(ground==='step') a.rub(.023,.032,.38,469,7291,.041,3.31);
  return a.buffer(ctx,peak);
}

const ACTIONS = {
  // duration, peak, shortest retrigger interval
  hinge:[.52,.164,.145], latch:[.25,.255,.056], slide:[.59,.16,.146],
  gate:[.89,.206,.27], switch:[.117,.169,.038], throw:[.285,.133,.055],
  pickup:[.218,.128,.043], kick:[.267,.437,.074], jump:[.29,.212,.142],
  land:[.381,.362,.11], chalk:[.145,.111,.06], erase:[.26,.108,.11],
  swish:[.358,.191,.088], net:[.506,.165,.079], page:[.436,.135,.103]
};
function action(ctx,key) {
  const [dur,peak]=ACTIONS[key], a=new Sound(dur);
  // Common short impulses for mechanical linkages.
  const clack=(t,v,f)=>{
    a.rub(t,.021,v*.68,470,8380,.05,4.1,.192);
    a.modes(t,[[f,.083,.46],[f*2.39,.073,.27],[f*4.68,.043,.195]],v);
  };
  switch(key) {
    case 'hinge':
      a.rub(.001,.47,.227,126,996,.13,1.69,.51);
      a.rasp(.042,.189,422,588,.088,.128,.81);
      a.rasp(.225,.117,621,504,.061,.17,.7);
      a.scatter(.063,.283,17,.15,371,2402,.017);
      clack(.01,.248,257);
      break;
    case 'latch':
      clack(0,.46,681);clack(.027,1,358);clack(.052,.58,795);
      a.rub(.019,.094,.54,83,1348,.031,3.6,.54);
      a.mode(.029,122,.121,.42,.052);
      a.mode(.05,2448,.185,.12,-.018);
      break;
    case 'switch':
      clack(0,.57,1097); clack(.012,.93,714);
      a.rub(.01,.045,.62,690,4760,.052,4.5);
      a.mode(.01,318,.036,.34,.021); break;
    case 'slide':
      a.rub(0,.51,.59,77,637,.18,1.13,.33);
      a.rub(.032,.459,.35,798,4145,.26,1.41,.72);
      a.scatter(.052,.346,34,.135,292,4397,.015);
      for(let k=0;k<7;k++) a.mode(.022+k*.058+rnd(0,.01),228,.066,.19,.059);
      clack(.433,.51,381); a.mode(.437,144,.115,.385,.064);
      break;
    case 'gate':
      a.rub(.008,.784,.55,66,760,.17,1.42,.68);
      a.rub(.066,.74,.213,458,2894,.24,1.7,.525);
      for(let k=0;k<8;k++) {
        const when=.049+.083*k+rnd(-.024,.013);
        clack(when,rnd(.168,.45),rnd(300,593));
        a.mode(when,rnd(718,989),.24,.111,.045);
      }
      a.rasp(.28,.113,841,645,.056,.16,.7);
      clack(.659,.715,192);a.mode(.661,122,.22,.437,.036);
      break;
    case 'throw':
    case 'jump':
      a.rub(.002,.238,.412,97,1185,.377,1.94,.184);
      a.rub(.043,.177,.197,932,4350,.349,2.28,.53);
      a.scatter(.02,.128,18,.091,1117,5542,.008);
      if(key==='jump') {
        a.mode(0,117,.12,.58,.27);
        a.rub(0,.131,.652,47,648,.083,2.9,.53);
      }
      break;
    case 'pickup':
      a.rub(0,.086,.44,206,2139,.089,2.4,.474);
      a.rub(.031,.14,.364,674,3880,.21,2.3,.55);
      a.modes(.005,[[183,.087,.28],[411,.061,.238]],1);
      a.scatter(.016,.059,14,.128,1012,6940,.011);
      break;
    case 'kick':
      a.rub(0,.063,.67,157,4140,.056,3.81,.418);
      a.rub(.002,.124,.91,48,515,.056,3.8);
      a.modes(.005,[[76,.14,.69,.59],[148,.185,.54,.194],[242,.217,.36,.102],[664,.058,.127]]);
      a.rub(.022,.194,.153,732,3676,.113,2.87,.76);
      break;
    case 'land':
      for (const [dt,v] of [[0,1],[rnd(.035,.083),.574]]) {
        a.modes(dt,[[72,.183,.89,.39],[124,.126,.677,.149],[273,.108,.23]],v);
        a.rub(dt,.152,.82*v,37,566,.061,3.25,.5);
        a.rub(dt,.077,.399*v,441,3918,.056,3.52,.3);
      }
      a.scatter(.049,.116,24,.134,647,5121,.009);break;
    case 'chalk':
      a.rub(.002,.134,.352,1031,6447,.117,1.12,.9);
      a.rub(.018,.082,.252,2274,5392,.175,1.31,.46);
      a.scatter(.01,.103,24,.38,875,7982,.004);
      if(Math.random()>.61) a.rasp(.015,.048,2676,2153,.135,.177,.78);
      break;
    case 'erase':
      a.rub(.002,.24,.47,162,1581,.238,1.22,.57);
      a.rub(.038,.197,.34,977,4912,.31,1.53,.586);
      a.scatter(.015,.176,25,.129,470,3912,.007);
      break;
    case 'swish':
    case 'net': {
      const t=key==='net'?1.29:1;
      a.rub(.009,.272*t,.489,361,2476,.239,2.34,.384);
      a.rub(.035,.189*t,.529,1085,7020,.18,1.48,.748);
      a.scatter(.024,.208*t,69,.289,1637,6872,.009);
      for(let i=0;i<11;i++) {
        a.mode(rnd(.05,.221)*t,rnd(190,565),rnd(.021,.067),.125,.185);
      }
      a.rub(.129,.137*t,.332,73,544,.24,2.51,.356); break;
    }
    case 'page':
      a.rub(.005,.251,.353,321,2980,.27,1.39,.634);
      a.scatter(.016,.238,82,.284,1270,9073,.008);
      a.rub(.121,.199,.388,1138,8942,.189,2.11,.778);
      a.rub(.206,.161,.477,215,2125,.054,3.07,.513);
      a.mode(.207,261,.095,.163,.059);
      break;
  }
  return a.buffer(ctx,peak);
}

function nature(ctx,key) {
  const a=new Sound(({bird:.62,leaf:1.42,drop:.24})[key]);
  if(key==='bird') {
    const start=rnd(2170,3870), d=rnd(.083,.177);
    // A non-periodic warble with a faint noisy breath. No quantised pitch.
    a.rasp(0,d,start*.874,start*rnd(1.12,1.34),.66,.087,.31);
    a.rub(0,d,.105,1707,6192,.121,1.54,.277);
    if(Math.random()<.62)
      a.rasp(d+rnd(.018,.09),rnd(.066,.186),start*1.24,start*rnd(.59,1.03),.49,.069,.285);
    return a.buffer(ctx,.037);
  }
  if(key==='drop') {
    a.rub(0,.035,.53,673,5628,.042,3.86);
    a.rub(.002,.128,.46,144,2236,.05,3.65);
    a.mode(.002,rnd(546,1453),.057,.325,-.43);
    a.scatter(.012,.083,13,.145,881,5253,.008);
    return a.buffer(ctx,.039);
  }
  if(key==='leaf') {
    a.rub(.007,1.266,.321,511,3490,.313,2.183,.58);
    a.rub(.131,.862,.263,1566,4803,.28,1.71,.46);
    a.scatter(.108,.974,163,.2,2050,7134,.023);
    return a.buffer(ctx,.052);
  }
  throw new RangeError('Unknown natural source');
}

// Subtle, compact early reflections. A stereo impulse avoids metallic parallel
// delays and does not require fetching a recording of a room.
function impulse(ctx) {
  const n=Math.ceil(.39*ctx.sampleRate), b=ctx.createBuffer(2,n,ctx.sampleRate);
  const random=randomStream();
  for(let k=0;k<2;k++) {
    const v=b.getChannelData(k); let tone=0;
    for(let i=0;i<n;i++) {
      const t=i/ctx.sampleRate;
      if(t<.009)continue;
      tone+=.41*(random()-tone);
      v[i]=tone*.056*Math.exp(-16.1*t)*Math.min(1,(t-.009)*51);
    }
    for(const [ms,level] of [[10,.4],[18,-.32],[28,.23],[49,.132],[68,-.105]]) {
      v[Math.floor((ms+rnd(-1.8,1.8))*ctx.sampleRate/1000)]+=level;
    }
  }
  return b;
}

function gain(ctx,value,destination) {
  const node=ctx.createGain();node.gain.value=value;node.connect(destination);return node;
}
function filter(ctx,type,hz,destination,q=.67) {
  const node=ctx.createBiquadFilter();
  node.type=type;node.frequency.value=hz;node.Q.value=q;node.connect(destination);
  return node;
}
function target(parameter,value,now,tc=.086) {
  parameter.setTargetAtTime(value,now,tc);
}
function stem(ctx,b,rate,lo,hi,destination) {
  const volume=gain(ctx,0,destination);
  const low=filter(ctx,'lowpass',hi,volume);
  const high=filter(ctx,'highpass',lo,low);
  const source=ctx.createBufferSource();
  source.buffer=b;source.loop=true;source.playbackRate.value=rate;
  source.connect(high);source.start(ctx.currentTime,Math.random()*b.duration);
  return {source,volume:volume.gain,low:low.frequency};
}

const INITIAL={indoor:0,rain:0,wind:.38,evening:0,fan:0,speed:0,walking:false,ground:'stone'};
const has=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);

export class CampusAudio {
  constructor() {
    this.ctx=null;
    this.enabled=false;
    this._env={...INITIAL};
    this._sounds=new Map();
    this._last=new Map();
    this._sources=new Set();
    this._live=[];
    this._stride=0;
    this._foot=-1;
    this._moving=false;
    this._nextMix=0;
  }
  // Call in pointerdown/keydown, before awaiting unrelated promises. Enabling
  // sound and authorising the device are separate so a muted visit stays muted.
  async resume() {
    if(!this.ctx || this.ctx.state==='closed') {
      const Context=globalThis.AudioContext||globalThis.webkitAudioContext;
      if(!Context)return false;
      let c;
      try {c=new Context({latencyHint:'interactive'});}
      catch {try { c=new Context(); } catch { return false; }}
      this._init(c);
    }
    try {
      if(this.ctx.state!=='running') await this.ctx.resume();
      return this.ctx.state==='running';
    } catch {return false;}
  }
  _init(ctx) {
    this.ctx=ctx;
    this._last.clear(); this._sounds.clear(); this._live.length=0;
    const now=ctx.currentTime;
    this._master=gain(ctx,0,ctx.destination);
    // Unity below -5 dBFS. Smooth, bounded transfer for coincident hard impacts.
    const safety=ctx.createWaveShaper(), curve=new Float32Array(4097);
    for(let i=0;i<curve.length;i++) {
      const x=i/2048-1, y=Math.abs(x);
      curve[i]=y<.56?x:Math.sign(x)*(.56+.39*Math.tanh((y-.56)/.39));
    }
    safety.curve=curve;safety.connect(this._master);
    const sum=filter(ctx,'highpass',29,safety);
    this._out=gain(ctx,1,sum);
    this._outside=filter(ctx,'lowpass',12700,this._out);
    this._dry=gain(ctx,1,sum);
    this._room=gain(ctx,.062,sum);
    this._reflection=ctx.createConvolver();
    this._reflection.normalize=false;
    this._reflection.buffer=impulse(ctx);
    this._reflection.connect(this._room);
    this._dry.connect(this._reflection);
    const b=ctx.createBuffer(2,Math.round(RATE*5.317),RATE);
    const draw=randomStream();
    for(let i=0;i<2;i++){
      const samples=b.getChannelData(i);
      for(let j=0;j<b.length;j++) samples[j]=draw();
    }
    this._layers={
      street:stem(ctx,b,.668,55,398,this._outside),
      wind:stem(ctx,b,.501,65,317,this._outside),
      trees:stem(ctx,b,.911,664,2924,this._outside),
      rain:stem(ctx,b,1.041,451,7021,this._outside),
      jet:stem(ctx,b,1.19,726,6504,this._dry),
      basin:stem(ctx,b,.92,214,1246,this._dry),
      pane:stem(ctx,b,.732,165,1342,sum),
      fan:stem(ctx,b,.48,70,396,sum),
      room:stem(ctx,b,.596,62,503,sum)
    };
    // A passing vehicle is a filtered broadband bed. Pan and filter automation
    // run on the audio thread rather than synthesising four seconds in one frame.
    const moving=ctx.createStereoPanner?.();
    if(moving)moving.connect(this._outside);
    this._passPan=moving?.pan;
    this._layers.road=stem(ctx,b,.52,68,520,moving||this._outside);
    this._nextMix=now;
    this._resetEvents(now);
    this._mix(now);
    this._fade(now);
  }
  thunder(level){
    if(!this.enabled||!this.ctx)return
    const ctx=this.ctx,t=ctx.currentTime
    for(let j=0;j<3;j++){
      const rumble=ctx.createBufferSource()
      rumble.buffer=this._layers.rain.source.buffer
      rumble.playbackRate.value=[.452,.336,.472][j]
      const bus=gain(ctx,0,this._outside)
      const low=filter(ctx,'lowpass',[612,239,162][j],bus,1.21)
      rumble.connect(low)
      const start=t+j*.254+Math.random()*.09
      const at=start+.045+j*.2
      bus.gain.setValueAtTime(.0001,start)
      bus.gain.exponentialRampToValueAtTime([.34,.48,.41][j]*level,at)
      bus.gain.exponentialRampToValueAtTime(.0001,at+2.66+j*1.21)
      rumble.start(start,j*.55);rumble.stop(at+2.9+j*1.23)
      rumble.onended=()=>{rumble.disconnect();bus.disconnect();low.disconnect()}
    }
  }
  flow(volume,level){
    const ctx=this.ctx
    if(!ctx||!this.enabled||(!volume&&!this._flow))return
    const now=ctx.currentTime
    if(now<(this._flowNext||0)&&volume)return
    const l=this._layers
    this._flow=volume;this._flowNext=now+.035
    target(l.jet.volume,.17*Math.sqrt(volume)*(.925+.15*Math.random()),now,.043)
    target(l.jet.low,5600+1100*level+480*Math.sin(now*8.1),now,.06)
    target(l.basin.volume,.234*volume*(1-.44*level)*(.91+.17*Math.random()),now,.035)
    target(l.basin.low,792+level*1674+90*Math.sin(now*13),now,.035)
  }
  _fade(now) {
    if(this._master)target(this._master.gain,this.enabled?.88:0,now,this.enabled?.021:.009);
  }
  setEnabled(value) {
    const next=Boolean(value);
    if(next===this.enabled)return;
    this.enabled=next;
    this._stride=0; this._moving=false;this._last.clear();
    if(!this.ctx)return;
    const now=this.ctx.currentTime;
    if(next){
      this._resetEvents(now);this._mix(now);
    }
    this._fade(now);
  }
  _resetEvents(t) {
    this._next={bird:t+rnd(2.1,6.8),leaf:t+rnd(.7,2.32),drop:t+rnd(.06,.27),traffic:t+rnd(3.1,8.9)};
  }
  _mix(t) {
    const {indoor:i,wind:w,rain:r,evening:e,fan:f}=this._env;
    const l=this._layers;
    // Non-synchronous gusts and slow variations keep short noise loops unobtrusive.
    const gust=clamp(.54+.209*Math.sin(.49*t)+.174*Math.sin(1.27*t+.98)+.107*Math.sin(2.32*t));
    const bustle=.913+.072*Math.sin(.333*t)+.081*Math.sin(.837*t);
    target(this._out.gain,1-.78*i,t,.157);
    target(this._outside.frequency,12400*Math.pow(.105,i),t,.134);
    target(this._room.gain,.087+.314*i,t,.123);
    target(l.street.volume,(.038-.012*e)*bustle,t,.449);
    target(l.wind.volume,(.018+w*.065)*(.54+gust*.795),t,.264);
    target(l.wind.low,194+323*w*gust,t,.221);
    target(l.trees.volume,(.004+w*(.005+.022*gust))*(1-.21*r),t,.147);
    target(l.trees.low,2127+1303*gust+528*w,t,.174);
    target(l.rain.volume,.043*r*(.91+.14*gust),t,.24);
    target(l.pane.volume,r*(.009+.031*i)*bustle,t,.212);
    target(l.fan.volume,f*(.032+.004*Math.sin(19.2*t)),t,.21);
    target(l.room.volume,i*.015,t,.184);
    this._nextMix=t+.053;
  }
  _allow(key,t,interval) {
    if(t-(this._last.get(key)??-999)<interval)return false;
    this._last.set(key,t);
    return true;
  }
  _sound(key,make) {
    // Finitely many timbre variants; variable playback and level on each strike.
    const variant=Math.floor(Math.random()*3), id=key+':'+variant;
    let clip=this._sounds.get(id);
    if(!clip) {
      clip=make();
      this._sounds.set(id,clip);
    }
    return clip;
  }
  _play(buffer,volume,pan=0,rate=1,outside=false,travel=0) {
    if(!this.enabled||!this.ctx||volume<=.001)return;
    const ctx=this.ctx,t=ctx.currentTime;
    this._live=this._live.filter(until=>until>t);
    if(this._live.length>=28)return;
    const source=ctx.createBufferSource();
    source.buffer=buffer;
    source.playbackRate.value=rate;
    const bus=outside?this._outside:this._dry;
    let output=bus,stereo=null;
    if(typeof ctx.createStereoPanner==='function') {
      stereo=ctx.createStereoPanner();
      stereo.pan.setValueAtTime(clamp(pan,-1,1),t);
      if(travel) stereo.pan.linearRampToValueAtTime(clamp(pan+travel,-1,1),t+buffer.duration/rate);
      stereo.connect(bus);
      output=stereo;
    }
    const v=gain(ctx,volume,output);
    source.connect(v);
    source.onended=()=>{
      this._sources.delete(source); source.disconnect();v.disconnect();
      if(stereo)stereo.disconnect();
    };
    this._sources.add(source);
    this._live.push(t+buffer.duration/rate);
    source.start(t);
  }
  _background(t) {
    const {wind:w,rain:r,evening:e}=this._env;
    const due=this._next;
    const call=(id,volume,pan=rnd(-.76,.76),move=0)=>{
      if(volume<.02)return;
      const b=this._sound('air:'+id,()=>nature(this.ctx,id));
      this._play(b,volume,pan,rnd(.869,1.109),true,move);
    };
    if(t>=due.bird) {
      call('bird',rnd(.37,.84)*(1-r*.95)*(1-.58*e));
      due.bird=t+rnd(6.3,17.1)*(1+.46*e+.74*r);
    }
    if(t>=due.leaf) {
      call('leaf',rnd(.37,.89)*(.19+w*.79));
      due.leaf=t+rnd(1.25,5.68)*(1.31-.64*w);
    }
    if(t>=due.drop) {
      if(r>.025)call('drop',rnd(.23,.82)*Math.sqrt(r));
      due.drop=t+rnd(.079,.39)/(.54+r*1.63);
    }
    if(t>=due.traffic) {
      const side=Math.random()<.5?-1:1;
      const {volume,low}=this._layers.road;
      const span=rnd(3.14,4.72), peak=t+span*.46;
      volume.cancelScheduledValues(t);
      volume.setValueAtTime(0,t);
      volume.linearRampToValueAtTime(rnd(.046,.073)*(1-.24*e),peak);
      volume.linearRampToValueAtTime(0,t+span);
      low.setValueAtTime(242,t);
      low.linearRampToValueAtTime(rnd(690,1000),peak);
      low.linearRampToValueAtTime(168,t+span);
      if(this._passPan){
        this._passPan.setValueAtTime(side*.64,t);
        this._passPan.linearRampToValueAtTime(-side*.52,t+span);
      }
      due.traffic=t+rnd(12.7,32.7);
    }
  }
  update(dt,state={}) {
    const env=this._env;
    for(const key of ['indoor','wind','rain','evening','fan'])
      if(state[key]!==undefined)env[key]=clamp(state[key]);
    if(state.speed!==undefined)env.speed=clamp(state.speed,0,13);
    if(state.walking!==undefined)env.walking=Boolean(state.walking);
    if(state.ground!==undefined)env.ground=has(FLOORS,state.ground)?state.ground:'stone';
    if(!this.enabled||!this.ctx)return;
    const t=this.ctx.currentTime;
    if(t>=this._nextMix)this._mix(t);
    this._background(t);
    const speed=env.speed;
    if(!env.walking||speed<.105) {
      this._moving=false; this._stride=0;
      return;
    }
    const running=speed>2.44;
    if(!this._moving){this._moving=true;this._stride=.72;}
    // One sound per footfall; stride length grows with pace. Limit the time
    // increment so a suspended tab cannot dump missed steps into one frame.
    const hz=Math.min(3.86,speed/(.446+.205*speed));
    this._stride+=clamp(dt,0,.128)*hz;
    if(this._stride>=1) {
      this._stride-=1;
      if(!this._allow('step',t,.157))return;
      const side=this._foot, g=env.ground;
      const b=this._sound('step:'+g+':'+side+':'+Number(running),()=>sole(this.ctx,g,running,side<0));
      this._play(b,clamp(.412+.281*Math.sqrt(speed),.2,1.16)*rnd(.92,1.02),
        .118*side,rnd(.951,1.044)*(running?1.085:1));
      this._foot*=-1;
    }
  }
  impact(type,speed,pan=0) {
    if(!this.ctx||!this.enabled)return;
    const v=clamp(Math.abs(speed),0,33);
    if(v<.118)return;
    const k=has(OBJECTS,type)?type:'stone';
    if(!this._allow('impact:'+k,this.ctx.currentTime,k==='pingpong'?.023:.038))return;
    const hard=v>2.43;
    const buffer=this._sound('i:'+k+':'+Number(hard),()=>contact(this.ctx,k,hard));
    const strength=1.22*(1-Math.exp(-Math.pow(v/4.21,.87)));
    this._play(buffer,strength*rnd(.943,1.024),pan,
               rnd(.961,1.041)*(.969+.056*clamp(v/7)));
  }
  effect(name,param=1,pan=0) {
    if(!this.ctx||!this.enabled||!has(ACTIONS,name))return;
    const power=clamp(param,0,2);
    if(power<=.01||!this._allow('fx:'+name,this.ctx.currentTime,ACTIONS[name][2]))return;
    const b=this._sound('fx:'+name,()=>action(this.ctx,name));
    this._play(b,Math.pow(power,.72)*rnd(.91,1.02),pan,rnd(.932,1.049)*(.97+.03*power));
  }
  async dispose() {
    const c=this.ctx;
    if(!c)return;
    this.setEnabled(false);
    if(c.state==='running')await new Promise(resolve=>setTimeout(resolve,65));
    for(const b of Object.values(this._layers)) b.source.stop();
    for(const node of this._sources)node.stop();
    this._sources.clear();this._sounds.clear();this._live.length=0;
    this._master.disconnect();this._master=null;this.ctx=null;
    if(c.state!=='closed'&&typeof c.close==='function')await c.close();
  }
}
