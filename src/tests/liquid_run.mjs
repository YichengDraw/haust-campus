import fs from 'node:fs'
import {resolve} from 'node:path'
import {gzipSync} from 'node:zlib'
import {build} from 'esbuild'
import {pathToFileURL} from 'node:url'
import {openBrowser,graphicsStatus} from './chrome.mjs'
const [folder='../web3',dir='proof',mode='run',w='1280',h='720',q='1']=process.argv.slice(2)
const read=file=>fs.readFileSync(resolve(folder,file))
const meta={...JSON.parse(read('model.json')),...JSON.parse(read('sheets.json'))}
if(mode.startsWith('true')){
 meta.cameras=JSON.parse(fs.readFileSync('../whole10/scene.json')).cameras
 const files={drinking1:'cup2',fountain1:'cup2',artbasin:'art1',basin:'basin1',jet:'jet1',experiment:'jet1',cup:'cup2'}
 meta.fluid={}
 for(const [id,folder] of Object.entries(files)){
   const path=resolve('../fluid',process.env[folder]||folder)
   const frames=JSON.parse(fs.readFileSync(path+'/frames.json'))
   if(mode==='trueSequence'&&id==='fountain1'){
     for(const entry of frames){
       const k='f'+String(entry.frame).padStart(4,'0')
       meta.cameras.push({...meta.cameras.find(c=>c.id===id),id:k})
       meta.fluid[k]={...entry,key:'fluid-'+k,path:path+'/'+entry.positionsFile}
     }
   }
   const n=+(process.env[id]||-1)
   const g=frames.at(n)
   meta.fluid[id]={...g,key:'fluid-'+id,path:path+'/'+g.positionsFile}
 }
}
const js=await build({entryPoints:['tests/liquid_scene.js'],format:'iife',bundle:true,minify:true,target:'es2022',write:false,
 define:{__QA__:JSON.stringify(true)},legalComments:'none',loader:{'.glsl':'text'}})
fs.mkdirSync(dir,{recursive:true})
const path=resolve(dir,'test.html')
const fd=fs.openSync(path,'w'),add=s=>fs.writeSync(fd,s)
add('<!doctype html><meta charset=utf-8><style>*{margin:0}canvas{display:block}</style><canvas></canvas>')
function embed(key,v){add('<script id="bin-'+key+'" type="application/octet-stream">');add(v.toString('base64'));add('</script>\n')}
for(const g of Object.values(meta.fluid||{}))embed(g.key,fs.readFileSync(g.path))
embed('model',gzipSync(JSON.stringify(meta),{level:5}))
for(const name of [...meta.atlases,'ambient.webp',...meta.sky.map(s=>s[0])])embed(name,read(name))
embed('scene',read('scene.bin'))
add('<script>'+js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script>')
fs.closeSync(fd)
const browser=await openBrowser({strictGpu:true})
try{
 console.log(graphicsStatus(browser).webgl.renderer)
 const page=await browser.newPage({viewport:{width:+w,height:+h}})
 const failures=[]
 page.on('console',msg=>{if(msg.text().startsWith('warmup'))console.log(msg.text());if(msg.type()==='error'||msg.type()==='warning'){console.log(msg.type(),msg.text().slice(0,850));if(msg.type()==='error')failures.push(msg.text())}})
 page.on('pageerror',err=>{console.error(err.message.slice(0,400));failures.push(err.message)})
 await page.goto(pathToFileURL(path).href)
 await page.waitForFunction(()=>window.test||window.fail,null,{timeout:90000})
 const fail=await page.evaluate(()=>window.fail)
 if(fail)throw Error(fail)
 for(const id of (mode==='trueSequence'?Object.keys(meta.fluid).filter(id=>/^f[0-9]/.test(id)):mode.startsWith('true')?Object.keys(meta.fluid):mode==='quick'?['fountain1']:['drinking1','fountain1','artbasin','basin','cup'])){
   for(const kind of (mode==='pair'?['dry','wet']:['wet'])){
     const stats=await page.evaluate(([id,q,kind])=>test.draw(id,+q,0,kind),[id,q,kind])
     if(stats.errors)throw Error('WebGL status '+stats.errors)
     if(mode!=='trueSequence'||+id.slice(1)%48===0)console.log(id,kind,JSON.stringify(stats))
     if(mode==='trueSequence' && +id.slice(1)%48!==0)continue
     if(failures.length)throw Error('shader error')
     const img=await page.evaluate(()=>test.renderer.domElement.toDataURL('image/png').split(',')[1])
     fs.writeFileSync(dir+'/'+id+'_'+kind+'.png',Buffer.from(img,'base64'))
   }
 }
 if(mode.endsWith('bench')){
   for(const kind of ['dry','wet'])for(const q of [0,1,2])
     console.log('timing',JSON.stringify(await page.evaluate(([q,k])=>test.bench('fountain1',q,k),[q,kind])))
 }
 if(failures.length)throw Error('shader error')
}finally{await browser.close();fs.unlinkSync(path)}
