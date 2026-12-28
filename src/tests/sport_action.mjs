import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const [file,folder,gpu='1']=process.argv.slice(2)
mkdirSync(folder,{recursive:true})
const b=await openBrowser({gpu:+gpu})
const page=await b.newPage({viewport:{width:1200,height:680}})
const report={errors:[],views:{}}
page.on('pageerror',e=>{report.errors.push(e.stack?.slice(0,500));console.log(String(e).slice(0,340))})
page.on('console',e=>{if(e.type()==='error')console.log(e.text().slice(0,340))})
const snap=async name=>page.screenshot({path:join(folder,name+'.jpg'),quality:92})
try{
 await page.goto(pathToFileURL(resolve(file)).href)
 await page.waitForSelector('#enter:enabled',{timeout:45000})
 await page.click('#enter')
 await page.waitForTimeout(650)
 await page.evaluate(()=>{
  QA.freeze(true)
  QA.climate.preset('day')
  window.advance=seconds=>{
    const n=Math.round(seconds*120)
    let left=n
    while(left>0){
      const k=Math.min(6,left)
      const t=(window.st||QA.seconds)+k/120
      const m=QA.input.update(k/120,t)
      QA.climate.update(k/120,t,m.indoor)
      window.st=t
      left-=k
    }
    QA.draw(.01,true)
  }
 })
 const advance=t=>page.evaluate(s=>advance(s),t)
 for (const id of ['pitch','ball','pong']){
   const item=report.views[id]={}
   await page.evaluate(id=>{
     const {ui}=QA
     ui.go(id,false,true)
     advance(.55)
   },id)
   await snap(id+'0')
   if(id==='ball'){
     await page.keyboard.press('KeyE');await advance(.94)
   }
   await page.keyboard.down('KeyF')
   await advance(.73)
   item.charge=await page.evaluate(()=>{
     const p=QA.phys,a=p.grip||p.nearbyBall(),trace=p.game.preview(a.i,QA.camera.position,p.look,.69,p.assist,!p.grip)
     return {foot:p.foot.toArray(),ball:a.record.id,target:trace.target,n:trace.points.length,end:trace.points.at(-1).toArray()}
   })
   await snap(id+'1')
   await page.keyboard.up('KeyF')
   for(const [j,dt] of (id==='pong'?[.033,.072,.297,.156,.115]:[.183,.512,1.203]).entries()){
     await advance(dt)
     await snap(id+(j+2))
   }
   if(id==='pong'){
     await advance(.33)
     await page.keyboard.down('KeyF')
     await advance(.099)
     await page.keyboard.up('KeyF')
     await advance(.17)
     await snap('pong7')
     await advance(.61)
     await snap('pong8')
   }
   item.score=await page.evaluate(()=>QA.phys.game.score)
   console.log(id,JSON.stringify(item))
 }
 assert.equal(report.errors.length,0)
 for (const id of ['ball','pitch','pong'])assert(report.views[id].charge.target)
 assert(report.views.ball.score.basketball>=2)
 assert(report.views.pitch.score.football===1)
 assert(report.views.pong.score.pingpong>=2)
}finally{
 writeFileSync(join(folder,'action.json'),JSON.stringify(report,null,2))
 await b.close()
}
