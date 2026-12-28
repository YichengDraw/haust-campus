const { chromium }=require("playwright")
const assert=require("node:assert/strict"), fs=require('fs'), {pathToFileURL}=require('url'), path=require('path')
const src=pathToFileURL(path.resolve("previewsite/水流慢镜.html")).href
const out=path.resolve(process.argv[2]||"render/microscope1")
fs.mkdirSync(out,{recursive:true})
;(async()=>{
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--disable-gpu','--no-sandbox','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required']})
try{
 for(let [w,h] of [[1440,1024],[390,844],[320,615],[768,1024]]){
  const page=await b.newPage({viewport:{width:w,height:h},isMobile:w<440,hasTouch:w<440})
  page.setDefaultTimeout(8000)
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('request',r=>{if(r.url().startsWith('http'))errors.push(r.url())})
  await page.goto(src,{waitUntil:'domcontentloaded'})
  const ready=async()=>page.waitForFunction(()=>document.getElementById('spinner').hidden&&document.getElementById('movie').readyState>1&&!document.getElementById('movie').seeking)
  await ready()
  const count=await page.locator('#tabs button').count()
  const check=async()=>page.evaluate(()=>[document.body.scrollWidth,document.getElementById('movie').currentTime,document.getElementById('counter').textContent,document.querySelector('#numbers td:last-child').textContent,document.getElementById("flow").textContent])
  const row=await check()
  assert(row[0]<=w+1);assert.equal(row[3],"433,139")
  await page.screenshot({path:path.join(out,w+'.jpg'),quality:92,fullPage:true})
  const set=async(selector,n)=>page.locator(selector).evaluate((s,n)=>{s.value=n;s.dispatchEvent(new Event('input'))},n)
  await set('#shift',781)
  await page.locator('#toggle').click()
  await page.waitForFunction(()=>document.getElementById("movie").currentTime>1.96)
  await page.locator('#toggle').click()
  await set('#time',5);await ready()
  const r=await check();assert(r[1]<.3&&r[2].includes('06 / 84'))
  await page.locator('#next').click();await ready();assert((await check())[2].includes('07 / 84'))
  await page.locator('#prev').click();await ready();assert((await check())[2].includes('06 / 84'))
  await set('#time',83);await ready()
  const end=await check()
  assert(end[1]>3.44&&end[3]==='783,672',JSON.stringify(end))
  if(count===2){
    await page.locator('#tabs button').last().click()
    await ready();let r=await check()
    assert(r[3]==='1,157,666',JSON.stringify(r))
    await set('#time',57);await ready();await set('#shift',485)
    await page.screenshot({path:path.join(out,w+'-lab.jpg'),quality:93,fullPage:true})
    await page.locator('#speed').selectOption('1')
    await page.locator('#toggle').click()
    await page.waitForFunction(()=>document.getElementById("movie").currentTime<1)
    await page.locator('#toggle').click()
    assert(await page.locator('#go').getAttribute('href')==='Campus.html#lab')
  }
  assert.equal(errors.length,0,JSON.stringify(errors))
  console.log(w,count,row[2],row[3],end[3],'steps, scrub and play ok')
  await page.close()
 }
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

