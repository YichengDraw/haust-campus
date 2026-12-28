// Linux headless-only WebGL2 entry point. GPU selection is scoped to the
// Chromium child process; neither the machine nor the caller's environment changes.
import { chromium } from 'playwright';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { existsSync } from 'node:fs';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { join, resolve } from 'node:path';

const exec = promisify(execFile);
const statuses = new WeakMap();
const driver = '/usr/share/vulkan/icd.d/nvidia_icd.json';
const systemChrome = '/usr/bin/google-chrome';
const softIds = new Set([false,'cpu','swiftshader','software']);
const prefer = ['--enable-gpu','--use-gl=angle','--use-angle=vulkan',
  '--enable-features=Vulkan','--disable-vulkan-surface','--ignore-gpu-blocklist'];
const software = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'];

async function devices() {
  const {stdout}=await exec('nvidia-smi',[
    '--query-gpu=index,pci.bus_id,name,memory.free,utilization.gpu',
    '--format=csv,noheader,nounits'
  ], {timeout:8000});
  return stdout.trim().split('\n').map(line=>{
    const [index,pci,name,free,load]=line.split(/,\s*/);
    const bus=pci.toLowerCase().slice(-12);
    return {index:+index,bus,name,freeMiB:+free,load:+load||0};
  }).sort((a,b)=>a.load-b.load || b.freeMiB-a.freeMiB);
}

async function probe(browser) {
  const page=await browser.newPage({viewport:{width:160,height:96}});
  try {
    return await page.evaluate(()=>{
      const g=document.createElement('canvas').getContext('webgl2');
      if(!g)throw Error('No WebGL2 context');
      const dbg=g.getExtension('WEBGL_debug_renderer_info');
      const renderer=g.getParameter(dbg?.UNMASKED_RENDERER_WEBGL??g.RENDERER);
      const vendor=g.getParameter(dbg?.UNMASKED_VENDOR_WEBGL??g.VENDOR);
      const px=new Uint8Array(4);
      g.clearColor(.36,.21,.98,1);
      g.clear(g.COLOR_BUFFER_BIT);
      g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,px);
      if(g.getError() || Math.abs(px[0]-92)>2||Math.abs(px[1]-54)>2||Math.abs(px[2]-250)>2)
        throw Error('WebGL2 readback failed: '+px);
      return {renderer,vendor,version:g.getParameter(g.VERSION),rgba:Array.from(px),
        maxTexture:g.getParameter(g.MAX_TEXTURE_SIZE), hardware:/nvidia/i.test(renderer)&&!/swiftshader|llvmpipe/i.test(renderer)};
    });
  } finally {await page.close().catch(()=>{});}
}

export function graphicsStatus(browser) {
  return statuses.get(browser);
}

/**
 * Standard Playwright Browser, launch options forwarded. Extra options:
 * gpu: 'auto' | 'nvidia' | device index | 'swiftshader'.
 * strictGpu: reject software fallback when no real NVIDIA context is available.
 * Set FX_CHROME_GPU only to override the automatic device selection.
 */
