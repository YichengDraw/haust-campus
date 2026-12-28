"""Two-storey recessed gallery and flanking classroom wings. Z-up in metres."""
from math import sin,cos,tan,atan2,pi,sqrt,ceil
from random import Random
import sys,math
from pathlib import Path
from scene import *
from rooms import *
import graphics as gfx
import retrofit
T=TH
def choose_floor(k):
 return {'class':'concreteClass','meeting':'terrazzoGray','music':'floorWood','media':'floorWood','wc':'floorCold','office':'floorWhite','lab':'terrazzoGray','nap':'concreteClass','computer':'floorCold','reading':'floorWood','dining':'floorWhite','infirmary':'floorWhite','art':'terrazzoGray'}.get(k,'terrazzoGray')
def between(s,x0,x1,y0,y1,z0,z1,m,hit=False,bevel=0,detail=0):
 if x1-x0<.00008 or y1-y0<.00008 or z1-z0<.00008:return
 s.box(((x0+x1)*.5,(y0+y1)*.5,(z0+z1)*.5),(x1-x0,y1-y0,z1-z0),m,bevel=bevel,hit=hit,detail=detail)
def material_in(room):
 if room['id']=='207':return 'whiteDado',1.365
 if room['kind']=='class':return 'blueWall',1.552
 if room['kind'] in ('lab','art','computer','dining'):return 'blueWall',1.59
 if room['kind']=='wc':return 'floorWhite',2.0
 if room['kind']=='nap':return 'graypaint',1.10
 return 'powder',0.
def window(s,room,hole,i,outside=True):
 w,d,k=room['w'],room['d'],room['kind']
 cy,b,z,h=hole
 x=-.118 if outside else w+.119
 sign=-1 if outside else 1
 frame='sash';f=.051;trans=.049
 glass='frosted' if k=='wc' else 'glass' if outside else 'lightGlass'
 slide_h=min(h-.122,1.20 if h>1.6 else .66)
 h0=h-slide_h-.066;join=z+h0
 if k=='class':h0=.66 if outside else .704
 with s.group((x,cy,z)):
  for u in (+1,-1):
   s.box((0,u*(b/2-f/2),h/2),(.078,f,h),frame,bevel=.0022)
   s.box((sign*.038,u*(b/2-.014),h*.5),(.018,.036,h),frame,bevel=.002,detail=1)
  for u in (f/2,h-f/2):
   s.box((0,0,u),(.082,b-2*f,f),frame,bevel=.002)
  s.box((0,0,h0),(.086,b-2*f,.060),frame,bevel=.002)
  s.box((0,0,-.023),(.334,b+.046,.046),'sill',bevel=.007)
  if h0>f+.032:
   s.box((0,0,(f+h0-.025)/2),(.011,b-2*f,h0-f-.025),glass,hit='glass')
   if k!='class':s.box((0,0,(h0+f)/2),(.036,.036,h0-f),'frame',bevel=.001)
  mid_h=(h0+h-.017)*.5;lh=h-f-h0-.036;half=b*.5-f+.008
  def sash():
   for v in (-1,1):
    s.box((0,v*(half/2-.015),0),(.029,.032,lh),'frame',bevel=.0017)
    s.box((0,0,v*(lh/2-.017)),(.030,half-.06,.034),'frame',bevel=.0017)
   s.box((0,0,0),(.008,half-.052,lh-.048),glass)
   s.collider((0,0,0),(.026,half,lh),surface='glass')
   s.box((-sign*.016,half/2-.019,0),(.009,.016,lh-.05),'seam',detail=1)
  with s.group((.017*sign,(b*.5-f)*.5,mid_h)):sash()
  if k!='wc':
   with s.actor(('out_win' if outside else 'in_win')+str(i),'slide',(-.018*sign,-(b*.5-f)*.5,mid_h),delta=[0,half-.038,0],label='推拉窗',role='window',duration=.59,open=(outside and i==1 and room['id'] in ('102','104','107','109','202','206','207','214'))):
    sash()
    s.box((-sign*.033,half/2-.023,-lh*.277),(.035,.019,.117),'doorRim',bevel=.004,detail=1)
    s.box((-sign*.042,half/2-.023,-lh*.277),(.029,.025,.071),'hinge',bevel=.004,detail=1)
  else:
   with s.group((-.018*sign,-(b*.5-f)*.5,mid_h)):sash()
  if outside:
   s.box((sign*.102,0,h+.032),(.125,b+.09,.055),'coping',bevel=.006)
   if room['floor']==1 and k not in ('music','meeting','class'):
    for v in (.10,1.06,h-.086):
     s.box((-.138,0,v),(.022,b-.005,.021),'ironGray',detail=1)
    for j in range(1,10):
     u=(j/10-.5)*b
     s.rod((-.136,u,.087),(-.136,u,h-.073),.0057,'ironGray',n=6,detail=1)
