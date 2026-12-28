"""Classrooms and their blackboards. Dimensions inferred from photographs, in metres."""
from math import sin,cos,pi
from random import Random
from .common import (box,rod,ball,tube,m,tex,profile,arc,panel,frames,potted,stack,print_up,seed)
from .staff import handle, paper
from . import desks,lab

def school_clock(s,p,rz=0):
    with s.group(p,rz=rz):
        rod(s,(0,0,0),(0,-.049,0),.162,'iron',n=36)
        # Full circular texture faces -Y.
        n=48;verts=[(0,-.05,0)];uv=[(.5,.5)];faces=[]
        for k in range(n):
            a=k*2*pi/n;u,v=cos(a),sin(a)
            verts.append((u*.151,-.05,v*.151));uv.append((.5+u*.5,.5+v*.5));faces.append((0,k+1,(k+1)%n+1))
        s.mesh(verts,faces,tex(s,'clock',rough=.36),uv)
        s.torus((0,-.05,0),.154,.006,m('silver'),rot=(pi/2,0,0),n=40,m=7)

def board(s,p,w,h,*,label='讲台绿板',tag='greenboard',lesson=0,right=0,active=True,rz=0,eraser=False,reverse=False):
    with s.group(p,rz=rz):
        box(s,(0,-.023,0),(w,.046,h),'nickel',.013)
        box(s,(0,-.044,0),(w-.021,.009,h-.022),'iron',.004)
        line=h/2-.011
        for side in [-1,1]:
            box(s,(0,-.049,side*line),(w-.024,.013,.021),'silver',.003)
            box(s,(side*(w/2-.011),-.049,0),(.022,.012,h-.03),'silver',.003)
            for sign in (-1,1):
                box(s,(side*(w/2-.025),-.052,sign*(h/2-.025)),(.047,.013,.046),'iron',.005,detail=1)
                rod(s,(side*(w/2-.025),-.054,sign*(h/2-.025)),(side*(w/2-.025),-.061,sign*(h/2-.025)),.0038,'silver',n=8,detail=1)
        # Seam between the two chalk leaves. Same texture scale for writes as the browser canvas.
        for i,side in enumerate((-1,1)):
            span=w*.5-.029;ht=h-.053;x=side*(w*.25-.009);z=0
            idx=lesson if i==0 else right
            if not active:
                panel(s,(x,-.0515,0),span,ht,'chalk'+str(idx),rough=.74)
            else:
                with s.actor(tag+str(i),'board',(x,-.0515,0),width=span,height=ht,label=label+(' · 左' if i==0 else ' · 右')):
                    panel(s,(0,0,0),span,ht,'chalk'+str(idx),rough=.74)
        box(s,(0,-.051,0),(.006,.007,h-.049),'blackboard',.001)
        box(s,(w*.5-.11,-.052,h/2-.068),(.135,.004,.049),'whitepaint',.001,detail=1)
        box(s,(w*.5-.143,-.055,h/2-.068),(.029,.001,.027),'binder',.0002,detail=1)
        for j in range(3):box(s,(w*.5-.084,-.055,h/2-.059-.007*j),(.052,.001,.002),'smoke',0,detail=1)
        z=-h/2-.006
        box(s,(0,-.077,z),(w-.047,.12,.02),'silver',.002,hit=True)
        box(s,(0,-.133,z+.017),(w-.047,.008,.023),'nickel',.002)
        rng=Random(tag)
        if eraser:
            with s.actor(tag+'_eraser','prop',(w*(.314 if reverse else -.322),-.088,z+.033),mass=.085,friction=.77,restitution=.09,label='拿起黑板擦'):
                box(s,(0,0,-.009),(.124,.054,.022),'dust',.005)
                box(s,(0,0,.009),(.132,.057,.022),'deepwood',.004)
                box(s,(0,0,.021),(.072,.036,.003),'blush',.001)
                s.collider((0,0,0),(.131,.057,.04))
        if lesson or eraser:
            for i in range(9):
                x=rng.uniform(-.25,.28)*w;y=rng.uniform(-.121,-.067)
                size=rng.uniform(.016,.077)
                rod(s,(x,y,z+.015),(x+size,y+.003,z+.015),.005,rng.choice(('peach','chalk','chalk','lemon','lightblue')),n=8,detail=1)
            for j in range(18):
                xx=rng.uniform(-.44,.44)*w
                box(s,(xx,-.078,z+.0103),(rng.uniform(.012,.057),rng.uniform(.001,.034),.0005),'dust',0,detail=2)

