import {filmSolver} from '../web/spill.mjs'
const f=filmSolver()
const seed=new Float32Array(6*37)
for(let i=0;i<37;i++)seed.set([.013*Math.sin(i),.013*Math.cos(i),.002,.34,-.4,-3.83],i*6)
const v=.0075**3/8
for(let i=0;i<360;i++){
 if(i<120)f.impact(seed,{x:1.75,y:4.5,z:.36},.36,v)
 f.advance(1/60,21,46,.33)
 if(i==119||i==359)console.log(i,f.totals(),Math.max(...f.all[0].h))
}
const t=f.totals()
if(!(Math.abs(t.residual)<1e-7&&t.area>.01&&t.area<1&&Math.min(...f.all[0].h)>=0&&t.delivered>230))throw Error('spill conservation')
f.reset()
if(f.totals().delivered!==0)throw Error('reset')