def leaf(s,wide,height,hand,slotted,paint):
 # Leaf origin at hinge. X is the outward facing normal. hand gives the Y direction.
 m=paint;b=wide;h=height
 def part(depth,y,z,dx,dy,dz,mat=m,bev=.0024,detail=0):
  s.box((depth,hand*y,z),(dx,dy,dz),mat,bevel=bev,detail=detail)
 if slotted==2:
  retrofit.floral_leaf(part,b,h)
 elif slotted:
  zl,zh=.92,1.90;sb=.146
  part(0,b/2,zl/2,.047,b,zl)
  part(0,b/2,(h+zh)/2,.047,b,h-zh)
  for y in (.085,b/2,b-.085):
   part(0,y,(zl+zh)/2,.047,.17 if y!=b/2 else .046,zh-zl)
  for y in (.25*b+.072,.75*b-.072):
   wid=b/2-.193
   part(0,y,(zl+zh)/2,.012,wid,zh-zl,'glass',.001)
   for u in (-1,1):
    for sign in (-1,1):
     part(u*.0235,y+sign*wid/2,(zh+zl)/2,.009,.018,zh-zl,'doorInset',.001,1)
     part(u*.024,y,(zh+zl)/2+sign*(zh-zl)/2,.01,wid,.021,'doorRim',.001,1)
  for i in range(4):
   part(0.,b*.5,.165+i*.035,.048,.46,.013,'doorInset',.002,1)
 else:
  part(0,b/2,h*.5,.049,b,h)
  for sign in (-1,1):
   for y in (b*.263,b*.737):
    for z,ph in ((.25,.273),(.766,.545),(1.462,.63),(1.945,.21)):
     pw=.305
     if z+ph/2>height-.025:continue
     part(sign*.025,y,z,.004,pw,ph,'doorInset',.003)
     part(sign*.027,y,z,.005,pw-.023,ph-.023,m,.002)
     for edge in (-1,1):
      part(sign*.031,y+edge*pw/2,z,.009,.011,ph,'doorRim',.002,1)
      part(sign*.031,y,z+edge*ph/2,.009,pw,.013,'doorRim',.002,1)
 for sign in (-1,1):
  part(sign*.028,b-.079,1.013,.016,.061,.204,'alum',.007)
  y=hand*(b-.079);z=1.055
  s.rod((sign*.028,y,z),(sign*.075,y,z),.017,'chrome',n=10)
  s.box((sign*.076,y-hand*.057,z),(.019,.139,.023),'chrome',bevel=.008)
  s.rod((sign*.03,y,.97),(sign*.039,y,.97),.014,'brass',n=12,detail=1)
  part(sign*.04,b-.079,.969,.004,.003,.013,'charcoal',.001,1)
 for z in (.19,1.10,1.965):
  s.rod((.023,0,z-.056),(.023,0,z+.056),.012,'hinge',n=10,detail=1)
 s.collider((0,hand*b*.5,h/2),(.052,b,h),surface='door')
