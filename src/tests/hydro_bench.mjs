import assert from 'node:assert/strict'
import bytes from '../web/hydroBytes.js'
const core=new WebAssembly.Module(Buffer.from(bytes,'base64'))
const fields='bed n cap perm cover drip grate roof pipe h qx qy film swe canopy soil reservoir'.split(' ')
const ledger='seconds steps initial rain snow pipe soak evap drain out mobile film frozen trees roofs min max top cfl limits melt residual'.split(' ')
function sim(nx,ny,dx,open=0) {
  const wasm=new WebAssembly.Instance(core).exports
  wasm.configure(nx,ny,dx,open)
  const arr=Object.fromEntries(fields.map((f,i)=>[f,new Float64Array(wasm.memory.buffer,wasm.plane(i),nx*ny)]))
  const a=new Float64Array(wasm.memory.buffer,wasm.values(),ledger.length)
  const stats=()=>{wasm.pack();return Object.fromEntries(ledger.map((key,i)=>[key,a[i]]))}
  const volume=()=>arr.h.reduce((v,h)=>v+h*dx*dx,0)
  function run(t,r=0,s=0,temp=0,sun=0,e=0,wx=0,wy=0){
    const target=t+a[0]
    let steps=0
    while(target>a[0]+1e-11){
      if(++steps>1e5)throw Error('stalled')
      const dt=wasm.step(target-a[0],r,s,temp,sun,e,wx,wy)
      assert.ok(dt>0)
    }
    const result=stats()
    assert.ok(result.min>=0 && isFinite(result.top))
    return result
  }
  return {arr,stats,run,volume,reset:wasm.reset}
}
{
  const nx=121,ny=93,sim1=sim(nx,ny,.2),{h,bed}=sim1.arr
  for(let i=0;i<h.length;i++){
    bed[i]=.54*Math.sin(i%nx*.082)*Math.cos(Math.floor(i/nx)*.12)+.32
    h[i]=Math.max(0,.5-bed[i])
  }
  const h0=h.slice(),v=sim1.volume(),a=sim1.run(10)
  const diff=h.reduce((v,x,i)=>Math.max(v,Math.abs(x-h0[i])),0)
  console.log('lake, island',a.steps,'maxDh',diff,'max speed',a.top,'deltaV',sim1.volume()-v)
  assert(diff<1e-12 && a.top<1e-10)
}
let prior=1
for(const nx of [64,128,256]){
  const ny=8,dx=20/nx,t=1,depth=.5,c=Math.sqrt(9.81*depth)
  const sim1=sim(nx,ny,dx),{h,qx,qy}=sim1.arr
  for(let i=0;i<h.length;i++)h[i]=i%nx<nx/2?depth:0
  const v0=sim1.volume(),a=sim1.run(t)
  let l1=0,xfront=0,maxY=0
  for(let i=0;i<h.length;i++){
    const x=(i%nx+.5)*dx-10,X=x/t
    const exact=X<-c?depth:X>=2*c?0:(2*c-X)**2/(9*9.81)
    l1+=Math.abs(h[i]-exact)/h.length
    if(h[i]>.001)xfront=x
    maxY=Math.max(maxY,Math.abs(qy[i]))
  }
  const mass=(sim1.volume()-v0)/v0
  console.log('Ritter dam',nx,'steps',a.steps,'maxCFL',a.cfl.toFixed(4),'caps',a.limits,'L1',l1.toFixed(6),'deltaV/V',mass,'front',xfront,'exact',2*c*t)
  assert(l1<prior && Math.abs(mass)<1e-11 && maxY<1e-13)
  prior=l1
}
assert(prior<.008)
{
  const s=sim(256,256,.5,1),{n,bed,cap,perm}=s.arr
  n.fill(.018);cap.fill(.0001);perm.fill(.12)
  for(let i=0;i<bed.length;i++)bed[i]=.001*Math.sin(i%256*.72)+.0014*Math.cos(Math.floor(i/256)*.24)
  s.reset(4,0);s.run(5,30,0,15,.5,.35,3,-2)
  const cpu=[]
  let a,steps=0
  for(let i=0;i<100;i++){
    const start=performance.now()
    a=s.run(.3,30,0,15,.5,.35,3,-2)
    cpu.push(performance.now()-start)
    steps=a.steps
  }
  cpu.sort((a,b)=>a-b)
  console.log('wet 256² cost median/p95 ms',cpu[50],cpu[95], 'steps',steps,'peak',a.max,'speed',a.top,'cfl',a.cfl,'residual',a.residual)
  assert(Math.abs(a.residual)<1e-8)
}
