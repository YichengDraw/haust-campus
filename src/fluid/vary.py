from pathlib import Path
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import sys
def trial(p):
 tag,dens,kp,pic,alpha,h,dur=p
 lib=f'tmp/fluid/jet{tag}.so'
 sp.run(['clang++','-std=c++17','-ffast-math','-O3','-march=native','-fPIC','-shared',f'-DREST={dens}f',f'-DSTIFF={kp}f',f'-DADV={alpha}f','fluid/jet.cpp','-o',lib],check=True)
 log=f'log/water_{tag}.log'
 with open(log,'w') as f:sp.run(['python','fluid/run.py','cup',f'tmp/fluid/{tag}','--sec',dur,'--dx',h,'--pic',pic,'--save','12','--lib',lib],stdout=f,stderr=sp.STDOUT,check=True)
 import numpy as np,json
 d=f'tmp/fluid/{tag}/';history=json.load(open(d+'frames.json'))
 heights=[];counts=[]
 for x in history:
  xyz=np.fromfile(d+x['positionsFile'],'f4')[:x['count']*3].reshape(-1,3)
  base=1.081
  pts=xyz[xyz[:,2]<base+.089,2]-base
  counts.append(round(len(pts)*x['statistics'][16]*1e6))
  heights.append(round(float(np.quantile(pts,.957)*1000),1) if len(pts)>10 else 0)
 print(tag, 'ml',counts[::4],counts[-1], 'mm',heights[::4],heights[-1], 'out',x['statistics'][3], 'ratio',round(x['statistics'][10]/max(.0001,x['statistics'][9]),4), 'peakCfl',round(x['statistics'][12],3),flush=True)
if __name__=="__main__":
 jobs=[s.split(':') for s in sys.argv[1:]]
 list(ThreadPoolExecutor(max_workers=8).map(trial,jobs))