def projector(s,room,active):
    x=room['w']*.5-1.216;d=room['d'];h=room['h'];y=d-1.83
    name='in_projector_dark'
    s.mat(name,'#465260',rough=.16,metal=.18)
    rod(s,(x,y,h),(x,y,h-.084),.097,'whitepaint',n=20)
    rod(s,(x,y,h-.08),(x,y,h-.573),.024,'silver',n=16)
    box(s,(x,y,h-.58),(.268,.148,.047),'enamel',.009)
    with s.actor('ceiling_projector','toggle',(x,y,h-.66),mode='screen',link=room['id']+'_screen',on=active,label='投影仪'):
        box(s,(0,0,0),(.371,.284,.129),'whitepaint',.018)
        box(s,(0,.14,-.01),(.339,.01,.079),'greycream',.004)
        for zz in (0,.018,-.018,-.036):box(s,(.066,.147,zz),(.163,.003,.008),'iron',.001,detail=1)
        for i in range(15):box(s,(.185,-.1+i*.014,.003),(.004,.006,.077),'iron',.001,detail=1)
        rod(s,(-.096,.116,.001),(-.096,.163,.001),.053,'knob',n=24)
        rod(s,(-.096,.158,.001),(-.096,.168,.001),.041,'silver',n=24)
        s.rod((-.096,.168,.001),(-.096,.171,.001),.036,name,n=24)
        glow=s.mat('in_r_projection','#cef3fb',rough=.08,emit=4.5)
        s.ball((-.096,.171,.001),(.031,.008,.031),glow)
        box(s,(-.129,-.139,-.022),(.018,.011,.008),'led',.002)
    tube(s,[(x-.011,y-.069,h-.007),(x-.012,y-.069,h-.35),(x-.039,y-.126,h-.61),(x-.076,y-.19,h-.666),(x-.088,y-.149,h-.68)],.0062,'knob',n=7,detail=1)
    # The right edge of the pull-down fabric sits near the centre of the school emblem.
    x=room['w']*.5-1.337
    depth=.316
    box(s,(x,d-.301,2.791),(2.806,.121,.116),'enamel',.012)
    box(s,(x,d-.316,2.734),(2.735,.041,.009),'knob',.002)
    for a in (-1,1):
        box(s,(x+a*1.405,d-.301,2.791),(.02,.127,.118),'cream',.005)
        box(s,(x+a*1.18,d-.153,2.797),(.049,.306,.057),'nickel',.003)
        rod(s,(x+a*1.18,d-.271,2.813),(x+a*1.18,d-.021,2.903),.008,'silver',n=8)
    with s.actor('screen','screenRoll',(x,d-depth,2.746),length=1.826,label='升降投影幕',link=room['id']+'_screen',open=not active):
        box(s,(0,0,-.892),(2.722,.006,1.785),'jet',.001)
        box(s,(0,-.003,-.89),(2.669,.002,1.731),'warmwhite',.0006)
        slide={'203':'vocabulary','204':'lecture'}.get(room['id'],'slide'+room['id'])
        panel(s,(0,-.0044,-.881),2.664,1.674,slide,rough=.84,emit=.16,col='#d1d9d9')
        rod(s,(-1.401,0,-1.795),(1.401,0,-1.795),.018,'iron',n=12)
        box(s,(0,-.004,-1.809),(.059,.014,.031),'jet',.004)

def _lesson(room):
    number=int(room['id'])
    return number if number in (103,106,107,203,206,207) else desks._grade(room)

