"""Trace separate diffuse transport coefficients for each lighting condition."""
import argparse,ctypes as C,os,subprocess,time,sys,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from scene import qmat, ROOT
from concurrent.futures import ThreadPoolExecutor
D=C.c_void_p;I=C.c_int

def kernel():
 import embreex
 loc=Path(embreex.__file__).parent.parent/'embreex.libs'
 lib=next(loc.glob('libembree4-*.so*'));tbb=next(loc.glob('libtbb-*.so*'))
 src=Path(__file__).with_name('transport.cpp')
 so=ROOT/'tmp'/'transport.so'
 if not so.exists() or so.stat().st_mtime<max(src.stat().st_mtime,src.with_name('radiance.cpp').stat().st_mtime):
  dst=so.with_suffix('.'+str(os.getpid())+'.so')
  subprocess.check_call(['g++',str(src),'-o',str(dst),'-shared','-fPIC','-std=c++17','-O3','-ffast-math','-fopenmp','-march=native',str(lib),'-Wl,-rpath,'+str(loc),'-Wl,-rpath-link,'+str(loc)])
  dst.rename(so)
 C.CDLL(str(tbb),mode=C.RTLD_GLOBAL)
 fn=C.CDLL(str(so)).transport
 fn.argtypes=[D,D,I,D,I,D,I,D,I,I,I,I,I,C.c_char_p,C.c_char_p]
 return fn

def pointer(a):
 assert a.flags.c_contiguous
 return D(a.ctypes.data)
def transfer_color(meta):
 rgb={}
 def linear(x):
  return np.where(x>.04045,((x+.055)/1.055)**2.4,x/12.92)
 def shade(k):
  path=meta['sources'][k]
  if not Path(path).exists():
   path=ROOT/('assets/'+k[3:] if k.startswith('fx/') else k)
  with Image.open(path) as im:
   im.thumbnail((128,128))
   sm=np.asarray(im.convert('RGBA'),dtype='f4')/255
  return k,(linear(sm[:,:,:3])*sm[:,:,3:4]).sum((0,1))/max(.001,float(sm[:,:,3].sum()))
 with ThreadPoolExecutor(10) as executor:
  rgb.update(executor.map(shade,sorted({m['tex'] for m in meta['materials'].values() if m.get('tex')})))
 values=[]
 for name,m in meta['materials'].items():
  albedo=linear(np.array([int(m['color'][i:i+2],16) for i in (1,3,5)])/255.)
  albedo*=m.get('gain',1)*rgb.get(m.get('tex'),1)
  albedo*=.961*(1-.91*m.get('metal',0))
  values.append(np.clip(albedo,.004,.908))
 return np.ascontiguousarray(values,'f4')
def lights(meta):
 groups=[]
 # Modelled public-space spill from the street to the front of the site.
 # Explicitly labelled as a lighting assumption, separate from the built fixtures.
 street=dict(kind='AREA',p=[.14,-6.93,6.20],q=[0,0,0,1],target=[2.44,0,.84],size=1.21,size_y=.55,zone='street',night=True,power=74,color=[1.,.738,.484])
 for l in meta['lights']+[street]:
  p=np.array(l['p']);point=l['kind']=='POINT'
  r=qmat(l['q'])
  if 'target' in l:
   n=np.array(l['target'])-p;n/=np.linalg.norm(n)
   e=np.array([0.,0.,1.]) if abs(n[2])<.982 else np.array([0.,1.,0.])
   a=np.cross(e,n);a/=np.linalg.norm(a);b=np.cross(a,n)
  else:a,b,n=r[:,0],r[:,1],-r[:,2]
  if point:p=p+np.array([0.,0.,.243])
  # The hall records in the path-tracer have a spread allowance. Resolve
  # the actual width of the long metal housings in the transfer bake.
  if l['zone']=='shell_structure':a=a*.856;b=b*.165
  else:a=a*l.get('size',.2);b=b*l.get('size_y',l.get('size',.2))
  I=np.array(l.get('color',[1.,1.,1.]))*l['power']
  control=l.get('link','').endswith('_light') or l['zone']=='entrance'
  reach=21.8 if l.get('night') else 10.05 if control else 12.
  groups.append([*p,*a,*b,*n,*I,reach,float(point),float(control)])
 return np.ascontiguousarray(groups,'f4')
