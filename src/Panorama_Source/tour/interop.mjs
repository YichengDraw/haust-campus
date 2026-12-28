import {openBrowser} from '../../tests/chrome.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const dir=path.resolve(process.argv[2]),report=path.join(dir,process.argv[3]||'interop');
fs.mkdirSync(report,{recursive:true});
const url=pathToFileURL(path.join(dir,'Panorama.html')).href;
const browser=await openBrowser({gpu:0});
const page=await browser.newPage({viewport:{width:1320,height:800},reducedMotion:'reduce'});
const start=Date.now();
let linkCount=0;
const result={errors:[],external:[],anchors:[],trips:[]};
page.on('pageerror',e=>result.errors.push(String(e).slice(0,120)));
page.on('request',req=>{if(/^https?:/.test(req.url()))result.external.push(req.url().slice(0,150))});
const scene=async k=>page.waitForFunction(k=>document.querySelector('#tour')?.dataset.scene===k&&document.querySelector('#loading').hidden,k,{timeout:40000});
const snap=async k=>page.screenshot({path:path.join(report,k+'.jpg'),type:'jpeg',quality:90});
try{
 await page.goto(url+'#h1ee',{timeout:72000});
 await scene('h1ee');
 const refs=await page.evaluate(()=>DATA.nodes.map(n=>[n.id,n.campus]));
 const anchors=Object.fromEntries(refs);
 const cycle=async (id,audit=false)=>{
  await page.evaluate(id=>location.hash=id,id);await scene(id);
  await snap('out-'+id);
  await page.click('#campus');
  await page.waitForSelector('#hud:visible',{timeout:50000});
  await page.waitForTimeout(850);
  await snap('in-'+id);
  const campus=await page.evaluate(()=>[location.hash.slice(1),document.getElementById('here').textContent]);
  if(audit){
   for(const k of new Set(refs.map(r=>r[1]))){
    await page.evaluate(id=>location.hash=id,k);
    await page.waitForTimeout(165);
    const [label,back]=await page.evaluate(()=>[document.querySelector('#here').textContent,document.querySelector('#panorama').hash.slice(1)]);
    result.anchors.push({campus:k,label,back,mapped:anchors[back],match:anchors[back]===k});
   }
   await page.evaluate(k=>location.hash=k,anchors[id]);await page.waitForTimeout(450);
  }
  const expect=await page.locator('#panorama').getAttribute('href');
  await page.locator('#panorama').click({timeout:12000});
  const back=expect.split('#')[1];await scene(back);
  result.trips.push({src:id,campus:campus[0],label:campus[1],back,match:campus[0]===anchors[id]&&anchors[back]===anchors[id]});
 };
 await cycle('h1ee',true);
 await cycle('r204');
 await cycle('gate');
}catch(e){result.errors.push(String(e).slice(0,300));await snap('error').catch(()=>{})}
finally{
 result.ms=Date.now()-start;
 const failed=result.anchors.filter(a=>!a.match);
 result.passed=result.trips.length===3&&result.trips.every(a=>a.match)&&!failed.length&&!result.errors.length&&!result.external.length;
 fs.writeFileSync(path.join(report,'report.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify({ok:result.passed,n:result.anchors.length,failed:failed.slice(0,5),trips:result.trips,errors:result.errors.slice(0,3),external:result.external.length,ms:result.ms}));
 await browser.close();
}