def screen_console(s,r):
    # A pair of independently writable chalk leaves flanks the recessed digital display.
    x=r['w']*.5;d=r['d']
    frame=s.mat('in_r_railbronze','#907a54',metal=.48,rough=.39)
    with s.group((x,d-.009,1.628)):
        s.box((0,-.034,0),(4.637,.072,1.513),frame,bevel=.009)
        box(s,(0,-.071,0),(4.571,.008,1.47),'blackboard',.003)
        for sign in (-1,1):
            for offset in [.706,.737]:
                s.box((0,-.086,offset*sign),(4.62,.036,.015),frame,bevel=.003)
            for offset in [1.084,2.214,2.279]:
                s.box((offset*sign,-.094,0),(.036,.031,1.442),frame,bevel=.004)
            side='0' if sign<0 else '1'
            with s.actor('greenboard'+side,'board',(1.649*sign,-.096,0),width=1.085,height=1.386,label='教学屏旁绿板 · '+('左' if sign<0 else '右')):
                panel(s,(0,-.0006,0),1.085,1.386,'science_side'+side)
            box(s,(sign*2.224,-.119,-.048),(.014,.017,.154),'nickel',.004)
        with s.actor('teaching_screen','toggle',(0,-.088,.036),label='开启或关闭教学屏',mode='screen',on=True):
            box(s,(0,0,0),(2.134,.042,1.257),'knob',.019)
            panel(s,(0,-.022,.016),2.081,1.168,'waterjets',rough=.36,emit=.32)
            box(s,(0,-.016,-.59),(2.107,.013,.065),'nickel',.002)
            box(s,(.917,-.023,-.595),(.139,.008,.025),'knob',.003)
            for k in range(5):
                rod(s,(.875+k*.022,-.024,-.595),(.875+k*.022,-.029,-.595),.006,'led' if k==0 else 'cream',n=10,detail=1)
        box(s,(0,-.105,-.743),(4.586,.131,.024),'silver',.003,hit=True)
        box(s,(0,-.169,-.729),(4.585,.012,.027),'iron',.003)
        with s.actor('greenboard_eraser','prop',(1.471,-.137,-.71),mass=.085,friction=.77,restitution=.09,label='拿起黑板擦'):
            box(s,(0,0,-.009),(.124,.054,.022),'dust',.005)
            box(s,(0,0,.009),(.132,.057,.022),'deepwood',.004)
            s.collider((0,0,0),(.131,.057,.04))
        for i in range(5):
            rod(s,(-.18+i*.076,-.137,-.726),(-.126+i*.076,-.14,-.726),.005,'chalk' if i!=2 else 'peach')
    frames(s,(x,d-.035,2.691),4.58,.555,'growing',side=.004,mat='cream')
    for side in (-1,1):frames(s,(x+side*2.722,d-.046,1.956),.493,.364,'paper1',mat='fawn')

def platform(s,r):
    d=r['d'];w=r['w']
    # Shallow riser below the teacher's console. Its two ends stay clear of the passage.
    h=.104 if r['id']=='207' else .074
    width=w-2.11;depth=1.286
    with s.group((w*.5,d-depth*.5-.02,0)):
        mat=s.mat('in_r_plinth','#efecdf' if r['id']!='207' else '#b3afa7',rough=.44,tex='textures/rooms/riser.jpg',scale=1.5)
        s.box((0,0,h*.5),(width,depth,h),mat,bevel=.012,hit='step')
        box(s,(0,-depth*.5-.001,h-.021),(width-.019,.006,.024),'bracket',.002)
        for y in (.034,.055):
            box(s,(0,-depth*.5+y,h+.0004),(width-.043,.007,.001),'knob',.0001,detail=1)
        for side in [-1,1]:
            box(s,(side*(width*.5-.006),0,h-.02),(.013,depth-.027,.037),'iron',.004,detail=1)
    return h

