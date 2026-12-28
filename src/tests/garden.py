from pathlib import Path
import sys
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'src'),str(base)]
from scene import *
from geometry import export_cycles
from materials import palette
from botany import build_tree
s=Scene();palette(s)
s.box((0,0,-.13),(80,80,.26),'garden')
s.box((0,1.82,1.3),(30,.28,2.6),'powder',bevel=.009)
lib={}
for i,(kind,x) in enumerate([('rose',-1.15),('peony',0),('boxwood',1.0),('mondo',.68)]):
 sub=Scene();build_tree(sub,kind,i,1);lib[kind]=sub
 s.plant(kind,(x,-.49 if kind=='mondo' else 0,0))
 s.camera(kind,(x-.24,-1.42,.62 if i!=3 else .31),(x,0 if i!=3 else -.49,[.56,.415,.34,.14][i]),41,ev=.16,aperture=5.6)
s.camera('garden',(0,-3.3,.736),(0,0,.38),31)
export_cycles(s,base/'tmp/garden',trees=lib)
