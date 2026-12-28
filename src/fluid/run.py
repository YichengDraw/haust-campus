"""Sample the actual CAD fixture from the common scene, advance it and write Z-up particle frames."""
from pathlib import Path
import numpy as np, ctypes as ct
import json, time, sys, argparse
from math import pi,cos,sin
from properties import properties
from motion import pose
W=Path(__file__).resolve().parents[1]
scene=json.loads((W/'tmp/whole10/scene.json').read_text())
actors={r['id']:r for r in scene['entities']}
def quat(q):
 x,y,z,w=q
 return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]],dtype='f4')
def kernel(path):
 k=ct.CDLL(str(path.absolute()))
 for name,arg in [('environment','ffffff'),('config','iffffiil'),('nozzle','ffffff'),('contact','f'*15),('obstacle','fffffff'),('advance','f'),('snapshot',''),('insert','ffffff')]:
  f=getattr(k,name);f.argtypes=[{'f':ct.c_float,'i':ct.c_int,'l':ct.c_uint}[v] for v in arg];f.restype=ct.c_int if name in ['advance','snapshot','insert'] else None
 for name in ['metrics','getP','getV']:
  f=getattr(k,name);f.restype=ct.POINTER(ct.c_float)
 return k
def case(key):
 ids={'cup':'hall/valve_1_1','free':'hall/valve_1_0','jet':'210/lab_faucetdemo','art':'209/art_tap','basin':'112/wc_tap5'}
 a=actors[ids[key]];q=quat(a['q']);org=np.array(a['p'],'f')+q@np.array(a['bowl'],'f')
 start=np.array(a['outlet'])-a['bowl']
 res={'id':a['id'],'kind':a['water'],'source':(np.array(a['p'])+q@a['outlet']).tolist(),'rate':a['lpm']/60000,'temperature':a['temperature'],'gravity':9.80665}
 return a,q,org,start,res
def main():
 p=argparse.ArgumentParser()
 p.add_argument('case',choices=['cup','free','jet','art','basin']);p.add_argument('out',type=Path)
 p.add_argument('--samples',type=int,default=192);p.add_argument('--dx',type=float,default=.0068);p.add_argument('--sec',type=float,default=1.5)
 p.add_argument('--steps',type=int,default=22);p.add_argument('--fps',type=int,default=24)
 p.add_argument('--pic',type=float,default=.06);p.add_argument('--tension',type=float)
 p.add_argument('--tilt',type=float);p.add_argument('--wind',type=float,nargs=2,default=[0,0])
 p.add_argument('--jitter',type=int,default=1);p.add_argument('--lib',type=Path,default=Path('tmp/fluid/jet.so'))
 p.add_argument('--stop',type=float,default=500);p.add_argument('--warmup',type=float,default=0)
 p.add_argument('--save',type=int,default=6);p.add_argument('--seed',type=int,default=3478)
 o=p.parse_args();o.out.mkdir(parents=True,exist_ok=True)
 k=kernel(o.lib)
 r,rot,org,src,info=case(o.case)
 kind={'grate':0,'lab':1,'basin':2,'art':3}[r['water']]
 rho,nu,sigma=properties(info['temperature'])
 k.config(kind,o.dx,o.tension or sigma,nu,o.pic,o.steps,o.jitter,o.seed)
 k.environment(rho,*o.wind,0.,1.204,-1)
 info.update(density=rho,viscosity=nu,tension=o.tension or sigma)
 k.nozzle(*src,r['radius'],info['rate'],info['temperature'])
 if o.case=='cup':
  item=actors['hall/drinking_cup_1'];cup=item['vessel']
  initial=rot.T@(np.array(item['p'])-org)
  contact,info['vessel']=pose(0,initial,cup,rot,org,item)
  k.contact(*contact)
 fps=o.fps;assert o.samples%fps==0
 meta=[];start=time.time();times=[];cost=0
 warm=round(o.warmup*fps)
 for f in range(-warm,round(o.sec*fps)):
  t0=time.perf_counter()
  if f>=round(o.stop*fps):k.nozzle(*src,r['radius'],0,info['temperature'])
  for sub in range(o.samples//fps):
   if o.tilt is not None:
    t=f/fps+(sub+1)/o.samples-o.tilt
    if t>=0:
     contact,info['vessel']=pose(t,initial,cup,rot,org,item)
     k.contact(*contact)
   k.advance(1/o.samples)
  n=k.snapshot();cost+=time.perf_counter()-t0
  stats=np.ctypeslib.as_array(k.metrics(),(26,)).copy()
  if not np.isfinite(stats).all():raise ValueError(stats)
  if f>=0 and f%o.save==0:
   name='%05d.f32'%f
   with (o.out/name).open('wb') as io:
    for j,get in enumerate((k.getP,k.getV)):
     x=np.ctypeslib.as_array(get(),(n,3))@rot.T
     if j==0:x+=org
     if not np.isfinite(x).all():raise ValueError('Non finite')
     np.ascontiguousarray(x,'<f4').tofile(io)
   data=dict(info,positionsFile=name,count=n,radius=(3*stats[16]/(4*pi))**(1/3),frame=f,rate=info['rate'] if f<round(o.stop*fps) else 0,statistics=stats.tolist())
   meta.append(data)
   (o.out/'frames.tmp').write_text(json.dumps(meta,default=float));(o.out/'frames.tmp').replace(o.out/'frames.json')
  if f%max(1,fps//2)==0 or f+1==round(o.sec*fps):
   print(f'{o.case} f={f}/{o.sec*fps:.0f} n={n} caught={int(stats[5])} drained={int(stats[3])} escaped={int(stats[4])} active={int(stats[7])} div={stats[9]:.3f}→{stats[10]:.3f} CFL={stats[11]:.2f} level={stats[15]:.4f} clip={stats[17]:.0f} full={stats[18]:.0f} total={time.time()-start:.2f}s solve={cost:.2f}s',flush=True)
if __name__=='__main__':main()