def lectern(s,r):
    w,d=r['w'],r['d']; x=w*(.461 if r['id']=='207' else .635);y=d-(.831 if r['id'] in ('106','208') else .941);top=.875
    with s.group((x,y,0)):
        # Pale blue-grey sheet-steel audiovisual console with real drawer space.
        pl=s.mat('in_r_console','#b8c7c8',rough=.47,metal=.16)
        wood=s.mat('in_r_console_blue','#386ab4',rough=.31) if r['id']=='207' else s.mat('in_r_console_wood','#bd8256',rough=.48)
        s.box((0,0,.065),(1.158,.574,.116),pl,bevel=.009)
        for u in (-1,1):
            s.box((u*.576,0,.471),(.025,.57,.804),pl,bevel=.004)
            for v in (-1,1):
                box(s,(u*.509,v*.232,.021),(.064,.067,.042),'knob',.004)
            for j in range(8):
                box(s,(u*.589,-.167+.043*j,.203),(.004,.019,.059),'iron',.001,rot=(.42,0,0),detail=1)
        s.box((0,-.275,.443),(1.154,.028,.743),pl,bevel=.003)
        s.box((0,.257,.376),(1.151,.047,.596),pl,bevel=.006)
        box(s,(0,.283,.38),(.007,.005,.548),'greycream',.001)
        for side in (-1,1):handle(s,side*.067,.294,.42,.137,vertical=True)
        box(s,(0,0,.658),(1.142,.533,.025),'greycream',.004)
        s.collider((0,0,.336),(1.178,.568,.672))
        s.box((0,0,top-.022),(1.242,.632,.044),wood,bevel=.006,hit=True)
        # Pull on the corridor-side face; traveller along +Y reaches the end handle.
        s.box((.311,.016,.746),(.477,.501,.151),pl,bevel=.003)
        with s.actor('teacher_drawer','slide',(0,.199,.746),delta=(0,.236,0),label='拉开讲台抽屉'):
            s.box((-.242,.08,0),(.609,.027,.135),pl,bevel=.004,hit=True)
            s.box((-.242,-.16,-.058),(.607,.461,.015),pl,bevel=.004,hit=True)
            for v in (-.535,.051):s.box((v,-.151,0),(.014,.45,.11),pl,bevel=.002)
            s.box((-.242,-.382,0),(.596,.014,.127),pl,bevel=.002)
            with s.group((-.242,.101,0),rz=pi):handle(s,0,0,0,.147)
            for i in range(3):rod(s,(-.41+i*.095,-.15,-.038),(-.402+i*.095,.025,-.038),.006,'green' if i==2 else 'lemon',detail=1)
        # Marked keys and a master button on the operator console.
        box(s,(.532,.069,top+.008),(.132,.427,.023),'cream',.004)
        for i in range(4):
            box(s,(.532,-.077+i*.069,top+.024),(.093,.054,.012),'iron',.002)
            for j in range(3):rod(s,(.514+j*.016,-.074+i*.069,top+.029),(.514+j*.016,-.074+i*.069,top+.032),.004,'knob',n=8,detail=1)
        rod(s,(.532,.218,top+.022),(.532,.218,top+.041),.021,'seal',n=14)
        box(s,(-.479,-.107,top+.058),(.183,.139,.115),'seal',.007)
        box(s,(-.479,-.107,top+.097),(.18,.146,.017),'cap',.002)
        box(s,(-.479,-.107,top+.115),(.173,.129,.006),'page',.003)
        for i in range(6):rod(s,(-.542+i*.024,-.14,top+.118),(-.542+i*.024,-.083,top+.118),.005,'chalk',n=8,detail=1)
        if r.get('activity'):
            for i in range(4):lab.tangram(s,(.312,-.129,top+i*.018),rz=i*.035-.09,active=False)
            lab.tangram(s,(-.046,-.142,top),.048,tag='lecture_set')
            stack(s,(-.275,.138,top),w=.217,d=.237,height=.055,tags=('ink','blush','whitepaint'),face='paper1',rz=.023)
        else:
            paper(s,(.161,.004,top),0,pi-.03,.009)
            stack(s,(-.125,-.089,top),height=.058,tags=('green','notebook','navy'),face='paper1',rz=-.034)
            rod(s,(.129,.097,top+.014),(.268,.058,top+.014),.005,'iron')
        with s.group((-.468,.097,top)):
            profile(s,(0,0,0),[(.039,.001),(.041,.004),(.044,.105),(.045,.107),(.038,.107),(.037,.008)],m('cool'),n=14)
            for j in range(8):
                a=j*.785; q=.028+.018*(j%2)
                rod(s,(.012*cos(a),.012*sin(a),.018),(q*cos(a),q*sin(a),.199-.011*(j%4)),.0053,['blush','lemon','navy','ink'][j%4],n=7)
        box(s,(.313,-.28,.722),(.144,.012,.058),'page',.002,detail=1)
        box(s,(.313,-.29,.734),(.123,.005,.015),'binder',.001,detail=1)
        for j in range(4):box(s,(.313,-.29,.716-.005*j),(.095,.005,.0018),'ink',.0003,detail=2)