def door(s,r,opening,i):
 w=r['w'];d=r['d'];y,width=opening;k=r['kind']
 hand=1 if y<d*.5 else -1
 h=2.145
 # A clear passage and a continuous threshold join the classroom to the gallery.
 between(s,w,w+TH,y-width/2,y+width/2,-.022,.0015,'stepGray')
 for u in [-1,1]:
  s.box((w+.125,y+u*(width/2-.024),h/2),(.276,.048,h),'doorRim',bevel=.002,hit='stone')
  s.box((w+.12,y+u*(width/2+.01),h/2),(.27,.029,h+.042),'doorWhite',bevel=.0015)
  s.box((w+.163,y+u*(width/2-.05),h*.5),(.045,.014,h-.05),'doorInset')
 s.box((w+.122,y,h-.021),(.28,width,.044),'doorRim',bevel=.003)
 tw=width-.109
 at=(w+.222,y-hand*(tw/2),.015)
 selected=(i==len(r['doors'])-1 and r['id'] in {'102','105','107','110','113','201','204','207','213'})
 if k=='meeting':selected=True
 with s.actor('door'+str(i),'hinge',at,angle=-hand*1.61,label=r['name']+'门',role='door',open=selected,room=r['id'],duration=.66):
  leaf(s,tw,h-.073,hand,2 if k=='class' and r['id']!='207' else k in ('lab','art','reading','computer','dining','media'),'chalkPlastic' if r['id']=='207' else 'door')
 if r['id']=='207':
  for k0 in [-1,1]:
   s.box((w+.116,y+k0*(width/2-.021),2.357),(.084,.042,.416),'doorInset')
   s.box((w+.116,y,2.357+k0*.187),(.084,width,.042),'doorInset')
  s.box((w+.116,y,2.357),(.015,width-.074,.348),'glass',hit='glass')
 if i==len(r['doors'])-1 and r['id']!='207':
  s.box((w+TH+.018,y,2.425),(.043,.563,.21),'alum',bevel=.007)
  s.panel((w+TH+.041,y,2.425),.536,.190,gfx.placard(s,r),pi/2)
  for q in (-1,1):
   s.rod((w+TH+.04,y+q*.269,2.425),(w+TH+.047,y+q*.269,2.425),.005,'chrome',n=8,detail=1)
def split_wall(s,r,outer):
 w,d,h=r['w'],r['d'],r['h']
 x=-.12 if outer else w+.12
 xs=-1 if outer else 1
 ins=0 if outer else w;outs=x+xs*T/2
 inner,band=material_in(r)
 ground=r['floor']==1
 def fill(a,b,low,high):
  if high-low<.001 or b-a<.001:return
  between(s,x-T/2,x+T/2,a,b,low,high,'powder',hit='stone')
  if band>low:
   y=ins-xs*.0018
   between(s,y-.002,y+.002,a,b,low,min(band,high),inner)
  if low<.104:
   y=ins-xs*.007
   between(s,y-.006,y+.006,a,b,low,min(.104,high),'wallbase')
  if outer:
   for e,f,m in [(0.,.42 if ground else .19,'creamTile'),(.42 if ground else .19,h-.33,'facade'),(h-.33,h,'ivoryTile')]:
    between(s,outs-.009,outs+.002,a,b,max(low,e),min(high,f),m)
  else:
   between(s,outs-.0005,outs+.005,a,b,low,min(1.59,high),'blueCorridor')
   between(s,outs-.0005,outs+.009,a,b,low,min(.124,high),'wallbase')
 wnd=r['windows'] if outer else r['right_windows']
 holes=[(cy-b/2,cy+b/2,z,z+wh) for cy,b,z,wh in wnd]
 if not outer:holes+=[(cy-b/2,cy+b/2,0,2.56 if r['id']=='207' else 2.145) for cy,b in r['doors']]
 y=0
 for a,b,lo,hi in sorted(holes):
  fill(y,a,0,h);fill(a,b,0,lo);fill(a,b,hi,h);y=b
 fill(y,d,0,h)
 for j,hole in enumerate(wnd):window(s,r,hole,j,outer)
 if not outer:
  for j,hole in enumerate(r['doors']):door(s,r,hole,j)
