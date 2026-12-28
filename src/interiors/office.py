"""Two staff rooms. Small objects share the frame, steel cabinetry and finishes from the meeting room."""
from math import pi,sin,cos
from random import Random
from .common import box,rod,tube,profile,ball,frames,arc,seed,m,stack,panel,print_up,tex,potted
from .staff import file_cabinet, handle, paper, chair, cup, bottle
from .teaching import school_clock

def swivel(s,p,rz,shade):
    with s.group(p,rz=rz):
        for i in range(5):
            with s.group(rz=i*2*pi/5):
                box(s,(.136,0,.107),(.249,.047,.034),'iron',.011,rot=(0,.161,0))
                box(s,(.249,0,.068),(.029,.031,.044),'iron',.004)
                rod(s,(.261,-.021,.032),(.261,.021,.032),.031,'knob',n=12)
                rod(s,(.261,-.023,.032),(.261,.023,.032),.016,'smoke',n=8,detail=1)
        rod(s,(0,0,.114),(0,0,.305),.039,'iron')
        rod(s,(0,0,.296),(0,0,.428),.026,'silver')
        box(s,(0,0,.396),(.37,.407,.048),'jet',.019)
        box(s,(0,0,.436),(.453,.434,.076),shade,.033)
        box(s,(0,-.206,.59),(.064,.053,.348),'knob',.009,rot=(.14,0,0))
        box(s,(0,-.221,.777),(.432,.057,.407),'jet',.022,rot=(.125,0,0))
        box(s,(0,-.203,.77),(.394,.064,.374),shade,.029,rot=(.125,0,0))
        for a in (-1,1):
            tube(s,[(a*.223,-.162,.401),(a*.243,-.133,.575),(a*.243,-.118,.63),(a*.243,.126,.63),(a*.224,.156,.417)],.013,'iron',n=8)
            box(s,(a*.243,.017,.643),(.057,.281,.024),'jet',.011)
        s.collider((0,0,.321),(.48,.437,.642))
        s.collider((0,-.217,.754),(.416,.071,.405),rot=(.125,0,0))

def computer(s,p,num,tag,awake=True):
    with s.group(p):
        box(s,(0,0,.012),(.235,.159,.023),'iron',.009)
        box(s,(0,.019,.144),(.057,.049,.253),'smoke',.009,rot=(-.105,0,0))
        box(s,(0,.031,.244),(.117,.058,.133),'knob',.008)
        with s.actor(tag+'_lcd','toggle',(0,0,.251),mode='screen',on=awake,label='办公电脑'):
            box(s,(0,0,0),(.476,.041,.299),'jet',.009,hit=True)
            panel(s,(0,-.0214,.005),.456,.274,'staff_screen'+str(num%4),rough=.28,emit=.49)
            box(s,(.202,-.021,-.142),(.013,.0015,.003),'led',.0004,detail=1)
            for i in range(15):box(s,((i-7)*.021,.021,.092),(.013,.002,.042),'knob',.0005,detail=1)
        box(s,(-.03,-.26,.012),(.371,.131,.022),'jet',.005)
        print_up(s,(-.03,-.26,.0235),.367,.127,'staff_keys')
        box(s,(.244,-.265,.002),(.17,.167,.004),'navy',.001)
        ball(s,(.242,-.269,.021),(.033,.052,.019),'jet',n=12)
        rod(s,(.239,-.252,.039),(.245,-.252,.039),.006,'smoke',n=7,detail=1)
        tube(s,[(.242,-.22,.023),(.213,-.139,.004),(.163,-.119,.005),(.167,-.043,.006),(.214,.07,.004),(.212,.104,.007)],.0018,'jet',n=5,detail=1)
        tube(s,[(-.07,-.197,.011),(-.084,-.141,.006),(-.133,-.111,.004),(-.167,.041,.004),(-.145,.124,.004)],.0018,'jet',n=5,detail=1)
        rod(s,(-.145,.124,.001),(-.145,.124,.006),.024,'jet',n=14,detail=1)
        rod(s,(.212,.104,.001),(.212,.104,.006),.024,'jet',n=14,detail=1)
        tube(s,[(.017,.028,.188),(.021,.08,.128),(.086,.091,.029),(.159,.111,.008),(.212,.104,.003)],.0025,'jet',n=6,detail=1)

