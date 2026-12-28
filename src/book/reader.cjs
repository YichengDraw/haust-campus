const {chromium}=require('playwright')
const fs=require('fs'),path=require('path')
const {pathToFileURL}=require('url')
const assert=require('node:assert/strict')
const directory=path.resolve(process.argv[2]||'previewsite')
const loc=pathToFileURL(path.join(directory,'打开校园.html')).href
const out=path.resolve(process.argv[3]||'render/guide')
fs.mkdirSync(out,{recursive:true})
;(async()=>{
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']})
try{
 for(const [w,h] of [[768,920],[320,660],[360,780],[681,720],[920,760],[1024,780]]){
  const page=await b.newPage({viewport:{width:w,height:h},isMobile:w<=400,hasTouch:w<=400})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,145))})
  page.on('request',r=>{if(r.url().startsWith('http'))errors.push(r.url())})
  const snap=async name=>{await page.waitForTimeout(240);await page.screenshot({path:path.join(out,w+'-'+name+'.jpg'),quality:94})}
  const check=async k=>{
   let dims=await page.evaluate(()=>({w:document.body.scrollWidth,links:[...document.querySelectorAll('nav a')].filter(a=>a.offsetWidth).map(x=>[x.textContent,x.offsetTop])}))
   assert(dims.w<=w+1,k+': '+JSON.stringify(dims))
  }
  await page.goto(loc)
  await check('home')
  await page.evaluate(()=>document.querySelector('.timewarp').scrollIntoView({block:'center',behavior:'instant'}));await snap('home')
  if(w===768||w===320){
    await page.locator('.timewarp.flowmovie').click()
    await page.waitForURL(url=>decodeURI(url.href).includes('水流慢镜'))
    await page.waitForFunction(()=>document.getElementById('spinner').hidden)
    await page.locator('#tabs button').last().click()
    await page.waitForFunction(()=>document.getElementById('spinner').hidden)
    assert.equal(await page.locator('#go').getAttribute('href'),'Campus.html#lab')
    await check('water')
    await page.locator('nav a').first().click()
    await page.waitForURL(url=>decodeURI(url.href).includes('打开校园'))
  }
  await page.locator('.timewarp:not(.flowmovie)').click()
  await page.waitForURL(url=>decodeURI(url.href).includes('使用与制作说明'))
  await check('guide')
  await page.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(x=>x.decode()))})
  await snap('top')
  for(let k=0;k<3;k++){
   await page.locator('#tabs button').nth(k).click()
   await page.locator('#slide').press('Home')
   await page.locator('#slide').press('ArrowRight')
   assert.equal(await page.locator('#slide').inputValue(),'1')
   await page.locator('#slide').press('End')
   await page.locator('#slide').press('ArrowLeft')
   assert.equal(await page.locator('#slide').inputValue(),'99')
   await page.locator('#slide').fill('56')
   for (let s=0;s<4;s++){
    await page.selectOption('#lhs',''+s)
    await page.evaluate(async()=>{await document.getElementById('a').decode();await document.getElementById('b').decode()})
    assert.equal(await page.evaluate(()=>document.getElementById('a').naturalWidth),1920)
    await check('left')
   }
   await page.locator('#dual').click()
   assert.equal(await page.locator('#pair').isVisible(),false)
   await page.locator('#dual').click()
   await page.selectOption('#lhs','0')
   await page.selectOption('#rhs',String(k===0?3:k===1?2:1))
   if(k===1){
    await page.evaluate(()=>document.querySelector('#stage').scrollIntoView({behavior:'instant',block:'center'}))
    await snap('split')
   }
  }
  for(const n of ['how','phys','film','source']){
   await page.evaluate(k=>document.getElementById(k).scrollIntoView({behavior:'instant'}),n)
   await check(n)
   if(w===768)await snap(n)
  }
  console.log(w,'12 images decoded, both directions and visibility passed',errors)
  assert.equal(errors.length,0)
  await page.close()
 }
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