def room_shell(s,r):
 w,d,h=r['w'],r['d'],r['h'];k=r['kind']
 lower,band=material_in(r)
 between(s,0,w,0,d,-.021,0,('waxLight' if r['id']=='207' else 'waxOld') if k=='class' else choose_floor(k))
 if k=='class' and r['id']!='207':retrofit.class_ac(s,r)
 for side in (-1,1):
  y=0 if side<0 else d
  # Each room owns the half of a party wall on its side.
  lo=y-TH*.5 if side<0 else y
  between(s,-T,w+T,lo,lo+.12,0,h,'powder',hit='stone')
  if band:
   y1=y-side*.002
   between(s,0,w,y1-.0021,y1+.0021,0,band,lower)
  s.box((w*.5,y-side*.007,.055),(w,.014,.11),'wallbase',bevel=.002)
  between(s,-T-.009,-T+.002,lo,lo+.12,0,h,'facade')
  between(s,w+T-.001,w+T+.005,lo,lo+.12,.0,1.59,'blueCorridor')
 split_wall(s,r,True);split_wall(s,r,False)
 for pos in ([d/2] if 5<d<12 else [d*.25,d*.5,d*.75] if d>12 else []):
  s.box((w/2,pos,h-.107),(w,.234,.214),'ceiling',bevel=.008)
  for a in [.064,w-.064]:
   s.box((a,pos,h-.197),(.128,.233,.394),'ceiling',bevel=.005)
 for x in (.05,w-.05):
  s.box((x,d/2,h-.042),(.10,d,.084),'ceiling',bevel=.008)
 # Surface-mounted conduits running above each row of windows.
 for x in (.034,w-.034):
  s.rod((x,0,h-.263),(x,d,h-.263),.011,'pvc',n=7,detail=1)
  for y in range(1,ceil(d)):
   s.box((x,y,h-.263),(.032,.021,.031),'drain',detail=1)

def rooms(s,include=True,selection=None):
 from rooms import make_rooms
 if include:from interiors.furnish import furnish
 for r in make_rooms():
  if selection and r['id'] not in selection:continue
  s.rooms.append(r)
  with s.group(r['origin'],r['rz']):
   with s.section('shell_'+r['id'],namespace=r['id']):
    room_shell(s,r)
   with s.section('room_'+r['id'],namespace=r['id']):
    if include and (include==True or r['id'] in include):furnish(s,r)

def slab(s,x0,x1,y0,y1,z,top,ground=False):
 low=-.19 if ground else z-.20
 between(s,x0,x1,y0,y1,low,z-.021,'ceiling',hit=False)
 between(s,x0,x1,y0,y1,z-.021,z,top)
 s.collider(((x0+x1)/2,(y0+y1)/2,(low+z)/2),(x1-x0,y1-y0,z-low),surface='floor')
