// Pack 56 small radiance probes from the same model's equirectangular views.
// The raster is a light cache. Its relative EV, position and room box travel
// in the same metadata so the shader can correct the reflection direction.
import fs from 'node:fs'
import {join} from 'node:path'
import {execFileSync} from 'node:child_process'
const [dest='tmp/web4',images='panorama/round_trip/assets',cfg='panorama/tour/nodes.json']=process.argv.slice(2)
const read=f=>JSON.parse(fs.readFileSync(f,'utf-8'))
const nodes=read(cfg),world=read(join(dest,'model.json'))
const rooms=world.rooms,find=id=>nodes.find(n=>n.id===id)
const probes=[...rooms.map(r=>'r'+r.id),'gate','path','willow','yard','flag','west','football','basketball','pingpong','reception','store',
 'h1w','h1ww','h1sw','h1cw','h1mid','h1ce','h1se','h1ee','h1e',
 'h2w','h2ww','h2sw','h2cw','hall','h2ce','h2se','h2ee','h2e','sky']
const im=probes.map(id=>join(images,id+'.webp'))
const missing=im.filter(f=>!fs.existsSync(f))
if(missing.length)throw new Error(missing.join(', '))
// Decode and filter each 8K view independently. This bounds peak image cache.
const cache=fs.mkdtempSync(join(dest,'probe-'))
const scaled=[]
try{
for(const [i,name] of im.entries()){
 const tile=join(cache,i+'.png')
 execFileSync('convert',['-limit','thread','4',name,'-colorspace','RGB','-filter','Lanczos','-resize','512x256!','-colorspace','sRGB','-depth','8',tile])
 scaled.push(tile)
}
execFileSync('montage',['-limit','thread','6','-limit','memory','768MiB','-filter','Lanczos',...scaled,'-tile','7x8','-geometry','512x256+0+0','-quality','93','-sampling-factor','4:4:4',join(dest,'probes.jpg')])
}finally{fs.rmSync(cache,{recursive:true,force:true})}
const centers=probes.map(id=>[...find(id).p,find(id).ev])
const bounds=rooms.map(r=>[r.xmin+.08,r.south?47.77:58.14,r.xmax-.08,r.south?55.3:65.82])
fs.writeFileSync(join(dest,'probes.json'),JSON.stringify({probes:{centers,bounds,ids:probes}}))
console.log(probes.length,fs.statSync(join(dest,'probes.jpg')).size)
