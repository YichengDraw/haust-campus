import fs from 'node:fs'
const binary=fs.readFileSync('tmp/fluid/jet.wasm'),m=await WebAssembly.compile(binary)
const fps=24
for(let a of process.argv.slice(2)){
 const [h,hz,iters,pic,slot]=a.split(':').map(Number)
 const {exports:k}=await WebAssembly.instantiate(m,{})
 const out=new Float32Array(k.memory.buffer,k.metrics(),26)
 const cup=slot===0
 const rate=(cup?3.4:8.6)/60000
 k.config(slot,h,.072,1e-6,pic,iters,1,3478)
 if(cup)k.contact(0,0,.0065,0,0,1,.037,.037,.089,0,0,0,0,0,0)
 k.nozzle(0,cup?0:.056,cup?.2125:.309,cup?.0042:.0065,rate,21)
 const start=performance.now(),batch=[],ts=[],v=[]
 for(let f=0;f<fps*9;f++){
  let t=performance.now()
  if(f===fps*8)k.nozzle(0,0,.2125,.0042,0,21)
  for(let i=0;i<hz/fps;i++)k.advance(1/hz)
  let n=k.snapshot();ts.push(performance.now()-t)
  if(f%fps===fps-1){
   const unit=out[16]*1e6,now=performance.now()
   batch.push(Math.round(ts.slice(-fps).reduce((a,b)=>a+b,0)));v.push(Math.round((cup?out[5]:n)*unit))
   if(out[17]||out[18])break
  }
 }
 console.log(a,batch.join('/'),'ms per simulated second, ml:',v.join('/'),'drained',Math.round(out[3]*out[16]*1e6),'final maxCFL',out[12].toFixed(2),'capped',out[17],out[18])
}
