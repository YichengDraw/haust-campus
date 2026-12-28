import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const [file,folder,platform='desktop']=process.argv.slice(2)
const browser=await openBrowser({gpu:'nvidia'});mkdirSync(folder,{recursive:true})
const mobile=platform==='touch',v=mobile?{width:390,height:844}:{width:1440,height:860}
const tab=await browser.newPage({viewport:v,hasTouch:mobile,isMobile:mobile,acceptDownloads:true})
const errors=[],log={}
tab.on('pageerror',e=>{console.log('PageError',e.stack?.slice(0,530));errors.push(String(e))})
tab.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());if(errors.length<3)console.log(m.type(),m.text().slice(0,580))})
tab.on('request',q=>{if(/^https?:/i.test(q.url()))errors.push('external request '+q.url())})
const wait=ms=>tab.waitForTimeout(ms)
const click=async s=>mobile?tab.tap(s,{timeout:6500}):tab.click(s,{timeout:6500})
const snap=async name=>{await wait(240);await tab.screenshot({path:join(folder,name+'.jpg'),quality:96})}
const go=async id=>{await click('[data-open=places]');await click('[data-page=try]');await click('[data-place='+id+']');await wait(365)}
const act=async ()=>{if(mobile)await click('#interact');else await tab.keyboard.press('e');await wait(155)}
try{
 const url=pathToFileURL(resolve(file)).href
 const t=Date.now()
 await tab.goto(url)
 await tab.waitForSelector('#enter:enabled',{timeout:35000})
 log.ready=Date.now()-t
 await snap('cover');await click('#enter');await wait(650);await snap('gate')
 await click('[data-open=weather]');await click('[data-weather=storm]');await click('[data-speed="8"]');await wait(530)
 await snap('storm');await click('[data-weather=day]');await click('#closeDock')
 await go('fountain');await act();await wait(1480)
 await snap('flow')
 log.water=await tab.locator('#readout').innerText()
 assert(parseFloat(log.water.match(/\d+/)?.[0])>7,log.water)
 await act()
 await go('chalk');await act();await click('#clearAll');await click('#closeSlate')
 await go('piano');await act()
 log.note=await tab.innerText('#message')
 assert(log.note.includes('Hz'))
 log.to=await tab.locator('#panorama').getAttribute('href')
 assert(log.to.endsWith('Panorama.html#r213'))
 await click('#panorama')
 await tab.waitForURL('**/Panorama.html#r213',{timeout:14000})
 await wait(1750);await snap('panorama')
 await click('#campus')
 await tab.waitForURL('**/Campus.html#r213',{timeout:16500})
 log.back=tab.url().split('/').at(-1)
 await tab.waitForSelector('#hud:visible',{timeout:38000});await wait(875)
 log.where=await tab.innerText('#here')
 await snap('return')
 console.log('RESULT',JSON.stringify(log),errors.length)
}finally{
 writeFileSync(join(folder,'test.json'),JSON.stringify({errors,log},null,2))
 if(errors.length)process.exitCode=1
 await browser.close()
}

