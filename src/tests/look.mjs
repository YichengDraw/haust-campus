import {openBrowser} from './chrome.mjs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
const [file,folder,shots='path:day:1,gate:cloud:1,approach:day:1,room204:day:2,room213:gold:2',width='1280']=process.argv.slice(2)
mkdirSync(folder,{recursive:true})
const browser=await openBrowser({gpu:'nvidia'})
const page=await browser.newPage({viewport:{width:+width,height:Math.round(+width*9/16)}})
let errors=[]
page.on('console',m=>{const t=m.text();if(m.type()==='error'||t.includes('GL_INVALID'))errors.push(t);if(errors.length<4)console.log(m.type(),t.slice(0,3000))})
page.on('pageerror',e=>{console.error(e.stack);errors.push(''+e)})
try{
 const start=Date.now()
 await page.goto(pathToFileURL(resolve(file)).href,{timeout:90000})
 await page.waitForFunction(()=>window.QA||document.querySelector('#error')?.innerText,null,{timeout:60000})
 console.log('start',Date.now()-start,'ms')
 for(const arg of shots.split(',')){
  const [id,key='day',q='1']=arg.split(':')
  const val=await page.evaluate(async([id,key,q])=>{
   const {view,draw,renderer}=window.QA
   view(id,key,+q)
   if(window.QA.climate){
    const climate=window.QA.climate
    for(let i=0;i<40;i++)climate.update(.033,window.QA.style.u.seconds.value+.033*(i+1),window.QA.world.roomOf(window.QA.camera.position)?1:0)
    await climate.hydro.flush()
   }
   const v=draw(),gl=renderer.getContext()
   const status=gl.getError()
   return {v,status,info:renderer.info.memory}
  },[id,key,q])
  console.log(arg,JSON.stringify(val)); if(errors.length)throw Error(errors[0].slice(0,200))
  await page.waitForTimeout(125)
  await page.screenshot({path:resolve(folder,id+'_'+key+q+'.jpg'),type:'jpeg',quality:94})
 }
 if(errors.length>0)throw new Error(errors[0].slice(0,260))
}finally{await browser.close()}