def decking(s):
 for lev in range(3):
  z=BASE+lev*PITCH;top=lev==2;ground=lev==0
  # Structural deck. Surface finishes for the occupied bays are added in each room.
  def chunk(l,r,f,b,hall=False):
   if top or hall:slab(s,l,r,f,b,z,'tileRoof' if top else 'terrazzoGray',ground)
   else:
    low=-.16 if ground else z-.2
    between(s,l,r,f,b,low,z-.021,'ceiling')
    s.collider(((l+r)/2,(b+f)/2,(low+z)/2),(r-l,b-f,z-low),surface='floor')
  chunk(-W-T/2,W+T/2,B,BK+T/2)
  chunk(-W-T/2,W+T/2,A,B,True)
  for sg in (-1,1):
   def wing(a,b,front=FR-.12,back=A,hall=False):
    chunk(*sorted((a*sg,b*sg)),front,back,hall)
   wing(16.8,W+.12)
   if lev==1:wing(C,16.8,54.55,A,True)
   else:wing(C,16.8,hall=True)
  if top:continue
  # Recessed rectangular gallery. Each mullion lands in line with a character.
  for j in range(9):
   x=-C+j*(2*C/8)
   s.box((x,A-.018,z+H*.5),(.328,.36,H),'stucco',bevel=.011,hit='stone')
   s.box((x,A-.018,z+.041),(.359,.388,.082),'graypaint',bevel=.007)
  if lev==1:
   between(s,-C,C,A-.178,A+.033,z-.20,z+1.11,'stucco',hit='stone')
   between(s,-C,C,A-.208,A+.059,z+1.11,z+1.164,'coping',bevel=.009)
  between(s,-C-.02,C+.02,A-.181,A+.19,z+H-.311,z+PITCH+.007,'stucco',hit='stone')
  for x in [i*4.2 for i in range(-8,9)]:
   s.box((x,(A+B)*.5,z+H-.117),(.215,B-A,.234),'ceiling',bevel=.008)
  # Gallery ceiling fittings and cable runs, kept clear of the door swings.
  for j in range(18):
   x=-35.7+4.2*j
   s.box((x,56.61,z+H-.053),(.904,.182,.106),'alum',bevel=.016)
   s.box((x,56.61,z+H-.099),(.856,.165,.042),'milky',bevel=.012)
   if j%2==0:s.light('AREA',(x,56.61,z+H-.14),power=16 if abs(x)<12.6 else 30,size=1.56,color=(1,.937,.847))
   if j%2==1:s.light('AREA',(x,56.61,z+H-.14),power=11,size=1.6,color=(1,.829,.57))
  s.rod((-W,57.76,z+H-.29),(W,57.76,z+H-.29),.018,'pvc',n=8,detail=1)
  for j in range(-17,18):
   s.box((j*2.1,57.76,z+H-.289),(.037,.052,.056),'dullPipe',detail=1)
  for sg in [-1,1]:
   x=sg*W
   # Air and daylight at both ends of the corridor.
   between(s,x-.12,x+.12,A,B,z,z+1.10,'ivoryTile',hit='stone')
   between(s,x-.12,x+.12,A,B,z+H-.4,z+H,'ivoryTile')
   if not lev:
    between(s,x-.055,x+.055,A,B,z+1.1,z+H-.4,'glass',hit='glass')
   for y in (A+.12,B-.12):
    s.box((x,y,z+H*.5),(.25,.25,H),'ivoryTile',hit='stone')
   for y in [A+.12+j*.297 for j in range(9)]:
    s.rod((x,y,z+1.08),(x,y,z+H-.38),.014,'sash')
  # An exposed course on the gallery between the two storeys.
  if lev:
   between(s,-W,W,57.975,58.01,z-.21,z,'shirt')
   for sg in (-1,1):between(s,*sorted((sg*C,sg*W)),55.37,55.525,z-.21,z,'shirt')
 # The narrow central step-up spans the gallery's entire frontage.
 for j in range(3):
  y0=A-.34*(3-j);y1=y0+.34
  z=(j+1)*BASE/3
  between(s,-C+.12,C-.12,y0,y1+(.002 if j==2 else 0),-.03,z,'stepGray',hit='stone',bevel=.006)
  for off in (.041,.062,.083):
   s.box((0,y0+off,z+.0009),(2*C-.36,.007,.002),'paverJoint',detail=1)
 for x in [-C+.18,C-.18]:
  s.box((x,A-.52,.23),(.24,1.08,.46),'stepGray',bevel=.016,hit='stone')
 # Fascia, tiled reveals and rainwater leaders.
 for lev in (0,1):
  z=BASE+lev*PITCH
  for sg in [-1,1]:
   xa,xb=sorted((sg*C,sg*(W+.12)))
   for y in [FR-.132]:
    between(s,xa,xb,y-.031,y+.038,z+H-.30,z+PITCH,'ivoryTile')
    between(s,xa,xb,y-.079,y+.039,z+H-.345,z+H-.293,'creamTile',bevel=.006)
    if not lev:
     between(s,xa,xb,y-.027,y+.021,.0,z+.32,'creamTile')
   # Ends of wing, corners immediately beside stairs and the two back elevations.
   for x0,front,back in [(sg*(W+.124),FR-.12,A),(sg*(W+.124),B,BK+.12)]:
    s.box((x0,(front+back)/2,z+H*.5),(.029,back-front,H),'facade')
    for zz,height,mat in [(.16,.32,'creamTile'),(H-.15,.3,'ivoryTile'),(H+.10,.2,'ivoryTile')]:
     s.box((x0+sg*.014,(front+back)/2,z+zz),(.033,back-front,height),mat)
   if not lev:
    for x0,front,back in [(sg*(W+.124),FR-.12,A),(sg*(W+.124),B,BK+.12)]:
     between(s,x0-.021,x0+.021,front,back,-.02,z,'creamTile')
  between(s,-W-.125,W+.125,BK+.118,BK+.14,z+H-.31,z+PITCH,'ivoryTile')
  if not lev:between(s,-W-.125,W+.125,BK+.117,BK+.14,-.03,.60,'creamTile')
 for sg in [-1,1]:
  for x in (C+.275,20.95,29.315,W-.155):
   drain(s,x*sg,FR-.245,BASE+2*PITCH+.32)
  for x in (8.4,16.8,25.2,33.6):
   drain(s,x*sg,BK+.244,BASE+2*PITCH+.26,1)
