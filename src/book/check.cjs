const {chromium}=require('playwright')
const fs=require('fs'),path=require('path')
const {pathToFileURL}=require('url')
const assert=require('node:assert/strict')
const directory=path.resolve(process.argv[2]||'previewsite')
const loc=pathToFileURL(path.join(directory,'打开校园.html')).href
const out=path.resolve(process.argv[3]||'render/portal1')
fs.mkdirSync(out,{recursive:true})
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required']})
 try{
 for(const [name,w,h] of [['desktop',1536,900],['phone',390,844]]){
  const page=await b.newPage({viewport:{width:w,height:h},isMobile:name==='phone',hasTouch:name==='phone'})
  page.setDefaultTimeout(14000)
  const errors=[],network=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,200))})
  page.on('request',r=>{if(r.url().startsWith('http'))network.push(r.url())})
  await page.goto(loc,{waitUntil:'load'})
  await page.evaluate(async()=>{await document.fonts.ready;for(const el of document.querySelectorAll('img[data-img]'))await el.decode()})
  await page.waitForTimeout(420)
  const meta=await page.evaluate(()=>[document.title,document.body.scrollWidth,document.querySelector('#total').textContent,document.fonts.check('80px Title')])
  assert(meta[1]<=w+1,meta)
  await page.screenshot({path:path.join(out,name+'.jpg'),quality:90})
  await page.locator('#forward').click()
  assert.equal(await page.locator('#caption').textContent(),'飞越西苑')
  await page.locator('#back').click()
  await page.locator('.solid[data-watch]').click()
  await page.waitForFunction(()=>document.getElementById('film').videoWidth>0)
  const run=await page.evaluate(async()=>{
   const v=document.querySelector('video'),duration=v.duration
   const seek=async t=>{const promise=new Promise(r=>v.addEventListener('seeked',r,{once:true}));v.currentTime=t;await promise;return v.currentTime}
   v.pause()
   return [duration,v.videoWidth,await seek(Math.min(duration*.7,142.8)),await seek(Math.min(duration*.17,5.8))]
  })
  assert(run[2]>run[3]&&run[3]>0)
  if(run[0]>169){
   for (const [n,t] of [[6,146.75],[2,60.5],[5,136.25],[0,0]]){
    await page.locator('#chapters button').nth(n).click()
    await page.waitForFunction(t=>{const v=document.querySelector('video');return !v.seeking&&v.currentTime>=t&&v.currentTime<t+1.5&&v.readyState>=2},t)
   }
   await page.waitForTimeout(1600)
  }
  await page.screenshot({path:path.join(out,name+'-film.jpg'),quality:88})
  if(name==='phone')await page.locator('#screen [data-dismiss]').tap()
  else await page.keyboard.press('Escape')
  await page.waitForFunction(()=>!document.getElementById('screen').open&&document.querySelector('video').paused)
  assert(await page.evaluate(()=>document.querySelector('video').paused))
  await page.evaluate(()=>document.getElementById('visit').scrollIntoView({behavior:'instant'}))
  await page.waitForTimeout(300)
  await page.screenshot({path:path.join(out,name+'-visit.jpg'),quality:87})
  await page.evaluate(()=>document.getElementById('album').scrollIntoView({behavior:'instant'}))
  await page.waitForTimeout(350)
  await page.screenshot({path:path.join(out,name+'-album.jpg'),quality:89})
  for(let i=1;i<=5;i++){
   await page.locator('#filters button').nth(i).click()
   assert(await page.locator('.item').count()>0)
  }
  await page.locator('#filters button').nth(0).click()
  const n=await page.evaluate(()=>{const m=document.getElementById('more');for(let k=0;k<15&&!m.hidden;k++)m.click();return document.querySelectorAll('.item').length})
  assert.equal(n,parseInt(meta[2]))
  await page.locator('.item').nth(0).click()
  const title=await page.locator('#photoname').textContent()
  await page.locator('#nxt').click()
  assert.notEqual(await page.locator('#photoname').textContent(),title)
  await page.locator('#prev').click()
  await page.evaluate(async()=>document.getElementById('detail').decode())
  assert.equal(await page.locator('#photoname').textContent(),title)
  await page.screenshot({path:path.join(out,name+'-picture.jpg'),quality:88})
  await page.locator('#detail').click()
  assert(await page.evaluate(()=>document.querySelector('#photoBox').classList.contains('zoomed')))
  await page.keyboard.press('Escape')
  assert.equal(await page.locator('dialog[open]').count(),0)
  await page.locator('footer a[href="复原依据.html"]').click()
  await page.waitForURL('**/*%E6%8D%AE.html*',{timeout:2000}).catch(()=>{})
  assert(decodeURI(page.url()).includes('复原依据'))
  await page.locator('a[href$="打开校园.html"]').first().click()
  await page.waitForLoadState('load')
  assert.equal(decodeURI(page.url()),decodeURI(loc))
  console.log(name,JSON.stringify({meta,run,n,errors,network}))
  assert.equal(errors.length,0)
  assert.equal(network.length,0)
  await page.close()
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