def mug(s,p,tag,active=False,tint='porcelain'):
    x,y,z=p
    scope=s.actor(tag,'prop',(x,y,z+.052),mass=.327,friction=.54,restitution=.18,label='拿起茶杯') if active else s.group((x,y,z+.052))
    with scope:
        profile(s,(0,0,0),[(.029,-.051),(.036,-.049),(.04,.047),(.039,.051),(.035,.051),(.033,-.041)],m(tint),n=22)
        pts=[(.039+.029*sin(j*pi/14),0,.03*cos(j*pi/14)) for j in range(15)]
        tube(s,pts,.005,tint,n=9)
        if not active:rod(s,(0,0,.011),(0,0,.012),.034,'brown',n=24)
        if active:
            s.collider((0,0,0),(.069,.069,.101));s.collider((.056,0,0),(.022,.012,.067))

def penjar(s,p,variant=0):
    with s.group(p):
        profile(s,(0,0,0),[(.039,0),(.039,.009),(.043,.108),(.043,.112),(.04,.112),(.036,.007)],m('bracket' if variant%2 else 'wine'),n=14)
        for i in range(6):
            a=i*pi/3;h=.167+.008*(i%3)
            rod(s,(.012*cos(a),.012*sin(a),.009),(.045*cos(a),.045*sin(a),h),.0047,['navy','blush','seal','lemon','iron','silver'][i],n=6)
            rod(s,(.045*cos(a),.045*sin(a),h),(.046*cos(a),.046*sin(a),h+.008),.0046,'nickel',n=6,detail=1)

def binder(s,p,count=5):
    with s.group(p):
        box(s,(0,0,.009),(.254,.282,.017),'greycream',.003)
        for i in range(count):
            x=(i-(count-1)*.5)*.046
            shade=('ink','binder','notebook','binder','green')[i%5]
            h=.302-.008*(i%2)
            box(s,(x,.015,.016+h/2),(.043,.236,h),shade,.004)
            box(s,(x,-.104,.196),(.031,.003,.125),'page',.001)
            box(s,(x,-.106,.249),(.027,.001,.011),'navy',0,detail=1)
            rod(s,(x,-.106,.068),(x,-.109,.068),.009,'silver',n=8,detail=1)
        for a in (-1,1):box(s,(a*.123,.024,.099),(.007,.24,.179),'nickel',.002)

def workdesk(s,p,rz,num,room):
    tag='office_'+str(num);rng=seed(room,tag);t=.745
    with s.group(p,rz=rz):
        s.box((0,0,t-.018),(1.35,.681,.036),'oak' if room['floor']==1 else 'maple',bevel=.005,hit=True)
        box(s,(0,0,t-.039),(1.341,.666,.008),'brown',.002)
        # Powder-coated pedestal and modesty panel.
        box(s,(-.457,.006,.356),(.38,.621,.695),'cream',.005)
        box(s,(-.453,.01,.046),(.354,.593,.083),'smoke',.006)
        s.collider((-.458,.013,.277),(.377,.607,.543))
        box(s,(.604,.006,.362),(.047,.616,.703),'cream',.006,hit=True)
        box(s,(.108,.296,.453),(1.03,.04,.39),'cream',.005,hit=True)
        for j in range(3):
            z=.16+j*.182
            box(s,(-.461,-.314,z),(.354,.021,.17),'enamel',.003)
            handle(s,-.461,-.326,z+.024,.112)
        # Short personal pencil tray on each desk.
        if num in (0,3,6):
            with s.actor(tag+'_drawer','slide',(-.434,-.312,.654),delta=[0,-.26,0],label='办公抽屉'):
                box(s,(0,-.003,0),(.327,.029,.088),'ivory',.003,hit=True)
                box(s,(0,.167,-.039),(.317,.344,.011),'greycream',.002,hit=True)
                handle(s,0,-.018,0,.118)
                for j in range(4):rod(s,(-.081+.038*j,.041,-.027),(-.095+.036*j,.215,-.027),.0066,'seal' if j==1 else 'navy',n=6,detail=1)
        else:
            box(s,(-.457,-.318,.65),(.357,.02,.083),'enamel',.003)
            handle(s,-.457,-.327,.652,.108)
        if num%4!=1:
            computer(s,(.116,.124,t),num+room['floor']-1,tag,awake=num%5!=2)
            if num%3!=2:binder(s,(-.498,.147,t),4 if num%2 else 5)
            else:potted(s,(-.525,.153,t),.61,num)
            stack(s,(-.468,-.164,t),height=.061,tags=('cool','green','bookpaper'),face='paper'+str(num%3),rz=rng.uniform(-.16,.135))
            penjar(s,(.542,.211,t),num)
            mug(s,(.554,-.123,t),tag+'_cup',num in (0,3),tint=['porcelain','turquoise','blush'][num%3])
        else:
            binder(s,(.462,.139,t))
            stack(s,(-.438,.042,t),height=.164,tags=('ink','green','navy','turquoise','blush','enamel','notebook'),face='paper1',rz=.035)
            for j in range(2):
                paper(s,(-.091+j*.24,-.124+j*.061,t),j,rz=(-.117,.145)[j],thick=.006+j*.01)
            rod(s,(-.01,-.16,t+.018),(.028,-.028,t+.018),.006,'seal')
            penjar(s,(-.196,.229,t),num)
            bottle(s,(.493,-.152,t),1.96,tag+'_water',dynamic=num==1)
            potted(s,(.133,.186,t),.53,num+2)
        swivel(s,(.086+((num%3)-1)*.052,-.564-rng.uniform(.043,.14),0),rng.uniform(-.224,.22),['ink','smoke','navy','jet'][num%4])

