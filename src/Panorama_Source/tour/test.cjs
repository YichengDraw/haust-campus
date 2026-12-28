const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const [file,folder,...modes]=process.argv.slice(2),has=x=>modes.includes(x);
const start=has('deep')?'#r204':has('end')?'#r213b':'';
fs.mkdirSync(folder,{recursive:true});
let begin=Date.now();
(async()=>{
 const gpu=has('gpu');
 const browser=gpu ? await (await import('../../tests/chrome.mjs')).openBrowser({gpu:Number(process.env.TEST_GPU||0)}) : await chromium.launch({headless:true,args:has('cpu')?['--disable-webgl','--disable-gpu']:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage','--no-first-run']});
 const size=has('compact')?{width:320,height:568}:has('landscape')?{width:740,height:360}:has('mobile')?{width:390,height:844}:{width:1280,height:800};
 const page=await browser.newPage({viewport:size,reducedMotion:has('links')?'reduce':'no-preference',deviceScaleFactor:1,hasTouch:has('mobile'),isMobile:has('mobile')});
 const errors=[],network=[],tests=[],frames=[],rss=[],edges=[];
 const session=await browser.newBrowserCDPSession();
 async function recordMemory(tag){
  const {processInfo}=await session.send('SystemInfo.getProcessInfo');
  const mem=processInfo.filter(i=>i.type==='renderer').map(i=>{
   try{return Number(fs.readFileSync('/proc/'+i.id+'/status','utf8').match(/^VmRSS:\s+(\d+)/m)[1])}catch{return 0}
  });
  rss.push([tag,Math.round(Math.max(...mem)/1024)]);
 }

 const log=(key,passed=true,note='')=>{tests.push({key,passed,note});if(!passed)console.error('CHECK',key,note)};
 page.on('pageerror',e=>{console.error(e);errors.push(String(e))});
 page.on('console',msg=>{if(msg.type()==='error'){console.error('console',msg.text().slice(0,175));errors.push(msg.text().slice(0,175))}});
 page.on('request',req=>{if(/^https?:/.test(req.url()))network.push(req.url().slice(0,200))});
 const snap=async name=>{await page.waitForTimeout(360);await page.screenshot({path:path.join(folder,name+'.jpg'),type:'jpeg',quality:91})};
 const current=async()=>page.evaluate(()=>[location.hash,document.querySelector('h1')?.textContent,document.querySelector('#home svg').style.transform,document.querySelector('#sphere').width,document.querySelector('#sphere').height]);
 const waitFor=async id=>{await page.waitForFunction((id)=>document.querySelector('#title').textContent&&document.getElementById('loading').hidden&&(!id||location.hash==='#'+id &&document.getElementById('tour').dataset.scene===id),id,{timeout:27000});};
 const go=async id=>{await page.evaluate(id=>location.hash=id,id);await waitFor(id)};
 try{
  await page.goto(pathToFileURL(path.resolve(file)).href+start,{waitUntil:'domcontentloaded',timeout:70000});await waitFor('');
  const first=Date.now()-begin;
  const facts=await page.evaluate(()=>({name:document.title,count:DATA.nodes.length,renderer:document.querySelector('canvas').getContext('webgl2')?'webgl2':'2D',ext:!!document.fullscreenEnabled}));
  console.log(facts,first);
  log('启用正确的绘制模式',facts.renderer===(has('cpu')?'2D':'webgl2'),facts);
  log('首屏加载',true,first);
  await recordMemory('first');const initial=await current();
  if(has('deep'))log('直接定位',initial[0]==='#r204',initial[0]);await snap('first');
  await page.click('#browse');await snap('drawer');
  await page.fill('#query','音乐');
  const hits=await page.locator('.card').count();
  log('按名称筛选',hits===2,hits);
  await page.locator('.card').first().click();await waitFor('r213');await snap('music');
  await page.click('#info');await snap('info');
  log('显示证据链接',await page.locator('#sources a').count()>=1);
  await page.keyboard.press('Escape');
  if(!has('mobile')){
   const before=await current();
   await page.mouse.move(440,315);await page.mouse.down();await page.mouse.move(751,422,{steps:5});await page.mouse.up();
   await page.waitForTimeout(100);const after=await current();
   log('鼠标拖动',after[2]!==before[2],[before[2],after[2]]);
   await page.mouse.wheel(0,-300);await page.waitForTimeout(240);
   await page.keyboard.press('r');await page.waitForTimeout(600);
   log('回正',(await current())[2]===before[2]);
   await page.keyboard.press('h');
   log('隐藏界面',await page.locator('#tour.clean').count()===1);
   await page.keyboard.press('h');
  }
  await go('yard');await snap('hero');
  const marker=page.locator('.place:visible').first();
  if(await marker.count()){
   const markerName=await marker.getAttribute('aria-label');
   await marker.click();await page.waitForFunction(()=>location.hash!=='#yard',undefined,{timeout:12000});log('地点跳转',true,markerName);
  }else log('地点跳转',false,'front invisible');
  if(has('all')){
   const ids=await page.evaluate(()=>DATA.nodes.map(n=>n.id));
   for(const id of ids){
    const now=Date.now();await go(id);await page.waitForTimeout(65);
    const [hash,label]=await current();frames.push({id,label,ms:Date.now()-now,arrows:await page.locator('.place:visible').count()});
    if(has('images'))await snap(id);
    if(frames.length%10===0)await recordMemory(id);
   }
   log('全视点逐一读取',frames.length===facts.count,frames.length);
  } else {
   await go('r204');await snap('class');
   await go('gate');await snap('gate');
   await go('sky');await snap('sky');
  }
  if(has('lights')){
   const variants=await page.evaluate(()=>DATA.nodes.filter(n=>n.alt?.length).map(n=>[n.id,n.sky,n.alt[0].sky]));
   for(const [id,first,alt] of variants){
    await go(id);await page.keyboard.down('ArrowLeft');await page.waitForTimeout(95);
    await page.keyboard.up('ArrowLeft');await page.waitForTimeout(50);
    const ori=(await current())[2];
    for(const sky of [alt,first]){
     await page.locator('#light').click();
     await page.waitForFunction(sky=>document.querySelector('#tour').dataset.sky===sky,sky,{timeout:9000});
     if((await current())[2]!==ori)throw Error('angle changed: '+id);
     if(sky===alt&&has('images'))await snap('switch-'+id);
    }
   }
   log('日照切换和角度保持',variants.length===6,variants.length);
   if(has('mobile')){
    const touch=await page.context().newCDPSession(page);
    const x=Math.round(size.width*.42),y=Math.round(size.height*.44);
    const pos=(await current())[2];
    for(const [type,touchPoints] of [['touchStart',[{x,y}]],['touchMove',[{x:x+46,y}]],['touchMove',[{x:x+95,y}]],['touchEnd',[]]]){
     await touch.send('Input.dispatchTouchEvent',{type,touchPoints});
    }
    await page.waitForTimeout(180);
    log('触摸拖动',pos!==(await current())[2]);
   }
  }
  if(has('links')){
   const graph=await page.evaluate(()=>DATA.nodes.map(n=>[n.id,n.links]));
   for(const [src,links] of graph){
    for(const [i,link] of links.entries()){
     await go(src);
     for(let k=0;k<=i;k++)await page.keyboard.press('n');
     const target=page.locator('.place').nth(i);
     const actual=await target.getAttribute('data-target');
     if(actual!==link.id)throw Error('wrong link '+src+' → '+actual);
     await target.click({timeout:3000});await waitFor(link.id);
     edges.push([src,link.id,link.door||'']);
    }
   }
   log('逐个点击所有方向箭头',edges.length===graph.reduce((s,n)=>s+n[1].length,0),edges.length);
  }
  await recordMemory('last');
  const outside=await page.evaluate(()=>[...document.querySelectorAll('header button,footer button,.rail button,#zen')].filter(e=>e.offsetWidth&&!(e.matches('[hidden]'))).filter(e=>{let b=e.getBoundingClientRect();return b.left<0||b.top<0||b.bottom>innerHeight||b.right>innerWidth}).map(x=>x.id));
  log('按钮留在窗口内',!outside.length,outside);
 }catch(e){console.error(String(e).slice(0,460));errors.push(String(e).slice(0,460));await snap('error').catch(()=>{});}
 finally{
  const result={passed:tests.every(i=>i.passed)&&!errors.length&&!network.length,tests,errors,network,frames,rss,edges,ms:Date.now()-begin};
  fs.writeFileSync(path.join(folder,'result.json'),JSON.stringify(result,null,2));
  console.log('RESULT',result.passed,tests.length,errors.length,network.length,result.ms);
  await browser.close();if(!result.passed)process.exitCode=2;
 }
})().catch(e=>{console.error(e);process.exitCode=3});