def _water_row(s,r,n):
    rng=seed(r,'back cups')
    colors=['binder','cream','lightblue','turquoise','blush','notebook','green','navy','page']
    for j in range(n):
        x=-1.95+j*3.696/(n-1)+rng.uniform(-.039,.052);y=-rng.uniform(.172,.346)
        height=rng.uniform(.142,.244);radius=rng.uniform(.032,.041)
        coat=rng.choice(colors)
        with s.group((x,y,.698)):
            profile(s,(0,0,0),[(radius*.85,0),(radius,.004),(radius,height-.039),(radius*.84,height-.022)],m(coat),n=12)
            rod(s,(0,0,height-.022),(0,0,height-.003),radius*.918,'ivory' if j%3 else 'knob',n=12)
            rod(s,(0,0,height-.003),(0,0,height),radius*.82,coat,n=12,detail=1)
            if j%4==2:
                tube(s,[(radius,0,height-.048),(radius+.018,0,height-.051),(radius+.027,0,height-.083),(radius+.015,0,height-.115),(radius*.8,0,height-.119)],.0052,coat,n=6,detail=1)
            if j%3==0:
                box(s,(0,-radius-.0007,height*.41),(.047,.001,.026),'bookpaper',.0004,detail=1)
                for k in range(3):
                    box(s,(0,-radius-.00125,height*.41+.0047*k-.0047),(.029-.003*k,.0006,.0018),'knob',.0002,detail=2)

def _metal_shelf(s,r,x):
    with s.group((x,-.213,0)):
        w=1.053
        box(s,(0,.191,.957),(w,.023,1.909),'cream',.008)
        for a in (-1,1):
            box(s,(a*(w*.5-.012),0,.957),(.025,.386,1.909),'greycream',.004)
            box(s,(a*(w*.5-.025),-.192,.957),(.054,.024,1.909),'enamel',.003)
        box(s,(0,0,.267),(w-.03,.36,.528),'enamel',.004)
        for a in (-1,1):
            box(s,(a*.244,-.176,.287),(.48,.04,.475),'ivory',.003)
            handle(s,a*.047,-.196,.366,.105,vertical=True)
        for z in (.549,.892,1.223,1.558,1.908):
            box(s,(0,0,z),(w-.033,.372,.026),'greycream',.004)
            box(s,(0,-.185,z+.004),(w-.05,.016,.031),'enamel',.002)
        s.collider((0,0,.958),(w,.394,1.916))
        if r['id'] in ('104','106'):return
        rng=seed(r,'supply shelf')
        for i in range(rng.randint(1,3)):
            stack(s,(rng.uniform(-.255,.217),-.024,[.562,.905,1.236][i]),height=.11-i*.019,
                  tags=('notebook','cream','ochre','green'),rz=rng.uniform(-.024,.031),face='paper1')

