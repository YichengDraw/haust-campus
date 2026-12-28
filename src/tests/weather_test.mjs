/* Run in an isolated Node test directory with three@0.180 and Playwright.
 * Optional argument: exported scene.json. Only rooms and plant metadata are used.
 */
import { readFileSync,writeFileSync,existsSync } from 'node:fs';
import { resolve } from 'node:path';
import http from 'node:http';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import * as T from 'three';

const src=readFileSync(existsSync('weather.js')?'weather.js':'web/weather.js','utf8');
const mod=await import(resolve(existsSync('weather.js')?'weather.js':'web/weather.js'));
const host=process.argv[2]?JSON.parse(readFileSync(resolve(process.argv[2]),'utf8')):{
  plants:[{family:'willow',p:[-3.44,12,0]},{family:'plane',p:[5.3,18,0]}]
};
const metadata={plants:host.plants,rooms:host.rooms};
const scene=new T.Scene(),camera=new T.PerspectiveCamera(64,1.6,.04,250);
camera.position.set(.3,6,1.65);
const fx=mod.createWeather({THREE:T,scene,camera,metadata});
const group=scene.getObjectByName('weather'),drops=scene.getObjectByName('weather.rain');
const uniforms=drops.material.uniforms;
assert(!drops.visible);
fx.update(0,{time:0,rain:0});
assert(group.children.length<=10);
assert(group.getObjectByName('weather.plane'));
assert(group.getObjectByName('weather.willow'));
const map=uniforms.uMap.value.image;
function height(x,y){
  const i=(Math.floor((y+24)*4)*map.width+Math.floor((x+64)*4))*4;
  return (map.data[i]*256+map.data[i+1])/1000;
}
assert.equal(height(0,56),7.66);
assert.equal(height(25,51),7.66);
assert.equal(height(-26,50),7.66);
assert.equal(height(0,52),.003);
assert.equal(height(6,2),3.25);
assert(height(-44,39)>2.6);
assert(height(-43,39)>height(-44,39));
assert.equal(height(-20,18),.018);
assert.equal(height(-3,6),.124);
assert.equal(height(-10.23,44.50),.152);
assert.equal(height(10.17,44.94),.152);
assert.equal(height(-10.1,48.7),.003);
assert.equal(height(4.4,49.1),.208);
assert.equal(height(-31,45),.145);
assert.equal(height(0,6),.005);
assert.equal(fx.shelters,uniforms.uMap.value);
assert.equal(fx.surface.foliage,uniforms.uCanopy.value);
assert(fx.surface.foliage.image.data.some(v=>v>0));
assert.equal(fx.surface.outlets.length,16);
assert.equal(fx.surface.grates.length,6);
const roofArea=fx.surface.outlets.reduce((a,b)=>a+b.area,0);
assert(Math.abs(roofArea-1181.88)<1e-5);
assert(fx.surface.outlets.every(o=>o.z===.127 && o.y===(o.face===1?66.308:47.291)));
fx.update(.1,{time:7.,rain:1,evening:1.4,wind:1});
assert(drops.visible && uniforms.uRain.value>0 && uniforms.uRain.value<.5);
fx.update(2.,{time:9.,rain:1,indoor:1,evening:1.4,wind:1});
assert(uniforms.uRain.value>.99 && !group.getObjectByName('weather.pollen').visible);
const impacts=group.getObjectByName('weather.impacts').geometry;
assert(impacts.instanceCount<drops.geometry.instanceCount*.5 && impacts.instanceCount>2000);
const version=impacts.attributes.aRain.version;
camera.position.x+=1.1;fx.update(0,{time:9,rain:1});
assert.equal(impacts.attributes.aRain.version,version);
camera.position.x+=1.6;fx.update(0,{time:9,rain:1});
assert.equal(impacts.attributes.aRain.version,version+1);
camera.position.z=25;fx.update(.016,{time:9,rain:1});
assert(!group.getObjectByName('weather.impacts').visible);
camera.position.z=1.66;
fx.update(2.,{time:11.,rain:-4});
assert(!drops.visible);
fx.update(0,{time:0,rain:0});
const speeds=[0,1,2.8,4.6,7.2,9.1,12.8,15.1,18.2,22.8,26.9,31.7,34.];
for (const [grade,speed] of speeds.entries()){
  fx.update(3,{time:3*(grade+1),windVector:new T.Vector2(-speed,0),precip:50,rain:1});
  assert.equal(fx.surface.beaufort,grade);
  assert(Math.abs(uniforms.uVelocity.value.x+speed*.62)<.001);
  assert(Math.abs(uniforms.uVelocity.value.y)<.001);
}
assert(Math.abs(fx.surface.outlets.reduce((n,p)=>n+p.flow,0)-roofArea*.90*50/3600)<.01);
assert(fx.surface.outlets.every(o=>o.face*(o.landingY-o.y)>.04));
fx.update(.5,{time:40,precip:12,rain:.35,snow:.65,temperature:1});
assert(Math.abs(fx.surface.rainRate-4.2)<1e-5&&Math.abs(fx.surface.snowRate-7.8)<1e-5);
fx.update(3,{time:43,precip:5,temperature:-3});
assert.equal(fx.surface.rainRate,0);
assert(group.getObjectByName('weather.snow').visible);
assert(!drops.visible);
assert(fx.surface.outlets.every(o=>o.flow>0)); // stored water drains after the shower
fx.update(100,{time:143,precip:0});
assert(fx.surface.outlets.every(o=>o.flow<.001));
assert(!group.getObjectByName('weather.snow').visible);
assert(!group.getObjectByName('weather.drips').visible);
for(const o of group.children){
  for(const a of Object.values(o.geometry.attributes))assert(a.array.every(Number.isFinite));
}
let disposed=0;
for(const o of group.children){
  o.geometry.addEventListener('dispose',()=>disposed++);
  o.material.addEventListener('dispose',()=>disposed++);
}
const expected=2*group.children.length;
fx.dispose();fx.dispose();fx.update(1,{time:9});
assert.equal(disposed,expected);assert.equal(scene.children.length,0);
console.log('unit ok:',host.plants.length,'plants;',metadata.rooms?.length||0,'rooms, surface, interpolation, release');
const base=new URL('./',import.meta.resolve('three'));
const routes={
  '/': '<!doctype html><body style="margin:0"></body>',
  '/weather.js':src,
  '/weatherWater.js':readFileSync(resolve(existsSync('weatherWater.js')?'weatherWater.js':'web/weatherWater.js')),
  '/three.module.js':readFileSync(new URL('three.module.js',base)),
  '/three.core.js':readFileSync(new URL('three.core.js',base))
};
const server=http.createServer((req,res)=>{
  const out=routes[req.url];if(!out){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',req.url==='/'?'text/html':'text/javascript');
  res.end(out);
});
await new Promise(yes=>server.listen(0,'127.0.0.1',yes));
let browser;
try{
  browser=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await browser.newPage({viewport:{width:1024,height:640}});
  const errors=[];
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text());});
  await page.goto('http://127.0.0.1:'+server.address().port+'/');
  await page.evaluate(async metadata=>{
    const T=await import('/three.module.js');
    const {createWeather}=await import('/weather.js');
    const scene=new T.Scene(),camera=new T.PerspectiveCamera(61,1.6,.04,250);
    const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
    renderer.setSize(1024,640);renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.NoToneMapping;
    document.body.appendChild(renderer.domElement);
    camera.up.set(0,0,1);
    const fx=createWeather({THREE:T,scene,camera,metadata});
    const testRoom=new T.Mesh(new T.BoxGeometry(7.4,5.9,3.32),new T.MeshBasicMaterial({color:0x3b4845,side:T.BackSide}));
    testRoom.position.set(1.,62.,1.95);scene.add(testRoom);
    const floor=new T.Mesh(new T.PlaneGeometry(128,128),new T.MeshBasicMaterial({color:0x405056}));
    floor.position.z=.005;scene.add(floor);
    const wall=new T.Mesh(new T.BoxGeometry(33,.22,3.77),new T.MeshBasicMaterial({color:0x324137}));
    wall.position.set(0,16.,1.87);scene.add(wall);
    const solid=new T.MeshBasicMaterial({color:0x977f6c});
    function box(x,y,z,w,l,h,mat=solid){
      const o=new T.Mesh(new T.BoxGeometry(w,l,h),mat);o.position.set(x,y,z);scene.add(o);
    }
    box(20.95,47.67,4.,5.3,.17,8.);
    box(29.05,47.67,4.,4.6,.17,8.);
    box(25.3,47.67,.575,4.4,.17,1.15);
    box(25.3,47.67,5.44,4.4,.17,5.10);
    for(const x of [24.,25.2,26.405])box(x,47.61,2.04,.062,.08,1.96);
    const pipeMat=new T.MeshBasicMaterial({color:0xdfded0});
    const pipe=new T.Mesh(new T.CylinderGeometry(.062,.062,7.6,16),pipeMat);
    pipe.rotation.x=Math.PI/2;pipe.position.set(20.95,47.455,4.);scene.add(pipe);
    const mouth=new T.Mesh(new T.CylinderGeometry(.061,.061,.19,16,1,true),pipeMat);
    mouth.position.set(20.95,47.385,.127);scene.add(mouth);
    box(20.95,47.453,.195,.114,.11,.133,pipeMat);
    box(20.95,47.298,.127,.087,.007,.083,wall.material);
    const sun=new T.Vector3(.24,.5,.84).normalize();
    let previous;
    function render(loc,look,rain,indoor,evening,time,extra={}){
      camera.position.fromArray(loc);camera.lookAt(...look);
      scene.background=new T.Color(evening>.5?0x19232d:0x9bb5c1);
      fx.update(3,{time,wind:.51,rain,indoor,evening,sun,...extra});renderer.render(scene,camera);
      const gl=renderer.getContext(),a=new Uint8Array(4*1024*640);gl.readPixels(0,0,1024,640,gl.RGBA,gl.UNSIGNED_BYTE,a);
      let nonflat=0;for(let i=4;i<a.length;i+=4)if(a[i]!==a[0]||a[i+1]!==a[1]||a[i+2]!==a[2])nonflat++;
      let change=0;
      if(previous)for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-previous[i])>3)change++;
      previous=a;
      return {calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,nonflat,change};
    }
    window.wx={render,release:()=>{fx.dispose();renderer.render(scene,camera);return renderer.info.memory;}};
  },metadata);
  const params={
    shower:[[0,8,1.62],[.1,13,.53],1,0,0,10.4],
    damp:[[0,8,1.42],[0,10.2,0],1,0,.83,10.51],
    dry:[[0,8,1.62],[.1,13,.53],0,0,0,10.4],
    room:[[1,62,1.56],[1,63,1.5],1,1,0,3.25],
    sky:[[0,8,1.62],[0,36,24],0,0,0,3.8],
    leaves:[[0,8,1.62],[-3.64,13.89,3.8],0,0,0,5.3],
    drizzle:[[0,8,1.62],[.1,13,.53],1,0,0,8.,{precip:1.2,windVector:{x:-.4,y:1.1}}],
    storm:[[0,8,1.62],[.1,13,.53],1,0,0,11.,{precip:95,windVector:{x:-18.1,y:2.2},flash:.47}],
    outlet:[[21.22,46.88,.23],[20.95,47.30,.124],1,0,0,14.,{precip:88,windVector:{x:0,y:-2.1}}],
    eaves:[[21.14,44.31,4.59],[19.54,47.48,7.43],1,0,0,17.,{precip:78,windVector:{x:.64,y:-1.1}}],
    snow:[[0,8,1.62],[.1,13,.53],0,0,0,61.,{precip:5,temperature:-3,windVector:{x:-.5,y:1.2}}],
    mixed:[[0,8,1.62],[.1,13,.53],.5,0,0,64.,{precip:9,snow:.5,temperature:.8,windVector:{x:2.2,y:-1.1}}],
    window:[[25.,49.406,1.84],[25.,44.,2.31],0,1,0,67.,{precip:6,temperature:-3}],
    indoors:[[1,62,1.56],[1,63,1.5],1,1,0,70.,{precip:102,snow:.41,haze:.42,windVector:{x:32.,y:8.7}}],
    haze:[[0,8,1.62],[.1,13,.53],0,0,0,73.,{precip:0,haze:.93}],
  };
  for(const [key,args] of Object.entries(params)){
    const info=await page.evaluate(args=>window.wx.render(...args),args);
    console.log(key,info);
    if(errors.length)throw Error(errors.join('\n').slice(0,4000));
    if(key==='room'||key==='indoors')assert.equal(info.nonflat,0);
    await page.screenshot({path:'weather_'+key+'.png'});
  }
  const motion=await page.evaluate(args=>{
    const first=window.wx.render(...args);
    const rerender=window.wx.render(...args);
    args[5]+=.087;
    const shifted=window.wx.render(...args);
    args[2]=0;
    const dry=window.wx.render(...args);
    return {repeat:rerender.change,fall:shifted.change,dry:dry.change};
  },params.shower);
  assert(motion.repeat<20 && motion.fall>500 && motion.dry>500);
  console.log('rain changed pixels',motion);
  const modes=await page.evaluate(params=>{
    const result={};
    for(const key of ['drizzle','storm','snow','window','mixed','outlet']){
      const args=params[key];window.wx.render(...args);
      args[5]+=.08;
      result[key]=window.wx.render(...args).change;
    }
    return result;
  },params);
  console.log('weather movement',modes);
  assert(modes.snow>400 && modes.window>50 && modes.mixed>500 && modes.storm>modes.drizzle && modes.outlet>50);
  const after=await page.evaluate(()=>window.wx.release());
  assert.equal(after.textures,0);
  assert.equal(errors.length,0);
  console.log('WebGL2 smoke ok, Three '+T.REVISION);
}finally{await browser?.close();server.close();}
