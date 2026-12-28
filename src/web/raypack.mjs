import {MeshoptEncoder} from '../vendor/meshopt/meshopt_encoder.module.js'
import {readFileSync,writeFileSync} from 'node:fs'
import {gzipSync} from 'node:zlib'
const folder=process.argv[2]+'/'
const data=readFileSync(folder+'vertex.u8')
// The transported signal uses a square-root curve. Spatially dense
// vertex data is quantized a little more coarsely than the main charts.
for(let j=0;j<data.length;j+=12){
 for(let c=0;c<12;c++){
  const k=c===11?8:c<6?3:5
  data[j+c]=Math.min(255,Math.round(data[j+c]/k)*k)
 }
}
await MeshoptEncoder.ready
const bin=MeshoptEncoder.encodeVertexBuffer(data,data.length/12,12)
const gz=gzipSync(bin,{level:6})
writeFileSync(folder+'gi.bin',gz)
console.log('Vertex lighting',data.length,'→',gz.length)
