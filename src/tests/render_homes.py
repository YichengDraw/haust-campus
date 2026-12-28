from pathlib import Path
import sys
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'src'),str(base)]
from scene import *
from geometry import export_cycles
from src.neighborhood import build_neighborhood
from materials import palette
s=Scene();palette(s)
s.box((0,25,-.12),(550,550,.24),'courtyard')
s.box((0,.10,1.1),(130,.22,2.2),'powder')
s.box((-47.,30,1.1),(.2,62,2.2),'powder')
build_neighborhood(s)
s.camera('west',(-35,38,1.6),(-64,28,7),32)
s.camera('south',(-10.,24.,1.6),(-24,-5.,8.),31)
s.camera('street',(-3.,-3.,1.7),(16.,-4.,1.9),30)
s.camera('east',(15.,6.,2.),(45.,34,6.),31,sky='gold')
s.camera('overview',(49.,-64,42),(0,25,0.),25)
export_cycles(s,base/'tmp/homes')
