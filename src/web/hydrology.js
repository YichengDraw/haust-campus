// Campus shallow-water solver. All physical states use SI units. The bytecode
// is built from tests/hydro_kernel.c, and ships inside the single HTML file.
import wasm64 from './hydroBytes.js'

// Serialized as the body of a classic Worker, also used directly in Node.
// Everything this function needs must come from its arguments.
function makeSolver({bytes,top,canopy,size,grates,outlets}){
  const start=performance.now()
  const nx=256,n=nx*nx,dx=.5,area=dx*dx
  const w=new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(atob(bytes),c=>c.charCodeAt(0)))).exports
  w.configure(nx,nx,dx,1)
  const planes='bed rough cap perm cover drip grate roof pipe h qx qy'.split(' ')
  const {bed,rough,cap,perm,cover,drip,grate,roof,pipe,h,qx,qy}=
    Object.fromEntries(planes.map((name,i)=>[name,new Float64Array(w.memory.buffer,w.plane(i),n)]))
  const labels=('seconds steps initial rain snow downpipe infiltration evaporation drainage boundary '+
                'mobile film frozen canopy reservoir minDepth maxDepth maxSpeed maxCFL limits melt residual').split(' ')
  const sums=new Float64Array(w.memory.buffer,w.values(),labels.length)
  const pixels=new Uint16Array(w.memory.buffer,w.pixels(),4*n)
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x))
  const cell=(x,y)=>clamp(Math.floor((x+64)/dx),0,nx-1)+nx*clamp(Math.floor((y+24)/dx),0,nx-1)
  const xAt=i=>-64+dx*(.5+i%nx), yAt=i=>-24+dx*(.5+Math.floor(i/nx))
  function nearest(x,y,list){
    let best=Infinity,match
    for(const p of list){
      const d=(p.x-x)**2+(p.y-y)**2
      if(d<best){best=d;match=p}
    }
    return [Math.sqrt(best),match]
  }
  // Raster heights come from the same surface that catches precipitation.
  // Sub-centimetre falls, wear and material coefficients are estimates.
  for(let i=0;i<n;i++){
    const x=xAt(i),y=yAt(i),stride=size/nx
    let k=4*(Math.floor((i%nx+.5)*stride)+size*Math.floor((Math.floor(i/nx)+.5)*stride))
    const z=top?(256*top[k]+top[k+1])/1000:0
    const turf=top&&top[k+2]<8
    const covered=top&&top[k+3]>127
    const [dist]=nearest(x,y,grates)
    const path=Math.abs(x)<=2.25 && y>=0 && y<37
    const yard=z<.01 && y>34.9 && y<54.4 && x>=-41 && x<=38
    const court=z>.015 && z<.02
    const planted=turf && z>.1
    cover[i]=canopy&&!covered?canopy[k]/255:0
    drip[i]=canopy?canopy[k+3]/255:0
    rough[i]=turf?(planted?.099:.048):court?.018:yard?.017:.021
    perm[i]=turf?(planted?14:8.5):path?.32:yard?.19:court?.08:.85
    cap[i]=turf?.00042:yard?.000101:path?.000093:court?.000082:.00016
    const uneven=.00105*Math.sin(x*1.7+y*.31)*Math.cos(y*1.81-x*.13)+
      .00146*Math.sin(.78*y-.91*x+.7)*Math.sin(.69*x+.2)+.00026*Math.sin(x*8.1-y*9.4)
    // A local crossfall on the walkway, a graded court and a few millimetres
    // of sub-grid depressions create catchments with reproducible outlets.
    const fall=path?.00188*Math.min(6,dist)-.006:
               court?.0016*(16-Math.abs(y-17.8)):
               yard?.00066*(y-35)+.00065*Math.min(8,dist)-.005:0
    bed[i]=z+(covered?0:uneven*(court?.62:turf?1.4:1)+fall)
    if(covered)roof[i]=z>6?-1:1
  }
  // Eaves cast a vertical barrier. A signed 1-based cell index records the
  // receiving ground cell. School liquid inflow is metered externally.
  function ground(x,y,face){
    const i=cell(x,y)
    if(!roof[i])return i
    for(let k=1;k<=32;k++){
      for(const j of [cell(x,y+face*k*dx),cell(x-k*dx,y),cell(x+k*dx,y),cell(x,y-face*k*dx)])
        if(!roof[j])return j
    }
    return i
  }
  for(let i=0;i<n;i++)if(roof[i]){
    const x=xAt(i),y=yAt(i)
    const o=roof[i]<0?nearest(x,y,outlets)[1]:null
    const j=o?ground(o.x,o.y+o.face*.32,o.face):
            x<0?ground(-45.54,y,-1):ground(x,5.15,1)
    roof[i]*=j+1
  }
  for(const g of grates){
    const i=ground(g.x,g.y,1)
    grate[i]=.0095 // estimated effective orifice area times discharge coefficient
    bed[i]-=.006
  }
  const initMs=performance.now()-start
  let dirty=false
  const airflow=new Uint8Array(w.memory.buffer,w.flowBuffer(),80*72*2*4)
  return ({seed,seconds=0,rates,pulses=[],reuse,field,airDensity=1.225})=>{
    w.flowDensity(airDensity)
    if(field!==undefined){
      if(field)airflow.set(field)
      w.localAir(field?1:0)
    }
    const tick=performance.now()
    if(seed){w.reset(seed[0],seed[1]);dirty=seed[0]+seed[1]>0}
    if(seconds>0){
      pipe.fill(0)
      for(let j=7;j<rates.length;j+=3){
        const [flow,x,y]=[rates[j],rates[j+1],rates[j+2]]
        if(flow>0){
          const o=outlets[(j-7)/3],i=ground(x,y,o.face)
          pipe[i]+=flow*.001/area
          dirty=true
        }
      }
      if(rates[0]+rates[1]>0)dirty=true
      // A localized, mass-neutral velocity impulse for a footfall or ball.
      for(const [x,y,strength] of pulses){
        const center=cell(x,y)
        for(let v=-2;v<=2;v++)for(let u=-2;u<=2;u++){
          const i=center+v*nx+u
          if(!(h[i]>.00025))continue
          const a=xAt(i)-x,b=yAt(i)-y
          const scale=h[i]*strength*3.2*Math.exp(-(a*a+b*b)*3.5)
          qx[i]+=scale*a;qy[i]+=scale*b
        }
      }
      if(dirty){
        let t=seconds
        while(t>1e-10)t-=w.step(t,rates[0],rates[1],rates[2],rates[3],rates[4],rates[5],rates[6])
      }else sums[0]+=seconds
    }
    w.pack()
    const stats=Object.fromEntries(labels.map((name,i)=>[name,sums[i]]))
    dirty=stats.mobile+stats.film+stats.frozen+stats.canopy+stats.reservoir>1e-11
    const data=reuse||new Uint16Array(pixels.length)
    data.set(pixels)
    stats.ms=performance.now()-tick
    stats.initMs=initMs
    return {stats,data}
  }
}