def drain(s,x,y,z,face=-1):
 s.rod((x,y,.22),(x,y,z-.31),.062,'drain',n=16)
 for i in range(6):
  q=.51+i*1.31
  s.rod((x,y,q),(x,y,q+.047),.073,'dullPipe',n=12,detail=1)
  s.box((x,y-face*.074,q+.021),(.06,.101,.033),'galv',detail=1)
 for b in (.31,3.35,6.52):
  s.rod((x,y,b),(x,y,b+.12),.068,'pvc',n=16,detail=1)
 s.path([(x,y,.29),(x,y,.205),(x,y+face*.052,.137),(x,y+.161*face,.127)],.061,'drain',n=14)
 s.rod((x,y+face*.158,.127),(x,y+face*.164,.127),.054,'seam',n=12)
 s.path([(x,y,z-.46),(x,y,z-.33),(x,y-face*.09,z-.23),(x,y-face*.21,z-.22)],.063,'drain',n=14)
def stair(s,sg):
 # Two returning flights with actual open space above and beneath.
 c=sg*14.70
 left=c-1.97;right=c+1.97
 width=1.74
 lower= c-sg*.96;upper=c+sg*.96
 front=51.03;back=54.55
 count=11;run=(back-front)/count;rise=PITCH/(2*count)
 for j in (0,1):
  x=upper if j else lower;dy=1 if j else -1
  ystart=front if j else back;z0=BASE+PITCH*.5*j
  for i in range(count):
   y=ystart+(i+.5)*dy*run;z=z0+(i+1)*rise
   s.box((x,y,z-.113),(width,run+.002,.226),'stepGray',bevel=.0032,hit='step')
   for off in (.038,.055,.072):
    s.box((x,y+dy*(-.5*run+off),z+.0008),(width-.056,.008,.0017),'paverJoint',detail=1)
   s.box((x,y-dy*(run/2-.012),z-.0062),(width,.032,.013),'tileTrim',bevel=.002)
  ang=math.atan2(PITCH/2,dy*(back-front))
  if dy<0:ang-=pi
  s.box((x,(front+back)/2,z0+PITCH*.25-.147),(width+.01,math.hypot(back-front,PITCH*.5),.136),'powder',rot=(ang,0,0),hit='stone')
  for side in (-1,1):
   x1=x+side*(width*.5-.042)
   def point(t,height):return (x1,ystart+dy*t*run,z0+(t+.52)*rise+height)
   s.rod(point(-.14,.923),point(count+.08,.923),.039,'railTeal',n=14)
   s.rod(point(-.14,.777),point(count+.03,.777),.018,'railTeal',n=8)
   s.rod(point(.11,.131),point(count-.11,.131),.016,'railTeal',n=8)
   for i in range(2*count):
    t=.28+.49*i
    s.rod((x1,ystart+dy*run*t,z0+rise*(math.floor(t)+1)-.01),point(t,.922),.0155 if i%4 else .025,'railTeal',n=7)
   s.collider((x1,(front+back)/2,z0+.535+PITCH*.25),(.066,math.hypot(back-front,PITCH*.5)+.037,.92),rot=(ang,0,0),surface='rail')
   s.ball(point(-.135,.923),.041,'railTeal',n=10,detail=1)
   s.ball(point(count+.08,.923),.041,'railTeal',n=10,detail=1)
 # Quarter wall at the unoccupied half of the stair opening on each storey.
 for i,x in enumerate((upper,lower)):
  z=BASE+PITCH*i
  y=back+.008
  s.box((x,y,z+.538),(1.92,.087,1.076),'stucco',hit='stone',bevel=.009)
  s.box((x,y,z+1.098),(1.96,.129,.055),'railTeal',bevel=.012)
 slab(s,left-.01,right+.01,FR+.10,front,BASE+PITCH*.5,'terrazzoGray')
 # Two windows, one lights the landing. Across the other side the elevation is tiled buff clay.
 for lev in range(2):
  z=BASE+lev*PITCH
  for edge in (left-.072,right+.072):
   s.box((edge,(FR+A)*.5,z+H*.5),(.144,A-FR,H),'powder',hit='stone')
  side=-sg
  x=c+side*2.11
  s.box((x,(A+FR)/2,z+PITCH/2),(.052,A-FR+.15,PITCH),'facade',hit='stone')
  for h,m in ((.17,'creamTile'),):
   s.box((x+side*.025,(A+FR)/2,z+h),(.027,A-FR+.18,.332),m)
  # Transparent outer windows start high enough for the mid landing, above a continuous plinth.
  zz=z+.96
  for m in [-1,1]:
   s.box((c+m*1.64,FR,z+H/2),(.92,.24,H),'facade',hit='stone')
  between(s,c-1.18,c+1.18,FR-.12,FR+.12,z,zz,'facade',hit='stone')
  between(s,c-1.18,c+1.18,FR-.12,FR+.12,z+H-.38,z+H,'facade',hit='stone')
  between(s,c-1.18,c+1.18,FR-.018,FR+.018,zz,z+H-.38,'glass',hit='glass')
  for j in range(5):s.box((c+(j-2)*.588,FR,(zz+z+H-.38)*.5),(.046,.09,H-1.34),'frame',bevel=.003)
  for u in [zz,z+1.85,z+H-.38]:s.box((c,FR,u),(2.405,.092,.065),'frame',bevel=.003)
  # Continuous internal plaster at the intermediate edge and landing window guards.
  if not lev:
   for edge in [left-.07,right+.07]:
    s.box((edge,(FR+A)/2,z+H+.101),(.144,A-FR,.206),'powder',hit='stone')
   s.box((c,FR,z+H+.1),(4.17,.24,.205),'facade',hit='stone')
   zg=BASE+PITCH*.5
   for h in (.123,.953):
    s.rod((c-1.248,FR+.213,zg+h),(c+1.248,FR+.213,zg+h),.024,'railTeal')
   for j in range(-10,11):
    xx=c+.116*j
    s.rod((xx,FR+.213,zg+.125),(xx,FR+.213,zg+.946),.011,'railTeal',n=8)
   s.collider((c,FR+.214,zg+.507),(2.46,.05,.95),surface='rail')
   s.box((c,FR+.125,z+H+.098),(4.15,.038,.247),'powder')
  for u in (-1,1):
   s.box((c+u*1.614,FR+.126,z+H*.5),(.899,.024,H),'powder')
  for zz0,zz1 in ((z,zz),(z+H-.38,z+H)):
   between(s,c-1.18,c+1.18,FR+.12,FR+.132,zz0,zz1,'powder')
  m=gfx.label(s,'level'+str(lev+1),str(lev+1)+'F',fg='#ffffff',bg='#2a7797',w=256,h=256,size=82,style='bold')
  s.panel((x-side*.224,53.58,z+1.69),.34,.34,m,-side*pi/2)
 for m,y in enumerate((50.15,53.34)):
  z=BASE+PITCH+H-.154
  s.box((c,y,z),(1.13,.282,.086),'sash',bevel=.015)
  s.box((c,y,z-.046),(1.053,.231,.029),'bulb',bevel=.009)
  s.light('AREA',(c,y,z-.081),size=1.18,power=56,color=(1,.926,.815))
 for side in [-1,1]:
  x0=c+side*1.875
  z0=BASE+3.611
  s.box((x0,52.5,z0),(.109,.725,.184),'frame',bevel=.015)
  s.box((x0-side*.058,52.5,z0),(.011,.657,.135),'bulb',bevel=.003)
  s.light('AREA',(x0-side*.121,52.5,z0),size=.775,target=(c,52.5,z0-.79),power=13,color=(1.,.955,.855))
 roof=BASE+2*PITCH
 # Raised stair bulkhead, visible on the wing profile in the school event photograph.
 s.box((c,(FR+A)/2,roof+.551),(4.21,A-FR+.12,1.102),'facade')
 s.box((c,(FR+A)/2,roof+1.128),(4.35,A-FR+.25,.068),'creamTile',bevel=.017)
