from pathlib import Path
import sys
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'src'),str(base)]
from scene import *
from geometry import export_cycles
from src.sports import build_sports
from materials import palette
s=Scene();palette(s)
s.box((0,25,-.12),(310,310,.24),'courtyard')
s.box((0,.10,1.25),(130,.22,2.5),'powder')
s.box((36.,29,1.25),(.2,59,2.5),'powder')
build_sports(s)
s.camera('hoop',(13.6,12.,1.3),(18.,4.,2.83),32)
s.camera('ball',(17.95,10.47,.22),(17.65,10.03,.135),47,aperture=3.5)
s.camera('soccer',(-19.,10.1,1.2),(-36.,24.,.53),26)
s.camera('pp',(31.8,4.6,1.3),(33.3,6.4,.99),31)
s.camera('goal',(-10.5,18,1.54),(-6.,18,.86),30)
s.camera('sport',(-6,21,53),(-6.,18,0.),23)
export_cycles(s,base/'tmp/sport')
