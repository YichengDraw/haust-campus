import { MeshoptEncoder } from '../vendor/meshopt/meshopt_encoder.module.js'
import {readFileSync,writeFileSync,openSync,writeSync,closeSync} from 'node:fs'
import {resolve} from 'node:path'
import {gzipSync} from 'node:zlib'
const root=resolve(process.argv[2]), input=readFileSync(root+'/raw.bin')
const recs=JSON.parse(readFileSync(root+'/mesh.json','utf8'))
const file=openSync(root+'/scene.bin','w')
let at=0,encoded=0
await MeshoptEncoder.ready
for (const rec of recs) {
 const {offset,nv,ni}=rec
 const v=input.subarray(offset,offset+nv*32), f=input.subarray(offset+nv*32,offset+nv*32+4*ni)
 const a=MeshoptEncoder.encodeVertexBuffer(v,nv,32)
 const b=MeshoptEncoder.encodeIndexBuffer(f,ni,4)
 const data=gzipSync(Buffer.concat([a,b]),{level:5})
 rec.offset=at; rec.split=a.length; rec.length=data.length
 writeSync(file,data);at+=data.length;encoded+=a.length+b.length
}
closeSync(file);writeFileSync(root+'/chunks.json',JSON.stringify(recs))
console.log('  meshopt', (encoded/1e6).toFixed(2),'MB →',(at/1e6).toFixed(2),'MB')
