import fs from 'node:fs'
const binary=fs.readFileSync('tmp/fluid/jet.wasm'),m=await WebAssembly.compile(binary)
const [kind,hz=144,h=.0068,secs=30,dial=1]=process.argv[2].split(':').map(Number)
const {exports:k}=await WebAssembly.instantiate(m,{})
const out=new Float32Array(k.memory.buffer,k.metrics(),29)
const [x,y,z,r,rate]=[[0,0,.2125,.0042,3.4],[0,.056,.309,.0065,8.6],[0,.068,.287,.0058,6.7],[-.12,.081,.231,.0056,5.65]][kind]
k.config(kind,h,.0729,1.053e-6,.06,26,1,3478)
if(!kind)k.contact(0,0,.0065,0,0,1,.037,.037,.089,0,0,0,0,0,0)
k.nozzle(x,y,z,r,rate*dial/60000,18)
let start=performance.now()
for(let f=1;f<=(secs+10)*hz;f++){
 if(f===secs*hz+1)k.nozzle(x,y,z,r,0,18)
 k.advance(1/hz)
 if(f%hz===0){
  let n=k.snapshot(),d=performance.now()-start,ml=out[16]*1e6
  if(f/hz%5===0||out[18]||out[17])console.log('test',kind,h,hz,f/hz,'s',n,Math.round(n*ml),'ml in sys',Math.round(out[5]*ml),'ml cup',Math.round(out[3]*ml),'drained',Math.round(out[4]*ml),'spilled',out[17],'limited',out[18],'cap',Math.round(d),'ms')
  if(out[18]||out[17])break
  start=performance.now()
 }
}
