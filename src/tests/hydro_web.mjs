// Test the production-style IIFE and its inline Worker from a local HTML file.
// Neither a renderer nor a web server is required.
import {build} from 'esbuild'
import {chromium} from 'playwright'
import assert from 'node:assert/strict'
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
const dir=mkdtempSync(join(tmpdir(),'hydro-'))
const js=await build({
  stdin:{contents:`
  import * as T from 'three'
  import {createWeather} from './web/weather.js'
  import {createHydrology} from './web/hydrology.js'
  const w=createWeather({THREE:T,scene:new T.Scene(),camera:new T.PerspectiveCamera()})
  const h=createHydrology(T,w)
  window.check=async()=>{
    const timings=[],steps=[]
    await h.flush()
    const init={...h.metrics}
    const wet={temperature:15,sun:new T.Vector3(.2,-.1,.83),windVector:new T.Vector2(-4,2),precip:58,rain:1,speed:8}
    h.reset({rainMm:3})
    await h.flush()
    const seed=h.sample(0,20)
    let counter=0,time=0
    for(let tick=0;tick<120;tick++){
      time+=1/60
      w.update(1/60,{...wet,time})
      const start=performance.now()
      h.update(1/60,wet)
      timings.push(performance.now()-start)
      if(tick%6===5){
        const a=performance.now()
        await h.flush()
        counter++
        steps.push([h.metrics.ms,performance.now()-a])
      }
    }
    const after={...h.metrics},gutter=h.sample(29.25,47.2)
    h.update(.3,wet)
    h.reset({snowMm:3.1})
    h.reset({snowMm:2})
    await h.flush()
    const snow=h.sample(0,12)
    const width=h.texture.image.width
    h.dispose()
    w.dispose()
    return {timings,steps,seed,init,after,gutter,snow,width}
  }`,resolveDir:process.cwd()},
  bundle:true,format:'iife',target:'es2022',minify:true,write:false
})
const browser=await chromium.launch({headless:true,args:['--no-sandbox']})
try{
  const file=join(dir,'index.html')
  writeFileSync(file,'<!doctype html><meta charset=utf-8><script>'+js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script>')
  const page=await browser.newPage()
  page.on('pageerror',e=>console.error('page error',e.message))
  page.on('console',m=>console.log(m.text().slice(0,170)))
  await page.goto(pathToFileURL(file).href)
  const result=await page.evaluate(()=>Promise.race([window.check(),new Promise((_,reject)=>setTimeout(()=>reject('timeout'),15000))]))
  const {init,after,seed,gutter,snow,width,timings,steps}=result
  function stats(a){
    const v=a.slice().sort((a,b)=>a-b)
    return [v[Math.floor(v.length/2)],v[Math.floor(.95*v.length)]].map(x=>+x.toFixed(4))
  }
  console.log('Chromium',await browser.version(),'worker',init.worker,'startup',init.initMs,'ms width',width)
  console.log('frame dispatch / worker solve / roundtrip ms p50 p95',stats(timings),stats(steps.map(v=>v[0])),stats(steps.map(v=>v[1])))
  console.log('seed, gutter, snow (m)',seed.depth,gutter.depth,snow.snow,'at',after.seconds,'residual',after.residual)
  assert(init.worker && after.worker && width===256 && seed.depth>.002 && gutter.depth>seed.depth)
  assert(Math.abs(after.seconds-16)<1e-6 && after.lag<1e-6 && Math.abs(after.residual)<1e-8)
  assert(snow.depth===0 && Math.abs(snow.snow-.016)<1e-5)
}finally{await browser.close();rmSync(dir,{recursive:true,force:true})}