def roof(s):
 z=BASE+2*PITCH
 segments=[(-W,FR,-W,BK),(-W,BK,W,BK),(W,BK,W,FR),(-W,FR,-C,FR),(W,FR,C,FR),(-C,FR,-C,A),(C,FR,C,A),(-C,A,C,A)]
 for j,(x,y,a,b) in enumerate(segments):
  mid=(x+a)*.5,(y+b)*.5
  sx=abs(a-x)+.23;sy=abs(b-y)+.23
  s.box((*mid,z+.212),(sx,sy,.424),'stucco' if j==7 else 'creamTile',hit='stone')
  s.box((*mid,z+.448),(sx+.063,sy+.063,.061),'coping',bevel=.008)
 # Roof seams, edge flashing, passive vents.
 for i in range(-18,19):
  x=i*2
  y0=FR+.14 if abs(x)>C+.15 else A+.16
  between(s,x-.016,x+.016,y0,BK-.19,z+.0003,z+.002,'tar',detail=1)
 for i in range(10):
  x=-33+i*7.4;y=64.51
  s.rod((x,y,z),(x,y,z+.54),.063,'galv')
  s.rod((x,y,z+.51),(x,y,z+.68),.115,'galv',r2=.13,n=14)
  s.rod((x,y,z+.59),(x,y,z+.6),.13,'seam',n=14)
  s.rod((x,y,z+.69),(x,y,z+.738),.158,'alum',r2=.096,n=14)
