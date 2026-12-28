import {openBrowser} from './tests/chrome.mjs'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {strict as assert} from 'node:assert'
const dir='render/launchplay',browser=await openBrowser({gpu:'nvidia',executablePath:'/usr/bin/google-chrome',args:['--autoplay-policy=no-user-gesture-required']})
mkdirSync(dir,{recursive:true})
const ctx=await browser.newContext({viewport:{width:1366,height:780}})
const results=[],errors=[]
ctx.on("page",t=>{t.on('pageerror',e=>errors.push(e.message.slice(0,160)));t.on('request',q=>{if(/^https?:/.test(q.url()))errors.push(q.url())})})
const tab=await ctx.newPage()
const start=pathToFileURL(resolve('previewsite/打开校园.html')).href
const snap=async (page,id)=>page.screenshot({path:dir+'/'+id+'.jpg',quality:90})
try{
 await tab.goto(start)
 await tab.locator('.solid[data-watch]').click()
 await tab.waitForFunction(()=>document.querySelector('video').videoWidth>0||document.querySelector('video').error)
 console.log('codec',await tab.evaluate(()=>[document.querySelector('video').videoWidth,document.querySelector('video').error?.message]))
 await tab.locator('#trailOpen').click()
 for(const [t,title,elem,match] of [['microscope','显微镜旁','#placeSee','Panorama.html#r210b'],['fountain','饮水处 · 接水','#placeGo','Campus.html#fountain'],['keys','琴键前','#placeGo','Campus.html#piano'],['school','西苑上空','#placeSee','Panorama.html#sky']]){
  await tab.locator('#places button').filter({hasText:title}).click()
  const [page]=await Promise.all([ctx.waitForEvent('page'),tab.locator(elem).click()])
  await page.waitForURL('**/'+match,{timeout:22000})
  if (elem==='#placeGo'){
   await page.waitForSelector('#hud:visible',{timeout:50000});await page.waitForTimeout(795)
   await page.keyboard.press('e');await page.waitForTimeout(t==='keys'?280:1250)
   const note=await page.innerText(t==='keys'?'#message':'#readout')
   const where=await page.innerText('#here')
   if(t==='keys')assert(note.includes('Hz'),note)
   else assert(note.includes('mL'),note)
   results.push([t,match,note,where])
  }else{
   await page.waitForSelector('#campus:visible',{timeout:35000});await page.waitForTimeout(1200)
   results.push([t,match,await page.locator('#campus').getAttribute('href')])
  }
  await snap(page,t)
  await page.close()
  await tab.bringToFront()
  assert(await tab.evaluate(()=>document.querySelector('video').paused&&document.querySelector('#trail').open))
 }
 await tab.locator('#resume').click()
 await tab.waitForFunction(()=>!document.querySelector('video').paused)
 assert.equal(errors.length,0)
}finally{
 console.log(JSON.stringify({results,errors}))
 writeFileSync(dir+'/report.json',JSON.stringify({results,errors},null,2))
 await browser.close()
}