/**
 * Call after weather.update(). texture shares weather.surface.uv.
 * R mobile depth (m), G adhered film saturation [0,1], B snow depth (m),
 * A flow speed (m/s). Render on the outdoor top surface only.
 */
export function createHydrology(T,weather,metadata={}){
  const surface=weather.surface,nx=256
  const top=(surface.tex||weather.shelters)?.image
  const init={bytes:wasm64,top:top?.data,size:top?.width||512,
    canopy:surface.foliage?.image.data,grates:surface.grates||[],outlets:surface.outlets||[]}
  const texture=new T.DataTexture(new Uint16Array(nx*nx*4),nx,nx,T.RGBAFormat,T.HalfFloatType)
  texture.magFilter=texture.minFilter=T.LinearFilter
  texture.generateMipmaps=false;texture.needsUpdate=true;texture.name='weather.hydrology'
  let serial=-1,currentAir,airDensity=1.225
  let worker,local,busy=false,closed=false,revision=0,seed=[0,0],reuse,wall=0,queue=0,requested=0
  let rates=new Float64Array(7+init.outlets.length*3),pulses=[],waiters=[]
  const metrics={seconds:0,steps:0,ms:0,maxDepth:0,residual:0,lag:0,worker:false}
  function apply(result,id){
    if(closed)return
    busy=false
    if(id===revision){
      Object.assign(metrics,result.stats,{lag:Math.max(0,requested-result.stats.seconds)})
      reuse=texture.image.data
      texture.image.data=result.data
      texture.needsUpdate=true
    }else reuse=result.data
    if(worker&&(seed || queue>0&&(wall>=.096 || waiters.length || queue>=4)))pump()
    else if(!busy && !seed && !queue)for(const f of waiters.splice(0))f(metrics)
  }
  function fallback(){
    worker?.terminate();worker=null;metrics.worker=false
    local=makeSolver(init)
  }
  if(typeof Worker==='function'&&metadata.hydrologyWorker!==false){
    // The application also runs directly from file:// with no network.
    const src='const make='+makeSolver.toString()+';let solve;onmessage=e=>{'+
      'const {init,cmd,id}=e.data;if(init){solve=make(init);return}'+
      'const result=solve(cmd);postMessage({result,id},[result.data.buffer])}'
    const url=URL.createObjectURL(new Blob([src],{type:'text/javascript'}))
    try{
      worker=new Worker(url)
      worker.onmessage=({data})=>apply(data.result,data.id)
      worker.onerror=()=>{fallback();busy=false;reset()}
      worker.postMessage({init});metrics.worker=true
    }catch{fallback()}
    URL.revokeObjectURL(url)
  }else fallback()

  function pump(){
    if(busy || closed || (!queue&&!seed))return
    const seconds=worker?Math.min(queue,4):queue
    const cmd={seed,seconds,rates,pulses,reuse,airDensity}
    if(currentAir?.available&&serial!==currentAir.serial){
      serial=currentAir.serial;cmd.field=currentAir.nearGround().slice()
    }else if(!currentAir?.available&&serial>=0){
      serial=-1;cmd.field=null
    }
    queue-=seconds;seed=null;pulses=[];reuse=null;wall=0
    if(worker){
      busy=true
      worker.postMessage({cmd,id:revision},cmd.reuse?[cmd.reuse.buffer]:[])
    }else apply(local(cmd),revision)
  }
  function reset({rainMm=0,snowMm=0}={}){
    revision++;queue=wall=requested=0;pulses=[]
    seed=[Math.max(0,rainMm),Math.max(0,snowMm)]
    metrics.lag=0
    pump()
  }
  function update(dt,opts={}){
    const t=dt*Math.max(0,opts.speed??1)
    if(closed || !(t>0) || !Number.isFinite(t))return
    currentAir=opts.field;airDensity=opts.airDensity??1.225
    const w=opts.windVector||surface.windAtTen||{}
    const x=w.x??w[0]??0,y=w.y??w[1]??0
    const temp=opts.temperature??16,sun=Math.max(0,Math.min(1,opts.sun?.z??opts.sun??0))
    const r=opts.rain??0,s=opts.snow??0
    const fraction=r+s>.001?r/(r+s):Math.max(0,Math.min(1,(temp+1)/3))
    const liquid=surface.rainRate??(opts.precip!=null?opts.precip*fraction:r*52)
    const solid=surface.snowRate??(opts.precip!=null?opts.precip*(1-fraction):s*4)
    const evap=Math.max(0,opts.evaporation??(
      (.022+.21*sun+.0059*Math.max(0,temp)+.0092*Math.hypot(x,y))/(1+liquid*.21)))
    // Time averages preserve integrated rain and pipe volumes while the
    // worker is busy. Outlet positions track the current landing point.
    const f=t/(queue+t)
    function add(i,v){rates[i]+=(v-rates[i])*f}
    add(0,liquid);add(1,solid);add(2,temp);add(3,sun);add(4,evap);add(5,x);add(6,y)
    let k=7
    for(const o of init.outlets){
      add(k++,o.flow);rates[k++]=o.landingX??o.x;rates[k++]=o.landingY??o.y
    }
    wall+=dt;queue+=t;requested+=t
    metrics.lag=Math.max(0,requested-metrics.seconds)
    if(wall>=(metrics.mobile || liquid+solid>0?.096:.35)||queue>=4)pump()
  }
  function sample(x,y){
    const u=Math.max(0,Math.min(nx-1.000001,(x+64)*2-.5))
    const v=Math.max(0,Math.min(nx-1.000001,(y+24)*2-.5))
    const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,d=texture.image.data
    function read(k){
      const p=4*(i+nx*j)+k,q=p+4*nx
      const cv=T.DataUtils.fromHalfFloat
      return (cv(d[p])*(1-a)+cv(d[p+4])*a)*(1-b)+(cv(d[q])*(1-a)+cv(d[q+4])*a)*b
    }
    return {depth:read(0),wet:read(1),snow:read(2),speed:read(3)}
  }
  function disturb(x,y,strength=.18){if(!closed)pulses.push([x,y,Math.min(.7,Math.max(0,strength))])}
  function flush(){
    if(closed||!busy&&!seed&&!queue)return Promise.resolve(metrics)
    return new Promise(resolve=>{waiters.push(resolve);pump()})
  }
  function dispose(){
    closed=true;worker?.terminate();texture.dispose()
    for(const f of waiters.splice(0))f(metrics)
  }
  reset()
  return {texture,uv:surface.uv,metrics,sample,update,reset,disturb,flush,dispose}
}