def draws(meta):
 u=[]
 def push(chunk,m,transform=None):
  tr=transform or {}
  r=qmat(tr.get('q',[0,0,0,1]))*np.array(tr.get('scale',[1.,1.,1.]))
  rot=np.asarray([*tr.get('p',[0,0,0]),*r.T.flat],'f4')
  info=np.array([chunk['offset']//4,chunk['nv'],chunk['ni'],m],'i4')
  assert chunk['offset']%4==0
  u.append(np.r_[rot.view('i4'),info])
 trees={}
 for c in meta['chunks']:
  if c['zone'].startswith('@'):trees.setdefault(c['zone'][1:],[]).append(c);push(c,0);continue
  a=meta['entities'][c['actor']] if c['actor']>=0 else None
  moving=a and a['kind'] in ('prop','fan','net','flag','foldgate')
  if c['blend'] or c['zone'].startswith('distant') or moving:m=0
  elif a or c['cutout'] or c['detail']>0:m=2
  else:m=1
  push(c,m,a)
 for plant in meta['plants']:
  if plant.get('far'):continue
  for c in trees[plant['id']]:
   push(c,4 if c['cutout'] or c['blend'] else 3,plant)
 return np.ascontiguousarray(u,'i4')
def store(folder):
 planes=np.memmap(folder/'atlas.u8',mode='r',dtype='u1',shape=(4096,4096,12))
 def save(k):
  img=Image.fromarray(np.ascontiguousarray(planes[:,:,k*3:k*3+3]))
  img.save(folder/f'gi{k}.webp',quality=[97,97,98,99][k],method=4)
 with ThreadPoolExecutor(4) as ex:list(ex.map(save,range(4)))
 subprocess.check_call(['node','web/raypack.mjs',str(folder)])
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--input',type=Path,default=Path('tmp/web4'));p.add_argument('--out',type=Path,default=Path('tmp/transfer'))
 p.add_argument('--threads',type=int,default=48);p.add_argument('--rays',type=int,default=96)
 p.add_argument('--small',type=int,default=28);p.add_argument('--lamp',type=int,default=8);p.add_argument('--passes',type=int,default=4)
 p.add_argument('--encode',action='store_true')
 args=p.parse_args();folder=args.out;folder.mkdir(exist_ok=True,parents=True)
 if args.encode:store(folder);return
 t=time.monotonic()
 fn=kernel();meta=json.loads((args.input/'proto.json').read_text());meta['chunks']=json.loads((args.input/'mesh.json').read_text())
 raw=np.memmap(args.input/'raw.bin',mode='r',dtype='u1')
 draw=draws(meta);rho=transfer_color(meta);l=lights(meta)
 angles=[(-1.04,.717),(-2.52,.29),(-.47,.38),(-1.77,.39),(-3.37,.31)]
 suns=np.array([[math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)] for a,e in angles],'f4')
 print('Transport',args,'materials',len(rho),'lights',len(l),'instances',len(draw),'setup',round(time.monotonic()-t,2),flush=True)
 code=fn(pointer(raw),pointer(draw),len(draw),pointer(rho),len(rho),pointer(l),len(l),pointer(suns),args.threads,args.rays,args.small,args.lamp,args.passes,os.fsencode(folder/'atlas.u8'),os.fsencode(folder/'vertex.u8'))
 if code:raise RuntimeError(code)
 (folder/'lighting.json').write_text(json.dumps(dict(suns=suns.tolist(),rays=args.rays,small=args.small,area=args.lamp,bounces=args.passes,lamps=len(l)-1,streetLights=1,nv=sum(c['nv'] for c in meta['chunks']))))
 store(folder)
 print('Ready',folder,round(time.monotonic()-t,1),flush=True)
if __name__=='__main__':main()