def noticeboard(s,r):
    w,d=r['w'],r['d'];id=r['id'];theme=desks._grade(r)
    child=id in ('102','103','104','106')
    modern=id=='207'
    with s.group((w*.5,.008,0),rz=pi):
        left,right=(805,806) if child else ({'107':7,'108':801,'202':802,'203':7,'204':801,'206':802,'207':803,'208':803}[id],0)
        board(s,(0,0,1.673),4.26,1.249,lesson=left,right=right,active=True,label='后黑板',tag='rear_board')
        if modern:
            school_clock(s,(0,0,2.614))
            for side in (-1,1):frames(s,(side*2.698,-.026,1.769),.591,.426,'paper0',side=.009,mat='fawn')
        else:
            box(s,(0,-.036,2.637),(.406,.053,.339),'iron',.016)
            box(s,(0,-.069,2.637),(.398,.014,.335),'silver',.006)
            panel(s,(0,-.077,2.637),.366,.299,'timepiece',rough=.34)
            _metal_shelf(s,r,-2.78)
        if not child and not modern:
            for i in range(3):
                x=.449+i*.574
                with s.group((x,-.063,1.96),rot=(0,.044*(i-1),0)):
                    panel(s,(0,0,-.19),.282,.381,'paper'+str((i+theme)%3))
                    for v in (-1,1):ball(s,(v*.102,-.006,-.027),.0085,'lemon' if not i else 'pin',n=8)
        # Repurposed wooden desks form an open drinking-water shelf below the board.
        for j in range(4):
            xx=(j-1.5)*1.064
            surface='binder' if modern else ('brown' if (j+theme)%4==0 else 'fawn')
            with s.group((xx,-.238,0)):
                box(s,(0,0,.681),(1.056,.409,.034),surface,.005)
                box(s,(0,0,.517),(1.018,.359,.021),surface,.003)
                box(s,(0,.172,.592),(1.02,.015,.139),'brown',.002)
                for side in (-1,0,1):box(s,(side*.499,0,.591),(.018,.361,.132),surface,.002)
                for sign in (-1,1):
                    for v in (-1,1):
                        box(s,(sign*.48,v*.151,.255),(.036,.039,.512),'bracket' if modern else 'brown',.003)
                        box(s,(sign*.48,v*.151,.018),(.037,.04,.036),'knob',.003,detail=1)
                s.collider((0,0,.346),(1.045,.396,.691))
                if not child and j%2==0:
                    stack(s,(.201,-.014,.529),height=.071,tags=('notebook','lemon','ink'))
        if not modern:_water_row(s,r,14 if child else 8)

def side_wall(s,r):
    w,d,h=r['w'],r['d'],r['h']
    grade=desks._grade(r)
    wins=r['windows']
    for j,(l,rw) in enumerate(zip(wins,wins[1:])):
        x=.027
        y=(l[0]+l[1]*.5+rw[0]-rw[1]*.5)*.5
        if rw[0]-rw[1]/2-(l[0]+l[1]/2)>.42:
            frames(s,(x,y,2.126),.338,.736,'verse'+str((grade+j-1)%6),side=.012,mat='brown',rz=pi/2)
    # White cable trunking, sockets and the local heating riser on the window wall.
    y=.162
    for side in (0,1):
        yy=y+side*.073
        rod(s,(.064,yy,0),(.064,yy,h-.1),.024,'whitepaint',n=12)
        for z in (.218,1.44,2.84):
            rod(s,(.064,yy,z-.016),(.064,yy,z+.016),.029,'cream',n=10,detail=1)
            box(s,(.036,yy,z),(.058,.094,.028),'enamel',.005,detail=1)
    # Condensate, power and outlet routes for the air conditioners are on the shell.
    if r['id']!='207':
        frames(s,(w-.725,d-.021,1.859),.663,.494,'paper2',side=.008,mat='warmwhite')

def room_class(s,r):
    w,d=r['w'],r['d'];key=r['id']
    activity=(r.get('activity',False) or key=='204')
    r=dict(r,activity=activity)
    desks.populate(s,r)
    if key=='207':
        screen_console(s,r)
    else:
        lesson=_lesson(r)
        deployed=key in ('203','204')
        reverse=deployed or key in ('106','108','208')
        left,right=(lesson,804) if key=='203' else ((0,lesson) if reverse else (lesson,0))
        board(s,(w*.5,d-.007,1.603),4.69,1.365,lesson=left,right=right,eraser=True,reverse=True)
        frames(s,(w*.5,d-.028,2.505),4.29,.358,'motto',side=.003,depth=.013,mat='whitepaint')
        projector(s,r,active=deployed)
    riser=platform(s,r)
    with s.group((0,0,riser)):
        lectern(s,r)
    if key in ('104','106'):
        # A further table at the side of the teacher's cabinet in the second-year room.
        with s.group((3.47,d-.938,riser)):
            desks.table(s,.586,1,adjustable=True)
    noticeboard(s,r)
    side_wall(s,r)
    if activity:
        for row,col,x,y,ht,_ in desks.layout(r):
            if row==0 and col<2:
                lab.tangram(s,(x-.176,y-.017,ht),.122 if col else -.119,tag='kit'+str(col))
                lab.tangram(s,(x+.318,y+.027,ht),.076 if col else -.164,tag='kitClosed'+str(col),active=False)
    if key in ('102','103','108'):
        potted(s,(.451,d-.387,0),1.21,desks._grade(r)+2)
