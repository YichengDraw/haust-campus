import fs from 'node:fs'
import path from 'node:path'
import {gzipSync} from 'node:zlib'
import {build} from 'esbuild'
const [folder,out,sw='production']=process.argv.slice(2)
const read=(name)=>fs.readFileSync(path.join(folder,name))
const info={...JSON.parse(read('model.json')),...JSON.parse(read('sheets.json'))}
if(fs.existsSync(path.join(folder,'probes.json')))Object.assign(info,JSON.parse(read('probes.json')))
if(fs.existsSync(path.join(folder,'fan.json')))info.wind=JSON.parse(read('fan.json'))
if(fs.existsSync(path.join(folder,'lighting.json')))info.transfer=JSON.parse(read('lighting.json'))
const text=(name)=>fs.readFileSync('web/'+name,'utf8')
const js=await build({entryPoints:[process.argv[5]||'web/index.js'],format:'iife',bundle:true,minify:sw==='production',target:'es2022',write:false,
 define:{__QA__:JSON.stringify(sw==='debug')},legalComments:'none',loader:{'.glsl':'text'}})
const html=text('index.html').replace('/*STYLE*/',()=>text('style.css'))
const [first,last]=html.split('<!--CAPSULE-->')
fs.mkdirSync(path.dirname(out),{recursive:true})
const fd=fs.openSync(out+'.part','w'),add=s=>fs.writeSync(fd,s)
function embed(key,val){
 add('<script id="bin-'+key+'" type="application/octet-stream">')
 add(val.toString('base64'))
 add('</script>\n')
}
add(first.replaceAll('%%POSTER%%',read('hero.jpg').toString('base64')))
embed('model',gzipSync(JSON.stringify(info),{level:8}))
for(const name of [...info.atlases,...info.sky.map(v=>v[0]),...(info.transfer?['gi0.webp','gi1.webp','gi2.webp','gi3.webp','gi.bin']:['ambient.webp'])])embed(name,read(name))
if(info.probes)embed('probes.jpg',read('probes.jpg'))
if(info.wind)embed('wind',read('fan.gz'))
if(info.wind?.ports)embed('pressure',read('ports.gz'))
embed('scene',read('scene.bin'))
add('<script>'+js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script>'+last)
fs.closeSync(fd);fs.renameSync(out+'.part',out)
console.log(out,(fs.statSync(out).size/1e6).toFixed(2)+' MB')