def cooler(s,p,rz=0):
    with s.group(p,rz=rz):
        box(s,(0,0,.437),(.344,.341,.856),'whitepaint',.023,hit=True)
        box(s,(0,-.166,.283),(.305,.029,.481),'greycream',.007)
        box(s,(0,-.167,.622),(.285,.035,.174),'bracket',.012)
        box(s,(0,-.167,.79),(.339,.073,.097),'ivory',.012)
        box(s,(0,-.208,.546),(.282,.132,.024),'iron',.008)
        for a in [-1,1]:
            box(s,(a*.066,-.207,.712),(.062,.072,.041),'ivory',.009)
            box(s,(a*.066,-.223,.74),(.032,.048,.012),'cap' if a<0 else 'binder',.004)
            rod(s,(a*.066,-.232,.687),(a*.066,-.232,.709),.011,'whitepaint')
        rod(s,(0,0,.861),(0,0,.884),.119,'jet',n=24)
        poly=[(.042,.868),(.042,.922),(.074,.946),(.122,.971),(.141,1.),(.141,1.06),(.133,1.066),(.133,1.088),(.14,1.091),(.14,1.214),(.135,1.224),(.135,1.246),(.141,1.251),(.141,1.303),(.127,1.323)]
        water=s.mat('in_r_big_jug','#4d91bd',rough=.16,metal=.06,alpha=.66,clearcoat=.3)
        profile(s,(0,0,0),poly,water,n=32)
        s.collider((0,0,1.083),(.26,.26,.437))
        for zz in [1.05,1.106,1.143,1.200,1.261]:s.torus((0,0,zz),.14,.0036,water,n=28,m=5,detail=1)

def printer(s,p):
    with s.group(p):
        box(s,(0,0,.329),(.961,.496,.653),'cream',.006,hit=True)
        for i in (-1,1):
            box(s,(i*.226,-.25,.342),(.442,.022,.582),'enamel',.003)
            handle(s,i*.044,-.267,.371,.147,True)
        box(s,(0,0,.672),(1.,.524,.034),'brown',.004)
        box(s,(-.094,.013,.815),(.553,.409,.253),'greycream',.018,hit=True)
        box(s,(-.094,-.19,.791),(.426,.056,.119),'warmwhite',.011)
        box(s,(-.094,-.215,.879),(.434,.038,.042),'jet',.005)
        box(s,(-.094,.024,.964),(.56,.41,.053),'whitepaint',.016)
        box(s,(-.094,-.177,1.002),(.496,.055,.038),'jet',.005)
        with s.actor('printer_cover','hinge',(-.094,.224,.996),axis=[1,0,0],angle=-.97,label='掀开复印机盖'):
            box(s,(0,-.159,.024),(.535,.317,.043),'whitepaint',.009,hit=True)
            box(s,(0,-.178,.044),(.31,.232,.024),'smoke',.006)
        box(s,(-.094,.048,.992),(.443,.231,.008),'iron',.002)
        print_up(s,(-.094,.032,.997),.28,.198,'paper0',rz=pi/2,detail=1)
        for j in range(6):box(s,(-.289+.028*j,-.18,1.022),(.022,.025,.007),'binder' if j==0 else 'greycream',.001,detail=1)
        stack(s,(.338,.017,.693),height=.117,tags=('page','bookpaper','page','warmwhite'),face='paper2')

