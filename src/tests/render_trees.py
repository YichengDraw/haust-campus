from pathlib import Path
import sys,time
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'src'),str(base)]
from scene import *
from geometry import export_cycles
from botany import build_tree
s=Scene()
s.mat('cement','#dddede',.74,tex='cc/concrete_pavement_02/Diffuse.jpg',normal='cc/concrete_pavement_02/nor_gl.jpg',scale=3.5,world=True)
s.mat('white','#efefea');s.mat('gray','#6a6f74');s.mat('glass','#d8eeee',glass=True)
s.box((0,0,-.13),(200,200,.26),'cement')
s.box((0,10,1.3),(90,.3,2.6),'white',bevel=.016)
s.box((0,10,2.62),(90,.42,.12),'gray',bevel=.02)
s.box((-4.1,5,1.25),(2,2,2.5),'glass',bevel=.05)
s.ball((-4.1,5,1.2),.8,'#e30e17')
s.camera('trees',(0,-32,3.3),(0,0,6.55),34,ev=.05)
s.camera('branches',(-4.5,-4.2,1.5),(-8.,0.,3.95),27,ev=.33)
s.camera('plane',(3.5,-9,4.),(1.5,0,6),32,ev=.08)
s.camera('cypress',(7.6,-5.4,1.7),(8,0,3.2),26,ev=.05)
lib={}
level=int(sys.argv[1]) if len(sys.argv)>1 else 1
for i,(kind,x) in enumerate([('willow',-8),('plane',1.8),('cypress',8.5)]):
 lib[kind]=sub=Scene()
 build_tree(sub,kind,11+i,level)
 s.plant(kind,(x,0,0))
 print(kind,sum(len(v[1]) for v in sub.shapes.values() if hasattr(v[1],'__len__')),flush=True)
export_cycles(s,base/("tmp/trees"+str(level)),trees=lib)