export async function openBrowser(options={}) {
  const {gpu=process.env.FX_CHROME_GPU??'auto',strictGpu=false,
         args=[],env={},...launch}=options;
  const cpu=softIds.has(gpu), forced=Number.isInteger(gpu)||/^\d+$/.test(String(gpu));
  const required=!cpu&&(strictGpu||forced||gpu==='nvidia');
  const failures=[];
  let selected;
  if(!cpu) {
    try {
      const gpus=await devices();
      selected=forced?gpus.find(g=>g.index===+gpu):gpus[0];
      if(!selected)throw Error('Requested NVIDIA GPU not present: '+gpu);
    } catch(error) {
      if(required)throw error;
      failures.push(error.message.split('\n')[0]);
    }
  }
  for(const mode of cpu||!selected?['swiftshader']:required?['nvidia']:['nvidia','swiftshader']) {
    const hardware=mode==='nvidia';
    const child={...process.env,...env};
    if(hardware) {
      const tag='pci-'+selected.bus.replace(/[:.]/g,'_')+'!';
      child.DRI_PRIME=tag;
      child.MESA_VK_DEVICE_SELECT_FORCE_DEFAULT_DEVICE='1';
      if(existsSync(driver)){
        child.VK_DRIVER_FILES=driver;
        child.VK_ICD_FILENAMES=driver;
      }
    }
    const config={...launch,headless:true,env:child,
      args:['--allow-file-access-from-files','--disable-dev-shm-usage',
            ...(hardware?prefer:software),...args]};
    let browser;
    try {
      try { browser=await chromium.launch(config); }
      catch(e) {
        if(config.channel || config.executablePath || !existsSync(systemChrome) ||
           !/Executable doesn't exist|not found/i.test(e.message))throw e;
        browser=await chromium.launch({...config,executablePath:systemChrome});
      }
      const webgl=await probe(browser);
      if(hardware&&!webgl.hardware)throw Error('Expected NVIDIA; found '+webgl.renderer);
      if(!hardware&&!/swiftshader/i.test(webgl.renderer))throw Error('Expected SwiftShader; found '+webgl.renderer);
      statuses.set(browser,{mode,webgl,device:hardware?selected:null,failures,chrome:browser.version()});
      if(failures.length)console.warn('[WebGL2] fallback:',failures.join(' | '));
      return browser;
    } catch(e) {
      failures.push(mode+' '+e.message.slice(0,220));
      await browser?.close().catch(()=>{});
      if(required)throw e;
    }
  }
  throw Error('Chromium startup failed: '+failures.join(' | '));
}

// The CLI below exercises a local HTML file, an ES module import, depth testing,
// moving geometry, readPixels and page capture. It is not run when imported.
function sampleHtml() {
  const three=import.meta.resolve('three');
  return `<!doctype html><meta charset="utf-8">
    <title>Open-air court · WebGL2</title>
    <style>html,body{margin:0;background:#132138}canvas{display:block}</style>
    <canvas width=960 height=540></canvas>
    <script type=module>
    import * as T from '${three}';
    const canvas=document.querySelector('canvas'), gl=canvas.getContext('webgl2',{antialias:true,preserveDrawingBuffer:true});
    if(!gl)throw Error('WebGL2 unavailable');
    const renderer=new T.WebGLRenderer({canvas,context:gl,antialias:true});
    renderer.setSize(960,540,false);
    renderer.shadowMap.enabled=true; renderer.shadowMap.type=T.PCFShadowMap;
    const scene=new T.Scene(), camera=new T.PerspectiveCamera(49,960/540,.05,90);
    camera.position.set(5.5,3.48,8.26);camera.lookAt(-.34,1.24,0);
    scene.background=new T.Color(0x98bedc);
    scene.add(new T.HemisphereLight(0xf0f7ff,0xa28972,1.84));
    const sun=new T.DirectionalLight(0xffe6bf,2.64);
    sun.position.set(-4.24,9.6,4.92);sun.castShadow=true;
    Object.assign(sun.shadow.camera,{near:.3,far:35,left:-12,right:12,top:12,bottom:-12});
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.mapSize.set(1024,1024);sun.shadow.bias=-.0003;scene.add(sun);
    const mats=new Map();
    function make(geometry,color,x,y,z){
      if(!mats.has(color))mats.set(color,new T.MeshStandardMaterial({color,roughness:.74}));
      const o=new T.Mesh(geometry,mats.get(color));o.position.set(x,y,z);
      o.castShadow=true;o.receiveShadow=true;scene.add(o);return o;
    }
    const unit=new T.BoxGeometry(1,1,1);
    function box(x,y,z,w,h,d,color){
      const o=make(unit,color,x,y,z);o.scale.set(w,h,d);return o;
    }
    box(0,-.079,0,30,.13,30,0x598e72);
    box(0,.002,0,8,.018,6,0x3d797b);
    for(const side of [-1,1]){
      box(0,.015,3*side,8.07,.012,.069,0xe8e6ca);
      box(4*side,.015,0,.071,.012,6,0xe8e6ca);
    }
    make(new T.TorusGeometry(1.21,.034,8,64),0xe8e6ca,0,.034,0).rotation.x=Math.PI/2;
    box(0,.023,0,.066,.012,6,0xe8e6ca);
    for(let b=-1;b<2;b++){
      const bx=b*8.28;
      box(bx,2.11,-6.8,8.18,4.2,2.45,0x9a5449);
      box(bx,4.48,-6.8,8.26,.82,2.51,0xe8d6b0);
      box(bx,4.94,-6.8,8.43,.17,2.72,0xaf5959);
      for(let i=-2;i<=2;i++)for(let j=0;j<3;j++){
        const x=bx+i*1.57,y=.96+j*1.345;
        box(x,y,-5.53,1.09,.91,.144,0xece6d5);
        box(x,y,-5.442,1.0,.805,.048,0x456175);
        box(x,y,-5.402,.042,.84,.049,0xbecbd1);
        box(x,y-.463,-5.447,1.21,.052,.36,0xadaaa3);
      }
    }
    const sphere=make(new T.SphereGeometry(.64,48,36),0xda652a,0,1,0);
    const seams=[];
    for(let i=0;i<3;i++){
      const o=make(new T.TorusGeometry(.64,.011,8,64),0x342a2a,0,0,0);
      o.rotation.y=i*1.0472;sphere.add(o);seams.push(o);
    }
    const dbg=gl.getExtension('WEBGL_debug_renderer_info');
    function frame(index){
      const t=index/54;
      sphere.position.set(-2.23+4.03*t,.68+1.81*Math.abs(Math.sin(t*Math.PI*2+.4)),.7);
      sphere.rotation.z=-t*7;renderer.render(scene,camera);
    }
    function read(){
      const a=new Uint8Array(960*540*4);
      gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,a);return a;
    }
    function next(){return new Promise(r=>requestAnimationFrame(r));}
    for(let i=0;i<3;i++){frame(0);await next();}
    const before=read(), start=performance.now(), times=[];
    let prev=start;
    for(let i=1;i<=54;i++){
      await next();frame(i);
      const t=performance.now();times.push(t-prev);prev=t;
    }
    gl.finish();const duration=performance.now()-start;
    const after=read();let changed=0,luma=0,squared=0,nonblack=0;
    for(let i=0;i<after.length;i+=4){
      const v=after[i]*.2126+after[i+1]*.7152+after[i+2]*.0722;
      luma+=v;squared+=v*v;if(v>10)nonblack++;
      if(Math.abs(after[i]-before[i])+Math.abs(after[i+1]-before[i+1])+Math.abs(after[i+2]-before[i+2])>24)changed++;
    }
    const size=after.length/4;luma/=size;times.sort((a,b)=>a-b);
    window.result={webgl:gl.getParameter(gl.VERSION),renderer:gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL),
      error:gl.getError(),lost:gl.isContextLost(),pixels:size,nonblack,changed,
      luma:+luma.toFixed(2),sd:+Math.sqrt(squared/size-luma*luma).toFixed(2),
      width:960,height:540,frames:54,milliseconds:+duration.toFixed(1),fps:+(54000/duration).toFixed(2),
      p50ms:+times[27].toFixed(2),p95ms:+times[51].toFixed(2),
      calls:renderer.info.render.calls,triangles:renderer.info.render.triangles};
    </script>`;
}
async function test() {
  const gpu=process.argv.includes('--swiftshader')?'swiftshader':
            process.argv.includes('--gpu')?process.argv[process.argv.indexOf('--gpu')+1]:'nvidia';
  const dir=resolve('tmp/chrome-probe');
  await mkdir(dir,{recursive:true});
  const entry=join(dir,'index.html');
  await writeFile(entry,sampleHtml());
  const browser=await openBrowser({gpu});
  try {
    const status=graphicsStatus(browser), page=await browser.newPage({viewport:{width:960,height:540}});
    const cdp=await browser.newBrowserCDPSession();
    const issues=[];
    page.on('pageerror',e=>issues.push(e.message));
    page.on('console',m=>{if(m.type()==='error')issues.push(m.text());});
    await page.goto(pathToFileURL(entry).href);
    await page.waitForFunction(()=>window.result!==undefined,null,{timeout:30000});
    const output=await page.evaluate(()=>window.result);
    const prefix=join(dir,status.mode);
    await page.screenshot({path:prefix+'.png'});
    const {gpu:card}=await cdp.send('SystemInfo.getInfo');
    const flags=card.featureStatus;
    const processes=(await cdp.send('SystemInfo.getProcessInfo')).processInfo.filter(p=>p.type==='GPU').map(p=>p.id);
    let pmon=[];
    if(status.mode==='nvidia'){
      const {stdout}=await exec('nvidia-smi',['pmon','-c','1','-s','m'],{timeout:8000});
      pmon=stdout.trim().split('\n').map(row=>row.trim().split(/\s+/)).filter(xs=>processes.includes(+xs[1])).map(xs=>xs.join(' '));
    }
    const evidence={...status,launchMode:'headless',protocol:new URL(page.url()).protocol,output,
      systemRenderer:card.auxAttributes.glRenderer,
      features:{vulkan:flags.vulkan,webgl2:flags.webgl2,composition:flags.gpu_compositing},processes,pmon,issues};
    const {changed,nonblack,pixels,sd,error,lost}=output;
    evidence.pass=!error&&!lost&&!issues.length&&changed>1000&&nonblack/pixels>.8&&sd>12&&evidence.protocol==='file:';
    if(status.mode==='nvidia')evidence.pass&&=/NVIDIA/i.test(output.renderer)&&pmon.some(row=>+row.split(' ')[0]===status.device.index);
    else evidence.pass&&=/SwiftShader/i.test(output.renderer);
    await writeFile(prefix+'.json',JSON.stringify(evidence,null,2)+'\n');
    console.log(JSON.stringify(evidence));
    if(!evidence.pass)process.exitCode=1;
  }finally{await browser.close();}
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url))await test();