def discussion(s,p):
    with s.group(p):
        rod(s,(0,0,.698),(0,0,.744),.715,'fawn',n=44)
        rod(s,(0,0,.722),(0,0,.745),.699,'deepwood',n=44)
        rod(s,(0,0,.024),(0,0,.691),.093,'silver',n=18)
        rod(s,(0,0,.011),(0,0,.041),.319,'iron',n=32,r2=.234)
        rod(s,(0,0,.679),(0,0,.705),.219,'iron',n=24)
        s.collider((0,0,.709),(1.279,1.03,.069))
        s.collider((0,0,.716),(1.06,1.273,.057))
        s.collider((0,0,.362),(.196,.196,.718))
        for i in range(4):
            a=i*pi*.5+.227
            with s.group(rz=a):
                chair(s,(.027,-.902,0),.054*(i-2))
                if i in [0,1,3]:cup(s,(-.181,-.391,.747),'paper_cup_'+str(i),active=(i==0))
        paper(s,(.111,-.251,.747),1,.296)
        paper(s,(-.214,.198,.747),0,pi+.067)
        potted(s,(.047,.108,.747),.45,5)

def office(s,r):
    w,d,h=r['w'],r['d'],r['h']
    upper=r['floor']==2
    # Four paired stations downstairs; upstairs leaves room for a lesson-planning table.
    num=0
    if not upper:
        for x in [2.077,5.247]:
            for sign in (-1,1):
                for a in (-1,1):
                    workdesk(s,(x+.684*a,d*.492+.344*sign,0),0 if sign==-1 else pi,num,r)
                    num+=1
            box(s,(x,d*.492,.891),(2.688,.014,.288),'notebook',.004)
            for a in (-1,1):box(s,(x+1.337*a,d*.492,.888),(.019,.024,.308),'greycream',.004)
    else:
        for sign in (-1,1):
            for j in range(3):
                workdesk(s,(w*.444+(j-1)*1.374,2.543+.345*sign,0),0 if sign==-1 else pi,num,r)
                num+=1
        box(s,(w*.444,2.543,.872),(4.096,.014,.252),'cool',.004)
        discussion(s,(w*.494,5.946,0))
    # Cabinets are matched to the paired glass-front filing cupboards in the site photo.
    for j in range(3 if not upper else 2):
        file_cabinet(s,(.936+.91*j,d-.243,0),width=.887,tag='office_front_'+str(j),openable=(j==0),choice=j+2+int(upper))
    for j in range(2):
        file_cabinet(s,(w-.943-.912*j,.236,0),pi,width=.881,tag='office_rear_'+str(j),openable=(j==0),choice=j+1)
    with s.group((1.02,.281,0),rz=pi):printer(s,(0,0,0))
    cooler(s,(w-1.382,d-.227,0))
    frames(s,(w*.612,d-.028,1.722),1.832,1.175,'staff_plan',side=.021)
    frames(s,(w*.499,.029,1.635),1.316,.918,'paper2',rz=pi,side=.016)
    school_clock(s,(w*.49,.014,2.483),pi)
    for j in range(3):
        y0=.5*(r['windows'][j][0]+r['windows'][j+1][0])
        frames(s,(.027,y0,2.025),.337,.72,'verse'+str(j+int(upper)*2),side=.01,mat='brown',rz=pi/2)
    for xx in [2.076,4.885]:potted(s,(xx,.313,0),1.29,int(xx*5)%7)
    if not upper:
        with s.group((w*.615,d-.325,0)):
            box(s,(0,0,.413),(1.742,.478,.803),'fawn',.008,hit=True)
            box(s,(0,0,.83),(1.782,.523,.032),'brown',.008)
            for a in range(4):
                xx=(a-1.5)*.418
                box(s,(xx,-.247,.421),(.406,.021,.745),'fawn',.004)
                handle(s,xx+.133*(-1 if a%2 else 1),-.263,.59,.119,True)
            stack(s,(-.393,-.039,.847),height=.103,tags=('notebook','green','ink','enamel'),face='paper0')
            potted(s,(.538,.027,.847),.799,3)
            binder(s,(.072,.018,.847),5)
