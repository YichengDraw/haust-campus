import {clothGrid} from '../web/cloth.mjs'
import fs from 'node:fs'
const c=clothGrid(360),w=49,h=27,uv=new Float32Array(w*h*2),count=2280
for(let i=0;i<w*h;i++){uv[i*2]=(i%w)/48;uv[i*2+1]=1-Math.floor(i/w)/26}
const sample=c.sampler(uv),pos=new Float32Array(w*h*3)
const fd=fs.openSync('cluster/cloth.f32','w')
let peak=0,mn=2,mx=-1,energy=0,def=0,N=0
for(let k=-60;k<count;k++){
 for(let t=0;t<15;t++){
  const s=(k+t/15)/24
  c.step(s,5.08+.838*Math.sin(.937*s)+.327*Math.sin(1.85*s-.8)+.189*Math.sin(.324*s+1.98),.735*Math.sin(1.388*s)+.472*Math.cos(2.654*s),16)
 }
 if(k<0)continue
 sample(pos)
 for(let j=0;j<c.edges.length;j+=6){
  const a=c.edges[j],b=c.edges[j+1]
  if(c.edges[j+3]>.88){const p=c.pos,l=Math.hypot(p[a]-p[b],p[a+1]-p[b+1],p[a+2]-p[b+2]),d=l/c.edges[j+2]-1;def+=Math.abs(d);peak=Math.max(d,peak);N++}
 }
 const tip=pos[(Math.floor(h/2)*w+48)*3]
 if(!Number.isFinite(tip))throw Error('Invalid flag')
 mn=Math.min(tip,mn);mx=Math.max(tip,mx)
 energy+=Math.abs(pos[(Math.floor(h/2)*w+48)*3+1])
 fs.writeSync(fd,Buffer.from(pos.buffer))
}
fs.closeSync(fd)
console.log({minX:mn,maxX:mx,meanTipY:energy/count,peak,edgeDeviation:def/N})