def ac(s,pos,rz,seed):
 rng=Random(seed)
 with s.group(pos,rz):
  for x in (-.34,.32):
   s.box((x,-.213,-.327),(.044,.486,.041),'dullPipe')
   s.rod((x,-.02,-.578),(x,-.373,-.342),.018,'ironGray',n=6)
  s.box((0,-.209,0),(.91,.335,.61),'putty',bevel=.022)
  s.box((.296,-.384,0),(.276,.026,.55),'sash',bevel=.014)
  s.rod((-.134,-.378,0),(-.134,-.397,0),.251,'seam',n=32)
  for i in range(7):
   s.torus((-.134,-.401,0),.058+.031*i,.0037,'putty',rot=(pi/2,0,0),n=26,m=4,detail=1)
  s.rod((-.134,-.4,0),(-.134,-.412,0),.058,'sash',n=12)
  for i in range(4):
   a=i*pi/4
   x=.251*cos(a);y=.251*sin(a)
   s.rod((-.134-x,-.404,-y),(-.134+x,-.404,y),.004,'alum',n=5,detail=1)
  s.box((.29,-.401,.124),(.171,.007,.048),'railBlue',bevel=.003,detail=1)
  for i in range(9):s.box((.304,-.401,-.056-.016*i),(.157,.005,.004),'tileTrim',detail=1)
  s.path([(.45,-.23,-.11),(.526,-.221,-.145),(.657,-.13,-.10),(.68,-.091,.257),(.66,-.08,.465),(.61,0,.477)],.023,'pvc')
  s.path([(.45,-.16,-.17),(.523,-.138,-.18),(.599,-.081,-.59),(.633,-.054,-1.36),(.65,-.085,-1.45)],.008,'dullPipe',detail=1)
def trim(s):
 # Small freestanding characters rather than a made-up long inscription on the roof.
 words='团结勤奋求实创新'
 for j,c in enumerate(words):
  x=(j-3.5)*2.78
  mat=gfx.panel_phrase(s,'facade'+str(j),c,192,'kai','#ac291e')
  s.panel((x,A-.205,BASE+PITCH+.39),.795,.795,mat)
 for i,x in enumerate((-34.8,-25.2,-8.42,.02,8.4,25.17,34.8)):
  if abs(x)==8.4 or abs(x)==25.17:continue
  ac(s,(x,BK+.158,6.65),pi,i)
 for j,sg in enumerate((1,-1)):
  for y in (49.85,52.36,60.25,63.31):
   ac(s,(sg*(W+.152),y,6.57),sg*pi/2,int(y*10)+j)
def build_school(s,include=True,selection=None):
 with s.section('shell_structure'):
  decking(s);roof(s)
 with s.section('hall_west'):stair(s,-1)
 with s.section('hall_east'):stair(s,1)
 with s.section('shell_accents'):trim(s);retrofit.mural(s)
 rooms(s,include,selection)
