"""Small moments in the open galleries and stair landings.

All dimensions in metres. Artwork, timetables and object placement are original
interpretations, with no personal names or photos. Rebuild the bundled artwork
with python -m src.halllife --paint from work/ if needed.
"""
from __future__ import annotations

from functools import lru_cache
from math import pi,cos,sin
from pathlib import Path
from random import Random
import numpy as np

if __package__:
    from .scene import ASSETS
    from .rooms import BASE,PITCH,A,B,TH,make_rooms
else:
    from scene import ASSETS
    from rooms import BASE,PITCH,A,B,TH,make_rooms

ROOT=ASSETS/'hall'
TAU=2*pi
NORTH=B-TH/2-.005
SOUTH=A+TH/2+.005
# Each classroom has a different palette, timetable and movement between lessons.
PALETTES=[('#326759','#dce9d7','#d78948'),('#274e74','#dae9f2','#b84d3e'),
          ('#983e46','#f3ded8','#36786f'),('#336781','#d2ece8','#dca042')]


def _paint():
    from PIL import Image, ImageDraw, ImageFont
    ROOT.mkdir(parents=True,exist_ok=True)
    @lru_cache(None)
    def font(size,serif=False):
        options=[
            ('/System/Library/Fonts/Supplemental/Songti.ttc',1) if serif else
            ('/System/Library/Fonts/STHeiti Medium.ttc',1),
            ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',2) if serif else
            ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',2)]
        for p,idx in options:
            if Path(p).is_file():
                return ImageFont.truetype(p,size,index=idx)
        raise FileNotFoundError('Install Noto CJK for regenerating the gallery prints.')

    def mid(d,x,y,text,size,color,serif=False):
        f=font(size,serif)
        l,t,r,b=d.textbbox((0,0),text,font=f)
        d.text((round(x-(l+r)/2),round(y-(t+b)/2)),text,font=f,fill=color)

    def save(im,key):
        im.save(ROOT/(key+'.png'),compress_level=5)

    def timetable(r,k):
        ink,tint,accent=PALETTES[(k+k//2)%4]
        grade=k//2+1
        paper='#fcf8ee'
        im=Image.new('RGB',(480,608),paper)
        d=ImageDraw.Draw(im)
        d.rectangle((6,6,473,601),outline=ink,width=3)
        d.rectangle((14,14,465,86),fill=ink)
        mid(d,240,50,r['name']+'  课程表',38,'#ffffff',True)
        mid(d,47,124,'节次',23,ink)
        for j,c in enumerate('一二三四五'):
            mid(d,113+77*j,124,'周'+c,24,ink)
        for row in range(6):
            y=150+row*62+(17 if row>=4 else 0)
            if row%2==0:d.rectangle((20,y,459,y+61),fill=tint)
            if row==4:d.rectangle((20,y-12,459,y-5),fill=accent)
            mid(d,47,y+31,str(row+1),32,ink,True)
        for j in range(6):
            d.line((74+j*77,101,74+j*77,538),fill=ink,width=1)
        def english():
            return '英语' if grade>=3 else '阅读'
        subjects=[
          ['语文','数学','科学','体育','音乐','班会'],
          ['数学','语文','道法',english(),'体育','劳动'],
          ['语文','数学','语文','美术',english(),'书法'],
          ['数学','语文','体育','科学','音乐','阅读'],
          ['语文','数学','道法',english(),'美术','体育']]
        rng=Random(107+k)
        for j,day in enumerate(subjects):
            if rng.randrange(5)<2:day[:2]=day[1::-1]
            if grade>=4 and j==2:day[-1]='信息'
            specials=day[2:]
            rng.shuffle(specials)
            for i,subject in enumerate(day[:2]+specials):
                mid(d,113+j*77,181+i*62+(17 if i>=4 else 0),subject,26,'#272e32',
                    bool(k%3==2))
        d.line((20,540,459,540),fill=ink,width=2)
        mid(d,240,570,['课前准备好学具','课间记得远眺','每天坚持阅读','放学整理书桌'][k%4],23,ink)
        save(im,'week_'+r['id'])

    def blossom(draw,rng,x,y,r,palette):
        for i in range(10):
            a=i*TAU/10+rng.uniform(-.16,.16)
            xx,yy=x+.61*r*cos(a),y+.61*r*sin(a)
            b=r*rng.uniform(.35,.51)
            draw.ellipse((xx-b,yy-b,xx+b,yy+b),fill=rng.choice(palette[:3]))
        for i in range(7):
            a=i*TAU/7
            xx,yy=x+.28*r*cos(a),y+.28*r*sin(a)
            draw.ellipse((xx-.31*r,yy-.31*r,xx+.31*r,yy+.31*r),palette[3])
        for _ in range(18):
            a=rng.uniform(0,TAU);rho=r*rng.uniform(.02,.22)
            xx,yy=x+rho*cos(a),y+rho*sin(a)
            draw.ellipse((xx-3,yy-3,xx+3,yy+3),'#f6d573')

    def art(k):
        rng=Random(386+k)
        W,H=480,540
        im=Image.new('RGB',(W,H),'#fbf4e4')
        d=ImageDraw.Draw(im)
        shade=['#b8e0ee','#c5e5ee','#fbdfb0','#d7e6be','#abcfe4','#ffdcac',
               '#c9ded2','#e7e8cf','#8ca9c1','#c9e1ed','#e6c7a8','#cce2eb'][k]
        d.rectangle((18,19,462,520),fill=shade)
        def stroke(points,c,b):
            d.line(points,fill=c,width=b,joint='curve')
        def poly(points,c):
            d.polygon(points,c)
        def disk(x,y,r,c):
            d.ellipse((x-r,y-r,x+r,y+r),fill=c)
        def cloud(x,y):
            for i in range(6):
                disk(x+i*15+rng.uniform(-4,4),y+rng.uniform(-9,6),rng.randint(13,22),'#fff8e6')
        def bank(y0,c):
            poly([(18,520),(18,y0)]+[(x,y0+rng.randint(-9,8)) for x in range(20,460,17)]+[(462,y0),(462,520)],c)
        if k in (0,4,9):
            disk(374,91,42,'#ffb246')
            cloud(104,87);cloud(267,212)
            for j,c in enumerate(['#78abaa','#577f70','#98ba59']):
                bank(380+j*50,c)
            if k==0:
                for x,y,r,c in [(164,211,73,'#df5b39'),(330,306,42,'#294f7b')]:
                    a=[(x-r,y),(x+3,y-r),(x+r,y+5),(x,y+1.35*r)]
                    poly(a,c);poly([a[0],a[1],(x,y)],'#fed56f');poly([a[2],a[3],(x,y)],'#4b998d')
                    stroke([a[1],a[3],(x+15,y+1.8*r),(x-22,y+2.3*r)],'#464858',3)
                    for i in range(3):
                        yy=y+r*(1.5+i*.32)
                        poly([(x-8,yy-6),(x+7,yy),(x-8,yy+6)],'#cf4c48')
            elif k==4:
                for x,y,r,c in [(80,227,54,'#bb4f48'),(239,305,83,'#f5d664'),(367,294,44,'#849c70')]:
                    d.rectangle((x-r,y,x+r,y+130),'#f7f0d8')
                    poly([(x-r-13,y),(x+10,y-r*.8),(x+r+13,y)],c)
                    d.rectangle((x-13,y+69,x+15,y+130),'#804a35')
                    d.rectangle((x-r+13,y+27,x-r+36,y+57),'#6897b8')
            else:
                for x,y,r in [(92,225,52),(206,139,47),(254,306,82),(384,230,39)]:
                    stroke([(x-r,y-r*.34),(x-r*.4,y-r*.31),(x,y),(x+r*.42,y-r*.30),(x+r,y-r*.43)],'#273c44',9)
                    poly([(x-12,y-10),(x+7,y-10),(x+29,y+20),(x+9,y+10),(x+5,y+27)],'#273c44')
            for _ in range(43):
                x,y=rng.randint(20,460),rng.randint(432,512)
                stroke([(x,y),(x+rng.randint(-8,7),y-11)],rng.choice(['#699248','#e4c259','#4e7c45']),3)
        elif k in (1,5,7,11):
            peony=['#f3a9a1','#f1868a','#d25061','#c93957']
            yellow=['#f3b435','#fcb844','#ef8733','#8b532e']
            rose=['#fff6e8','#fffef7','#e7c6ba','#ea8f99']
            for x,y,r in [(117,233,72),(349,187,81),(247,334,95)]:
                stroke([(x,y),(x-21,y+112),(x+13,504)],'#4b7b45',9)
                for sg in (-1,1):
                    a=y+r+32*sg+35
                    poly([(x-10,a),(x+sg*38,a-48),(x+sg*90,a-50),(x+sg*69,a-7)],rng.choice(['#648943','#418267','#91a64f']))
                blossom(d,rng,x,y,r,[yellow,peony,rose,peony][[1,5,7,11].index(k)])
            if k==7:
                for x,y in [(117,106),(304,335)]:
                    disk(x,y,23,'#ad3636');disk(x+19,y-8,11,'#24373d')
                    for a,b in [(8,4),(-6,-7),(-9,12)]:disk(x+a,y+b,4,'#283639')
        else:
            disk(336,100,49,'#ffdf96' if k==8 else '#ed8959')
            cloud(58,82)
            for j,c in enumerate(['#719aab','#547785','#42685c']):
                points=[(18,337)]
                for x in range(18,461,30):
                    y=180+j*57+rng.randint(-36,35)+35*sin(x*.026+k)
                    points.append((x,y))
                poly(points+[(461,337)],c)
            bank(316,'#6ca8ac' if k!=8 else '#435e79')
            for j in range(63):
                x,y=rng.randrange(20,433),rng.randrange(332,502)
                stroke([(x,y),(x+rng.randint(12,31),y)],rng.choice(['#edce9a','#bbd2c5','#699a9e']),3)
            if k in (2,8):
                x=180 if k==2 else 302
                poly([(x-108,385),(x+104,385),(x+72,427),(x-75,427)],'#995643')
                poly([(x-81,378),(x-5,190),(x-5,378)],'#fff4d7')
                poly([(x+5,223),(x+75,374),(x+5,374)],'#e7bd6a')
                stroke([(x,182),(x,388)],'#694c3f',5)
            if k==3:
                for x,y,r in [(113,429,73),(208,371,53),(350,444,84)]:
                    d.ellipse((x-r,y-r*.32,x+r,y+r*.32),'#426d46')
                    blossom(d,rng,x,y-32,r*.50,['#fcddd7','#e88d98','#f2a9b7','#fae9dc'])
            if k==6:
                # A cedar grove and an old tower on a low wooded island.
                d.ellipse((71,292,410,376),'#779356')
                for x,y in [(132,332),(100,345),(342,326),(379,340)]:
                    poly([(x-22,y),(x+7,y-115),(x+22,y)],'#314c44')
                for x,y in [(228,332)]:
                    for j in range(5):
                        a=86-j*11;b=y-j*40
                        d.rectangle((x-a*.5,b-32,x+a*.5,b+2),'#b56549')
                        poly([(x-a,b-41),(x,b-63),(x+a,b-42),(x+a*.69,b-30),(x-a*.7,b-30)],'#263f45')
                        for i in range(3):
                            xx=x+(i-1)*15
                            d.rectangle((xx-3,b-22,xx+3,b-8),'#ffdf92')
            if k==10:
                for i in range(3):
                    x=22+i*146
                    d.arc((x,294,x+145,449),180,360,fill='#bf8249',width=21)
                    d.arc((x+10,306,x+135,448),180,360,fill='#744736',width=6)
                    for k1 in range(4):
                        xx=x+k1*36
                        d.rectangle((xx,264,xx+6,296),'#c05f3f')
                    stroke([(x,273),(x+146,273)],'#8e3b32',6)
                    stroke([(x,293),(x+146,293)],'#d99d52',17)
        # Broken wax-pencil grain, clipped to the drawing area.
        rng_np=np.random.default_rng(140+k)
        arr=np.asarray(im).astype('f4')
        arr[18:522,18:463]+=rng_np.normal(0,9,(504,445,1)).astype('f4')
        mask=rng_np.random((H,W))<.029
        arr[mask]=arr[mask]*.48+np.array([246.,243.,232.])*.52
        return Image.fromarray(np.clip(arr,0,255).astype('u1'))

    paintings=[art(i) for i in range(12)]
    for i,im in enumerate(paintings):
        im.save(ROOT/('work_%02d.jpg'%i),quality=90,subsampling=0)
    for i,r in enumerate(r for r in make_rooms() if r['kind']=='class'):
        timetable(r,i)
    for k,(key,text,c) in enumerate([('west','小画笔里的洛阳','#385e63'),('east','花开时节','#a64249'),
                                    ('water','饮水处','#326c84'),('paper','可回收物','#205385'),('other','其他垃圾','#535d63')]):
        wide=k<2
        im=Image.new('RGB',(960,132) if wide else (384,144),c)
        d=ImageDraw.Draw(im)
        if wide:
            mid(d,480,65,text,79,'#fff5df',True)
            for a in (102,856):
                for j in range(3):
                    d.ellipse((a+24*j-28,59,a+24*j-16,71),'#e3c481')
        else:
            mid(d,192,72,text,68,'#fbf9f0')
        save(im,key)
    for j in range(3):
        im=Image.new('RGBA',(480,96),(72,66,57,0))
        d=ImageDraw.Draw(im)
        rng=Random(340+j)
        for _ in range(120):
            x,y=rng.randint(12,411),rng.randrange(3,92)
            if rng.random()>.55 and y<50: continue
            d.line((x,y,x+rng.randrange(3,46),y+rng.randint(-5,7)),fill=(63,61,56,rng.randrange(13,76)),width=rng.choice((1,1,2)))
        for _ in range(320):
            x,y=rng.randrange(470),rng.randrange(88)
            r=rng.uniform(.2,1.5)
            d.ellipse((x,y,x+r,y+r),(135,128,112,rng.randrange(20,110)))
        save(im,'scuff'+str(j))


def _materials(s):
    for name,c,r in [
        ('leaf_dark','#386342',.64),('leaf_mid','#567c3d',.61),('leaf_light','#81a447',.65),
        ('leaf_tip','#adb765',.64),('soil','#4b3528',.93),('ceradon','#749288',.37),
        ('terra','#bb6646',.75),('sand','#dac6a0',.82),('felt','#42665f',.88),
        ('bluefelt','#365976',.87),('linen','#d9d0bb',.9),('amber','#e7a84d',.44),
        ('mint','#74bbb0',.42),('rose','#d87963',.51),('ink','#243f5f',.51),
        ('sort','#215783',.5),('grey','#555e65',.44),('plastic','#2c8186',.49),
        ('pleat','#bab6a1',.9),('straw','#af8755',.83),('pad','#a38152',.86)]:
        s.mat('hl_'+name,c,r,0)
    for i in range(3):
        s.mat('hl_scuff'+str(i),'#ffffff',.9,tex=ROOT/f'scuff{i}.png',alpha=.67,rgba=True)


def _print(s,name):
    ext='jpg' if name.startswith('work_') else 'png'
    return s.mat('hl_'+name,'#ffffff',.82,tex=ROOT/(name+'.'+ext))


def _pin(s,x,y,z,color):
    s.rod((x,y,z),(x,y-.005,z),.008,color,n=9,detail=1)
    s.ball((x,y-.005,z),(.006,.004,.006),color,n=8,detail=1)


def _picture(s,index,p,width,tilt):
    with s.group(p,rot=(0,tilt,0)):
        h=width*1.125
        s.box((0,-.0015,0),(width,.003,h),'paper')
        s.panel((0,-.004,0),width,h,_print(s,f'work_{index:02d}'))
        for sign in (-1,1):
            _pin(s,(width*.5-.024)*sign,-.004,h*.5-.021,['hl_amber','hl_rose','hl_mint'][index%3])


def _posters(s,r,index,picture=None):
    # The 635 mm pier between the front door and nearest window is uninterrupted.
    # Keep schedules inside that pier; the two aluminium sills project beyond it.
    ywin,w,_,_=r['right_windows'][-1]
    ydoor,door_w=r['doors'][-1]
    x=(ywin+w*.5+ydoor-door_w*.5)/2
    z=(1.438 if r['floor']==1 else 1.49)+(.013 if index%2 else 0)
    frame=['maple','alum','hl_felt','hl_bluefelt'][index%4]
    with s.group((x,-.012,z)):
        s.box((0,0,0),(.368,.022,.464),frame,bevel=.005)
        s.box((0,-.012,0),(.354,.003,.452),'enamel',bevel=.001)
        s.panel((0,-.0143,0),.345,.437,_print(s,'week_'+r['id']))
        if index%3==1:
            s.box((0,-.019,.225),(.074,.008,.017),'steel',bevel=.002,detail=1)
        for j in (-1,1):
            s.rod((.174*j,-.011,.22),(.174*j,-.016,.22),.004,'chrome',n=7,detail=1)
    if picture is None:
        return
    x=r['d']*.5
    with s.group((x,0,1.43)):
        # Framed paper for older classes, clip rail and pushpins for the lower forms.
        if index%2:
            s.box((0,-.014,0),(.50,.026,.563),'oak',bevel=.005)
            s.box((0,-.028,0),(.472,.004,.531),'hl_linen')
            _picture(s,picture,(0,-.031,0),.437,.011)
        else:
            s.box((0,-.017,.248),(.495,.03,.038),'maple',bevel=.004)
            _picture(s,picture,(.007,-.033,.029),.418,-.026 if index%3 else .019)
            for j in (-1,1):
                s.box((j*.131,-.041,.246),(.023,.012,.046),'steel',bevel=.003,detail=1)


def _landing_case(s,sg):
    # Mid-landing solid side wall opposite the light fittings and level plates.
    # Keep the entire frame below the shallow cross-course at 3.81 m.
    x=sg*(14.70+1.97)
    east=sg>0
    with s.group((x,49.39,BASE+PITCH*.5+1.12),-sg*pi/2,name='landing_gallery'):
        s.box((0,-.023,0),(1.87,.045,.877),'oak',bevel=.007)
        s.box((0,-.046,0),(1.818,.008,.824),'hl_felt' if east else 'hl_bluefelt')
        s.box((0,-.053,.282),(1.756,.006,.211),'paper',bevel=.002)
        s.panel((0,-.057,.282),1.73,.195,_print(s,'east' if east else 'west'))
        for j,k in enumerate([5,7,11] if east else [6,8,10]):
            _picture(s,k,((j-1)*.579,-.054,-.108),.438,(.024,-.014,.008)[j]*sg)
            s.box(((j-1)*.579,-.056,-.378),(.33,.008,.011),'maple',bevel=.002,detail=1)
        for u in (-1,1):
            for v in (-1,1):
                s.rod((u*.917,-.044,v*.422),(u*.917,-.048,v*.422),.006,'brass',n=8)
    with s.group((sg*14.70,0,BASE+PITCH*.5)):
        for j in (-1,1):
            s.box((1.962*j,49.43,.053),(.016,3.20,.106),'wallbase')
        s.box((sg*1.96,49.42,.106),(.022,3.19,.008),'tileTrim',bevel=.002,detail=1)


def _planter(s,seed,scale=1.,form=0):
    rng=Random(seed)
    q=scale
    clay=['hl_terra','hl_ceradon','porcelain','clayPot'][seed%4]
    # Slender stems with folded leaves and tapered tips. Keep all foliage
    # inside a 0.54 m square at unit scale, including the curled lower leaves.
    def point(x,y,z):return (x*q,y*q,z*q)
    s.rod(point(0,0,.002),point(0,0,.023),.124*q,clay,r2=.138*q,n=21)
    s.rod(point(0,0,.016),point(0,0,.239),.096*q,clay,r2=.143*q,n=22)
    s.rod(point(0,0,.215),point(0,0,.25),.151*q,clay,r2=.152*q,n=24)
    s.rod(point(0,0,.2503),point(0,0,.252),.134*q,'hl_soil',n=20)
    s.torus(point(0,0,.2505),.144*q,.008*q,clay,n=24,m=5)
    s.torus(point(0,0,.207),.137*q,.003*q,'hl_sand',n=22,m=5,detail=1)
    for j in range(7):
        a=j*2.3999
        rr=rng.uniform(.06,.116)*q
        s.ball((rr*cos(a),rr*sin(a),.252*q),(.012*q,.008*q,.005*q),
               'tileTrim' if j%2 else 'hl_sand',n=7,detail=1)
    s.collider(point(0,0,.126),point(.24,.24,.252),surface='stone')
    bundles=[([],[]) for _ in range(4)]
    def leaf(start,az,length,rise,bow,half,color):
        vv,ff=bundles[color]
        sx,sy,sz=start
        dx,dy=cos(az),sin(az)
        first=len(vv)
        for j in range(7):
            t=j/6
            w=half*(.014+sin(pi*t)**.79)
            u=length*(.6*t+.4*t*t)
            zz=sz+rise*t+bow*sin(pi*t)
            for side in (-1,0,1):
                v=side*w
                vv.append(point(sx+u*dx-v*dy,sy+u*dy+v*dx,zz-.24*abs(v)+v*(.19+t*.14)))
            if j:
                a=first+3*(j-1)
                ff.extend([(a,a+3,a+4,a+1),(a+1,a+4,a+5,a+2)])
    if form==0:
        for j in range(25):
            a=j*2.4+rng.uniform(-.18,.18)
            u=j/24
            rr=.008+.04*(1-u)
            leaf((rr*cos(a),rr*sin(a),.25),a,
                 (.21-.145*u)*rng.uniform(.78,1.07),
                 (.08+.48*u)*rng.uniform(.83,1.06),.12*(1-u)+.035,
                 rng.uniform(.018,.036),rng.choice((0,1,1,2,2,3)))
    else:
        for j in range(5):
            a=2.40*j
            h=rng.uniform(.31,.55)
            xx,yy=rng.uniform(.045,.109)*cos(a),rng.uniform(.045,.109)*sin(a)
            s.rod(point(.1*xx,.1*yy,.23),point(xx,yy,.25+h),.005*q,'pine',r2=.003*q,n=6)
            for m in range(6):
                u=.21+m*.153
                az=a+(-1 if m%2 else 1)*rng.uniform(.45,2.1)
                leaf((u*xx,u*yy,.25+u*h),az,rng.uniform(.086,.132),rng.uniform(.02,.11),
                     rng.uniform(.016,.061),rng.uniform(.025,.049),rng.choice((0,1,1,2)))
    for (v,f),mat in zip(bundles,['hl_leaf_dark','hl_leaf_mid','hl_leaf_light','hl_leaf_tip']):
        if v:
            s.mats[mat]['twoside']=True
            s.mesh(v,f,mat,smooth=True)


def _bench(s,width=1.29):
    for k in (-1,1):
        x=k*(width*.5-.134)
        for d in (-1,1):
            s.box((x,d*.118,.183),(.044,.044,.354),'railTeal',bevel=.003)
            s.box((x,d*.118,.015),(.052,.052,.03),'rubber',bevel=.004)
        s.box((x,0,.344),(.06,.325,.044),'railTeal',bevel=.004)
        s.box((x,0,.118),(.036,.25,.029),'railTeal',bevel=.003)
    s.box((0,0,.12),(width-.256,.031,.034),'railTeal',bevel=.002)
    for j in range(3):
        y=(j-1)*.112
        s.box((0,y,.386),(width,.101,.041),'oak',bevel=.006)
        for k in (-1,1):
            x=k*(width*.5-.134)
            s.rod((x,y,.406),(x,y,.408),.006,'steel',n=8,detail=1)
    s.collider((0,0,.203),(width,.332,.406),surface='wood')


def _flask(s,id,p,col):
    with s.actor(id,'prop',p,label='水壶',mass=.32,restitution=.18,friction=.65):
        s.rod((0,0,-.109),(0,0,.065),.0335,col,n=18)
        s.rod((0,0,.064),(0,0,.079),.0335,col,r2=.028,n=18)
        s.rod((0,0,.077),(0,0,.085),.029,'alum',n=16)
        s.rod((0,0,.085),(0,0,.11),.032,'enamel',n=18)
        s.rod((0,0,-.11),(0,0,-.095),.034,'hl_ink',n=16)
        s.box((0,-.031,.096),(.016,.005,.013),col,bevel=.002)
        s.torus((.036,0,.094),.018,.003,col,rot=(pi/2,0,0),n=14,m=5)
        s.collider((0,0,0),(.061,.061,.22),surface='metal')


def _drink(s,k):
    # Flush-backed filtered water unit and short bottle shelf.
    for x in (-.399,.146,.269,.565):
        for y in (-.266,-.064):
            s.rod((x,y,0),(x,y,.033),.014,'rubber',n=8)
    s.box((-.124,-.18,.356),(.646,.33,.652),'alum',bevel=.013)
    s.box((-.124,-.345,.327),(.584,.019,.532),'pearl',bevel=.005)
    s.box((-.124,-.333,.065),(.606,.02,.078),'lead',bevel=.004)
    for j in range(5):
        s.box((-.307,-.356,.148+j*.015),(.122,.006,.005),'seam',detail=1)
    s.box((-.124,-.055,.866),(.645,.081,.573),'alum',bevel=.005)
    s.box((-.124,-.098,.875),(.594,.008,.4),'pvc')
    s.box((-.124,-.108,1.126),(.664,.20,.161),'hl_ink',bevel=.013)
    s.panel((-.124,-.209,1.126),.31,.114,_print(s,'water'))
    s.box((-.124,-.19,.68),(.687,.368,.048),'steel',bevel=.012)
    s.box((-.124,-.229,.704),(.599,.239,.006),'darkSteel',bevel=.002)
    for j in range(19):
        s.box((-.403+.031*j,-.229,.71),(.018,.235,.009),'alum',bevel=.002,detail=1)
    from waterworks import fountain,beaker,station_plate
    station_plate(s)
    for j,x in enumerate((-.261,.013)):
        fountain(s,k,j,x)
    beaker(s,'drinking_cup_'+str(k),(.013,-.236,.764),'railBlue',-.36)
    s.camera('drinking'+str(k),(.284,-.966,1.135),(-.069,-.2,.849),42,ev=1.02,aperture=6.4)
    s.camera('fountain'+str(k),(-.348,-.814,1.077),(.003,-.236,.843),45,ev=1.04,aperture=5.6)
    s.collider((-.124,-.19,.356),(.687,.368,.712),surface='metal')
    s.collider((-.124,-.107,.957),(.664,.20,.497),surface='metal')
    s.box((.418,-.167,.685),(.341,.301,.033),'maple',bevel=.005,hit='wood')
    for x in (.269,.565):
        s.box((x,-.164,.352),(.03,.267,.645),'hl_ink',bevel=.004)
    s.collider((.418,-.16,.33),(.326,.263,.66),surface='wood')
    _flask(s,'bottle_'+str(k),(.42,-.157,.814),'hl_mint' if k==1 else 'hl_rose')


def _sorting(s):
    for i,side in enumerate((-1,1)):
        col='hl_sort' if i==0 else 'hl_grey'
        with s.group((side*.192,0,0)):
            # Narrow free-standing bins. Lids and foot pedals are static props.
            s.box((0,0,.029),(.311,.284,.057),'lead',bevel=.016)
            s.box((0,0,.31),(.333,.302,.542),col,bevel=.022)
            s.box((0,0,.577),(.347,.317,.046),'rubber',bevel=.011)
            s.box((0,0,.615),(.351,.328,.05),col,bevel=.012)
            s.box((0,-.155,.347),(.268,.012,.104),'whiteLine',bevel=.006)
            s.panel((0,-.162,.347),.253,.092,_print(s,'paper' if i==0 else 'other'))
            s.box((0,-.027,.641),(.221,.111,.005),'coal',bevel=.002)
            s.box((0,-.166,.039),(.151,.064,.019),'ironGray',bevel=.004)
            for j in (-1,1):
                s.rod((j*.131,.156,.579),(j*.131,.156,.636),.012,'lead',n=8,detail=1)
            s.collider((0,0,.32),(.35,.33,.64),surface='plastic')


def _pail(s,col):
    # The bucket is hollow, with a rolled lip and turned-down wire bail.
    ring=[]
    for z,r in [(.003,.091),(.191,.121),(.191,.115),(.012,.084)]:
        ring.extend((r*cos(i*TAU/20),r*sin(i*TAU/20),z) for i in range(20))
    faces=[]
    for j in range(3):
        for i in range(20):
            a,b=j*20+i,j*20+(i+1)%20
            faces.append((a,b,b+20,a+20))
    s.mesh(ring,faces,col,smooth=True)
    s.rod((0,0,.002),(0,0,.014),.091,col,n=20)
    s.torus((0,0,.191),.118,.005,col,n=22,m=6)
    s.torus((0,0,.166),.118,.0023,col,n=22,m=4)
    s.path([(.122*cos(pi*i/20),-.119*sin(pi*i/20),.164-.071*sin(pi*i/20))
            for i in range(21)],.0025,'steel',n=5)
    s.rod((-.033,-.119,.094),(.033,-.119,.094),.006,'seam',n=8)
    for sign in (-1,1):
        s.rod((.109*sign,0,.162),(.125*sign,0,.162),.008,'steel',n=8)


def _clean(s,level):
    # Compact rack on a solid wall. The handles are held by spring clips.
    rng=Random(44+level)
    s.box((0,-.028,.834),(.681,.043,.049),'alum',bevel=.005)
    for j,(x,top) in enumerate([(-.267,1.185),(-.055,1.071),(.22,1.23)]):
        s.box((x,-.067,.834),(.049,.062,.044),'rubber',bevel=.007)
        s.rod((x,-.09,.104),(x,-.09,top),.013,'maple' if j==2 else 'alum',n=9)
        s.rod((x,-.09,top-.099),(x,-.09,top+.003),.016,'hl_plastic',n=10)
        s.torus((x,-.09,top+.015),.015,.004,'hl_plastic',rot=(pi/2,0,0),n=10,m=4)
    # Soft cotton mop strings, a long-handled pan and a splayed broom.
    s.rod((-.267,-.09,.077),(-.267,-.09,.13),.048,'hl_plastic',r2=.022,n=10)
    for j in range(23):
        a=j*2.4
        x,y=.067*cos(a),.066*sin(a)
        s.path([(-.267+x*.46,-.09+y*.46,.085),
                (-.267+x*.72,-.09+y*.71,.033),
                (-.267+x*1.32,-.09+y*1.12,.009)],.0075,
               ['hl_pleat','felt','hl_linen'][j%3],n=5)
    s.box((-.055,-.082,.071),(.181,.023,.129),'hl_sort',bevel=.008)
    s.box((-.055,-.156,.012),(.195,.2,.015),'hl_sort',bevel=.004)
    for sign in (-1,1):
        x=-.055+.09*sign
        s.box((x,-.148,.042),(.011,.167,.07),'hl_sort',bevel=.003)
    s.box((.22,-.09,.112),(.206,.043,.031),'hl_rose',bevel=.006)
    for j in range(26):
        t=(j-12.5)/12.5
        s.rod((.22+.087*t,-.092,.1),(.22+.115*t,
              -.097+rng.uniform(-.013,.014),rng.uniform(.005,.018)),.005,
              'hl_straw' if j%3 else 'hl_pad',r2=.008,n=5)
    with s.group((.216,-.264,0),-.16):
        _pail(s,'hl_plastic' if level==1 else 'hl_rose')
    s.collider((0,-.09,.52),(.702,.164,1.04),surface='wood')
    s.collider((.211,-.266,.098),(.251,.251,.196),surface='plastic')
    s.collider((-.055,-.167,.062),(.193,.171,.124),surface='plastic')


def _book_stack(s):
    for i,(color,angle) in enumerate([('hl_mint',-.044),('hl_amber',.095),('hl_rose',.037)]):
        with s.group((i*.009,0,i*.019),angle):
            s.box((0,0,.009),(.191,.134,.016),'paper',bevel=.001)
            for z in (.001,.0175):
                s.box((0,0,z),(.195,.138,.002),color,bevel=.001)
            s.box((-.096,0,.009),(.005,.138,.018),color,bevel=.001)


def build_hall(s):
    """Dress both storeys. The existing walls, doors, sills and lighting stay intact."""
    _materials(s)
    rooms=[r for r in make_rooms() if r['kind']=='class']
    artwork={'102':0,'104':1,'106':2,'203':9,'206':4,'207':3}
    def zone(x):
        return 'hall_main' if abs(x)<12.60 else ('hall_west' if x<0 else 'hall_east')
    for k,r in enumerate(rooms):
        x=r['xmin']+TH*.5
        with s.section(zone(x+r['d']*.5),namespace='hall'):
            with s.group((x,NORTH,r['origin'][2]),name='class_display_'+r['id']):
                _posters(s,r,k,artwork.get(r['id']))

    for sg in (-1,1):
        with s.section(zone(sg*14.7),namespace='hall'):
            _landing_case(s,sg)
            with s.group((sg*(14.70-1.56),48.23,BASE+PITCH*.5),name='landing_plant'):
                _planter(s,28+sg,1.13 if sg<0 else 1.05,sg>0)

    # Main routes and the 92 degree swing of every door remain clear.
    for level in (1,2):
        z=BASE+(level-1)*PITCH
        with s.section('hall_east',namespace='hall'):
            with s.group((18.065,SOUTH,z),pi,name='water_station'):
                _drink(s,level)
        with s.section('hall_west',namespace='hall'):
            with s.group((-18.965,SOUTH,z),pi,name='cleaning_corner'):
                _clean(s,level)
        with s.section('hall_main',namespace='hall'):
            with s.group(((-1.67 if level==1 else 7.21),NORTH-.216,z),name='waste_station'):
                _sorting(s)
        for j,x in enumerate(([-26.26,-7.23,32.78] if level==1 else [-9.54,24.10])):
            with s.section(zone(x),namespace='hall'):
                with s.group((x,NORTH-.243,z),name='gallery_seat'):
                    _bench(s,1.37 if j else 1.19)
                    if x>30:
                        with s.group((.405,0,.407),.17):
                            _book_stack(s)
                    elif x==-9.54:
                        _flask(s,'bottle_bench',(-.425,.034,.52),'hl_amber')
        for j,(x,q,form) in enumerate((
            [(-34.4,.93,0),(-9.51,.80,1),(1.21,.98,0),(9.6,.89,1),(31.44,.85,0)] if level==1 else
            [(-32.38,.85,1),(-6.79,.93,0),(-.24,.86,1),(26.17,.96,0),(34.36,.93,1)])):
            with s.section(zone(x),namespace='hall'):
                with s.group((x,NORTH-.292,z),name='gallery_planter'):
                    _planter(s,level*9+j,q,form)
        for j,x in enumerate([-26.5,-15.7,-8.32,-1.86,7.18,15.89,24.4,33.08]):
            # Thin abrasion marks on the original skirting, not another wall layer.
            with s.section(zone(x),namespace='hall'):
                s.panel((x+.13*level,NORTH-.005,z+.067),.48,.091,'hl_scuff'+str((j+level)%3),detail=1)


if __name__=='__main__':
    import sys
    if '--paint' in sys.argv:
        _paint()
