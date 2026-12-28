"""One common spatial authoring pass. Offline and interactive builds share dimensions and IDs."""
from pathlib import Path
import sys,time,argparse
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src'),str(root)]
from scene import Scene
from materials import palette
from architecture import build_school
from src.neighborhood import build_neighborhood
from src.sports import build_sports
from gate import gate
from landscape import yard,plants
from halllife import build_hall
from geometry import export_cycles

def cameras(s):
 s.camera('approach',(-.2,30.8,1.6),(.1,55,3.65),28)
 s.camera('path',(-.68,7.63,1.59),(.12,52,2.79),31,ev=.85)
 s.camera('yard',(-31,14,1.6),(-6,50,2.9),30)
 s.camera('wall',(-3.65,52.2,1.64),(-12.6,51.52,2.),27,ev=.4)
 s.camera('classA',(-22.66,58.93,1.93),(-28.58,62.882,1.655),20,ev=1.3)
 s.camera('classB',(-29.06,64.04,1.889),(-22.04,60.0,1.947),18,ev=1.38)
 s.camera('axis',(.17,22.84,1.6),(.0,54,4.65),31,ev=.62)
 s.camera('double',(-25.124,17.7,1.5),(-47.8,17.7,3.14),29,ev=.55)
 s.camera('field',(-33.68,18.88,1.46),(-2.18,18.72,3.44),26,ev=.41)
 s.camera('wing',(18.5,28,1.56),(22,48,3.84),25)
 s.camera('hall',(-8.0,56.16,1.93),(17,56.78,2.02),26,ev=.78)
 s.camera('water',(16.95,57.18,1.83),(18.12,55.72,1.24),28,ev=1.1)
 s.camera('stair',(14.05,57.61,1.85),(14.65,51.1,2.41),22,ev=1.3)
 s.camera('stairtop',(15.11,54.14,5.36),(14.40,50.1,3.8),21,ev=1.13)
 s.camera('lobby',(4.725,56.59,5.585),(1,32.,3.35),22,ev=.4)
 s.camera('elevated',(33.,0.,24.),(-4,43,3),29)
 s.camera('football',(-12,24,1.6),(-44.,-2,3.5),27)
 s.camera('westcourt',(-14,10,1.4),(-42,33,4),30)
 s.camera('garden',(1.49,8.22,.6),(2.53,6.1,.42),38,ev=1.74)
 s.camera('flowers',(-5.981,47.89,.661),(-5.532,49.2,.655),35,aperture=4.8)
 s.camera('gatehouse',(4.46,3.48,1.59),(5.61,1.29,1.25),20,ev=1.12)
 s.camera('turn',(-.05,-3.52,1.54),(-3.14,4.19,1.59),33,ev=1.7)
 s.camera('roof',(-19.,-6.,63.),(-1.,33.64,2.),26)
 s.camera('eastcourt',(8.52,11.43,1.52),(26.,39.,2.61),26)
 for r in s.rooms:
  with s.group(r['origin'],r['rz']):
   w,d=r['w'],r['d']
   if r['kind']=='meeting':s.camera('meeting',(.77,d*.52,1.44),(w-.23,d*.55,1.29),26,ev=1.70)
   else:
    s.camera('room'+r['id'],(w-.735,1.045,1.51),(w*.39,d-.54,1.34),20,ev=1.43)
    if r['id']=='102':s.camera('desk',(w*.38,d*.79,1.36),(1.,d*.32,.94),28,ev=1.3)

def assemble():
 t=time.time();s=Scene();palette(s)
 gate(s);yard(s);build_school(s,True);build_hall(s)
 build_neighborhood(s)
 with s.section('sports'):build_sports(s)
 from waypoints import locations
 locations(s);cameras(s);s.validate()
 print(f'Campus assembled {time.time()-t:.2f}s | {len(s.nodes):,} shapes | {len(s.hits):,} collision | {len(s.entities):,} actors | {len(s.plants):,} plantings | {len(s.rooms)} rooms | {len(s.anchors)} anchors',flush=True)
 print(Counter(a['kind'] for a in s.entities),flush=True)
 return s
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('directory');arg.add_argument('--web',action='store_true');arg.add_argument('--quick',action='store_true');args=arg.parse_args()
 s=assemble()
 if args.web:
  from webexport import export_web
  export_web(s,root/args.directory,plants(s,0),args.quick)
 else:
  export_cycles(s,root/args.directory,level=0 if args.quick else 1,trees=plants(s,0 if args.quick else 1))
