import {openBrowser} from './chrome.mjs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const [file,folder,gpu='1',mode]=process.argv.slice(2)
mkdirSync(folder,{recursive:true})
const b=await openBrowser({gpu:+gpu})
const page=await b.newPage({viewport:{width:1200,height:680}})
const report={errors:[],views:{}}
page.on('pageerror',e=>{report.errors.push(e.stack?.slice(0,500));console.log(String(e).slice(0,340))})
page.on('console',e=>{if(e.type()==='error')console.log(e.text().slice(0,340))})
try{
 await page.goto(pathToFileURL(resolve(file)).href)
 await page.waitForSelector('#enter:enabled',{timeout:45000})
 await page.click('#enter')
 await page.waitForTimeout(650)
 await page.evaluate(()=>QA.freeze(true))
 report.simulation=await page.evaluate(()=>{
   const {phys,climate,input}=QA
   let time=QA.seconds
   function advance(duration){
     for(let i=0;i<duration*30;i++){
       time+=1/30
       const m=input.update(1/30,time)
       climate.update(1/30,time,m.indoor)
     }
   }
   function read(){
     return phys.balls.map(({record:r,body})=>{
       const p=body.translation(),v=body.linvel(),flow=climate.field?.available?climate.field.sample(p.x,p.y,p.z).length():climate.live.windVector.length()*Math.log1p(p.z/.08)/Math.log1p(10/.08)
       return [r.id,...[p.x,p.y,p.z,Math.hypot(p.x-r.p[0],p.y-r.p[1]),Math.hypot(v.x,v.y),flow].map(x=>+x.toFixed(5))]
     })
   }
   climate.preset('day')
   advance(15)
   const day=read()
   climate.preset('storm')
   advance(1)
   const storm=read()
   climate.preset('day')
   advance(15)
   const after=read()
   return {field:climate.field?.available??false,day,storm,after}
 })
 for(const id of ['ball','pitch','pong']){
  report.views[id]=await page.evaluate(id=>{
   const {phys,ui}=QA
   ui.go(id,false,true)
   for(let i=0;i<5;i++)QA.step(.07)
   const ball=phys.ids.get({ball:'ball01',pitch:'ball03',pong:'ball05'}[id])
   const p=ball.body.translation()
   return {p:[p.x,p.y,p.z],offset:Math.hypot(p.x-ball.p.x,p.y-ball.p.y)}
  },id)
  await page.screenshot({path:join(folder,id+'.jpg'),quality:90})
 }
 if(mode==='field'){
  assert.equal(report.simulation.field,true)
  report.stress=await page.evaluate(()=>{
    const {climate,phys,input}=QA
    let time=QA.seconds+32
    // A steady 10-m reference wind; each court samples a different local velocity.
    const result=[]
    for(const temp of [20,-5])for(let j=0;j<16;j++){
      const dir=j*22.5
      climate.configure({dir,temp,force:12,gust:false})
      for(const a of phys.balls)phys.restore(a)
      climate.update(1/30,time,0)
      const points=phys.balls.map(a=>{
        const [x,y,z]=a.record.p
        return {name:a.record.id,local:+climate.field.sample(x,y,z).length().toFixed(3)}
      })
      for(let i=0;i<60;i++){
        time+=1/30
        const m=input.update(1/30,time)
        climate.update(1/30,time,m.indoor)
      }
      phys.balls.forEach((a,j)=>{
        const [x,y,z]=a.record.p,p=a.body.translation()
        points[j].dist=+Math.hypot(p.x-x,p.y-y).toFixed(4)
        points[j].z=+p.z.toFixed(4)
      })
      result.push({dir,temp,points})
    }
    return result
  })
  assert(report.stress.every(x=>x.points.every(p=>p.z>0&&p.dist>=0)))
 }
 console.log(JSON.stringify(report.simulation))
 console.log(JSON.stringify(report.views))
 assert(report.simulation.day.every(s=>s[4]<.005))
 assert(report.simulation.after.slice(0,4).every(s=>s[4]<.08))
 assert(report.simulation.after.every(s=>s[5]<.01))
 assert(Object.values(report.views).every(s=>s.offset<.005))
 assert.equal(report.errors.length,0)
}finally{
 writeFileSync(join(folder,'sport.json'),JSON.stringify(report,null,2))
 await b.close()
}
