"""Sample resolution convergence in the CAD drinking cup. No changes to rim diameter."""
import numpy as np,math,sys,pathlib
from concurrent.futures import ProcessPoolExecutor
fn='tmp/fluid/jet.so'
def check(params):
 from run import kernel,properties
 dx,hz,offset=params
 k=kernel(pathlib.Path(fn))
 rho,nu,sig=properties(21)
 k.config(0,dx,sig,nu,.06,26,1,3478)
 k.environment(rho,0.,0.,0.,1.204,-1.)
 k.contact(0,-offset,.0043,0,0,1,.037,.037,.089,0,0,0,0,0,0)
 k.nozzle(0,0,.2125,.0042,3.4/60000,21)
 s=[]
 for i in range(hz*10):
  if i==8*hz:k.nozzle(0,0,.2125,.0042,0,21)
  k.advance(1/hz)
  if i+1 in [hz*7,hz*8,hz*10]:
   k.snapshot()
   t=np.ctypeslib.as_array(k.metrics(),(29,)).copy()
   s.append(round(t[16]*t[5]*1.e6,1))
 print(dx,hz,offset,*s,round(t[12],2),round(t[18]),flush=True)
 return [dx,hz,offset,*s]
if __name__=='__main__':
 items=[(d,n,o) for d in (.0062,.0066,.0068,.007,.00725,.0075) for n in (120,144,168) for o in (0,.0075)]
 with ProcessPoolExecutor(8) as pool:
  f=np.array(list(pool.map(check,items))).reshape(-1,2,6)
  for r in sorted(f,key=lambda d:np.mean(np.abs(d[:,4:6]-382.8)))[:5]:print('best',r[:,[0,1,4,5]].flatten(),flush=True)
