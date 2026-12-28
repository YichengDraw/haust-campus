from scene import *
from geometry import phys,writejson
from weblib import pack
import os,time
def export_web(s,folder,lib,quick=False):
 t=time.time()
 folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
 for tree in lib.values():
  tree.validate();s.mats.update(tree.mats);s.assets.update(tree.assets)
 meta=s.metadata();meta['shapes']=phys(s)
 meta['sources']={k:str(v) for k,v in s.assets.items()}
 writejson(folder/'proto.json',meta)
 pack(s,folder,meta,lib,quick)
 del meta['sources']
 writejson(folder/'model.json',meta)
 print(f'Web world exported in {time.time()-t:.2f}s',flush=True)
