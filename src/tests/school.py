from pathlib import Path
import sys,os
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'src'),str(root)]
from materials import palette
from architecture import build_school
from geometry import export_cycles
from src.neighborhood import build_neighborhood
from src.sports import build_sports
from scene import Scene
s=Scene();palette(s)
s.box((0,0,-.088),(750,750,.176),'schoolWalk')
include=['102','103','104','201','212','213','113']
build_school(s,include)
build_neighborhood(s);build_sports(s)
s.camera('approach',(-.2,20,1.6),(.1,55,3.65),30)
s.camera('yard',(-31,14,1.6),(-6,50,2.9),30)
s.camera('wing',(18.5,28,1.56),(22,48,3.84),25)
s.camera('hall',(-8.0,56.16,1.93),(17,56.78,2.02),26,ev=.78)
s.camera('stair',(14.05,57.61,1.85),(14.65,51.1,2.41),22,ev=1.3)
s.camera('stairtop',(15.11,54.14,5.36),(14.40,50.1,3.8),21,ev=1.13)
s.camera('lobby',(4,56.5,5.55),(1,32.,3.),22,ev=.4)
s.camera('elevated',(33.,0.,24.),(-4,43,3),29)
s.camera('football',(-12,24,1.6),(-44.,-2,3.5),27)
s.camera('westcourt',(-14,10,1.4),(-42,33,4),30)
for r in s.rooms:
 if r['id'] not in include:continue
 with s.group(r['origin'],r['rz']):
  w,d=r['w'],r['d']
  if r['kind']=='meeting':s.camera('meeting',(.77,d*.52,1.44),(w-.23,d*.55,1.29),26,ev=1.70)
  else:
   s.camera('room'+r['id'],(w-.735,1.045,1.51),(w*.39,d-.54,1.34),20,ev=1.43)
   if r['id']=='102':s.camera('desk',(w*.38,d*.79,1.36),(1.,d*.32,.94),28,ev=1.3)
export_cycles(s,root/'tmp/school')
