"""Art studio and reading room. Invented layouts using the observed classroom palette."""
from math import atan2, cos, hypot, pi, sin, tau
from . import desks
from .common import m, box, ball, rod, tube, profile, potted, seed, stack

_ATLASES = {'library':(4,2),'gallery':(3,4),'spines':(16,1),
            'plaques':(2,4),'study':(1,1)}
_TITLES = ('西游记','昆虫记','海底两万里','安徒生童话','唐诗三百首',
           '鲁滨逊漂流记','山海经','格林童话')
_SWATCHES = ('seal','ochre','navy','lightblue','bookpaper','fawn','turquoise','cool')
_COLORS = ('lemon','peach','cap','seal','blush','wine','turquoise','green','binder','navy','ink','jet')


def _palette(s):
    desks.palette(s)
    for name in _ATLASES:
        s.mat('in_desk_'+name,'#ffffff',rough=.77,tex='textures/desk/'+name+'.jpg')
    for name,col,rough,metal in [('cobalt','#2c5278',.23,0),('linen','#ead4a7',.89,0),
                                 ('cloth','#c79e5c',.92,0),('scarlet','#c04731',.32,0),
                                 ('pear','#bbad3b',.4,0),('vermillion','#d45d2f',.35,0),
                                 ('jade','#165b4d',.2,.17),('rug','#416a70',.94,0),
                                 ('wood','#a87045',.48,0),('cream','#f9e2b0',.43,0)]:
        s.mat('in_desk_st_'+name,col,rough=rough,metal=metal)
    s.mat(_st('bulb'),'#fff1cb',rough=.36,emit=3.65)


def _st(k):
    return 'in_desk_st_'+k


def _uv(atlas,index):
    nx,ny = _ATLASES[atlas]
    gap = .024 if atlas=='spines' else .005
    return [((index%nx+gap+(1-gap*2)*x)/nx, 1-(index//nx+gap+(1-gap*2)*y)/ny)
            for x,y in ((0,1),(1,1),(1,0),(0,0))]


def _image(s,atlas,index,p,w,h,*,up=False,detail=0):
    verts = [(p[0]+u*w,p[1]+(v*h if up else 0),p[2]+(0 if up else v*h))
             for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
    s.mesh(verts,[(0,1,2,3)],'in_desk_'+atlas,uv=_uv(atlas,index),detail=detail)


def _plaque(s,index,p,width):
    with s.group(p):
        box(s,(0,0,0),(width+.028,.021,width/3+.027),'fawn',.005)
        _image(s,'plaques',index,(0,-.011,0),width,width/3)


def _rail(s,a,b,size,mat='maple',detail=0,*,hit=False):
    dx,dy,dz = (v-u for u,v in zip(a,b))
    rx,ry = size
    s.box(tuple((u+v)*.5 for u,v in zip(a,b)),(rx,ry,hypot(dx,dy,dz)),mat,
          rot=(0,atan2(hypot(dx,dy),dz),atan2(dy,dx)),bevel=.002,detail=detail,hit=hit)


def _worktable(s,w,d,h,apron=True):
    s.box((0,0,h-.018),(w,d,.036),'maple',bevel=.005,hit=True)
    box(s,(0,0,h-.038),(w-.014,d-.014,.008),'fawn',.002)
    for ex in (-1,1):
        x = ex*(w*.5-.06)
        s.collider((x,0,h*.5-.021),(.049,d-.07,h-.042))
        for ey in (-1,1):
            y = ey*(d*.5-.06)
            box(s,(x,y,h*.5-.018),(.043,.043,h-.048),'greycream',.0023)
            box(s,(x,y,.012),(.046,.046,.024),'iron',.003)
        if apron:
            box(s,(x,0,h-.077),(.025,d-.102,.072),'greycream')
            box(s,(0,ex*(d*.5-.059),h-.077),(w-.135,.021,.071),'greycream')
        box(s,(x,0,.134),(.028,d-.126,.028),'greycream',.002)


def _frame(s,p,w,idx,*,pin=False):
    h = w*.75
    with s.group(p):
        if pin:
            box(s,(0,0,0),(w+.044,.004,h+.044),'page',.0007)
            _image(s,'gallery',idx,(0,-.0024,0),w,h)
            ball(s,(0,-.006,h*.5+.012),.009,'pin',n=8)
        else:
            s.box((0,0,0),(w+.103,.034,h+.103),'oak',bevel=.004)
            box(s,(0,-.0184,0),(w+.074,.004,h+.074),'page',.001)
            _image(s,'gallery',idx,(0,-.0209,0),w,h)


def _easel(s,idx):
    for sign in (-1,1):
        _rail(s,(sign*.305,-.177,.009),(sign*.13,.094,1.477),(.036,.045),hit=True)
        box(s,(sign*.305,-.177,.013),(.047,.053,.026),'iron',.002)
    _rail(s,(0,.41,.009),(0,.067,1.24),(.04,.047),hit=True)
    _rail(s,(0,-.114,.368),(0,.151,1.70),(.035,.043),hit=True)
    for y,z,w in ((-.097,.458,.52),(.036,1.18,.39)):
        s.box((0,y,z),(w,.041,.056),'maple',bevel=.003,hit=True)
        for sign in (-1,1):
            rod(s,(sign*(w*.5-.028),y-.025,z),(sign*(w*.5-.028),y-.016,z),.007,'knob',n=8)
    for ex in (-1,1):
        tube(s,[(0,.30,.394),(ex*.14,.127,.313),(ex*.24,-.061,.414)],
             .0025,'bracket',n=5,detail=1)
    with s.group((0,-.049,1.099),rot=(-.177,0,0)):
        s.box((0,0,0),(.711,.019,.553),'oak',bevel=.003)
        box(s,(0,-.011,0),(.664,.003,.501),'page')
        _image(s,'gallery',idx,(0,-.013,0),.63,.4725)
        for x in (-.24,.24):
            box(s,(x,-.015,.254),(.048,.017,.043),'jet',.003)
            tube(s,[(x-.012,-.024,.265),(x-.015,-.025,.297),
                    (x+.015,-.025,.297),(x+.012,-.024,.265)],.0019,'silver',n=5,detail=1)
        s.box((0,-.022,-.286),(.746,.099,.021),'maple',bevel=.003,hit=True)
        box(s,(0,-.066,-.275),(.745,.012,.019),'ochre')
        rod(s,(-.242,-.051,-.268),(-.053,-.051,-.268),.005,'navy',n=7)
    s.collider((0,-.049,1.099),(.714,.047,.571),rot=(-.177,0,0))


def _fruit(s,name,radius,*,dynamic=False):
    r = radius
    if name=='pear':
        rings=[(.55,0),(.85,.12),(1,.57),(.93,1.13),(.63,1.63),(.49,2.15),(.31,2.42),(.09,2.45)]
    else:
        rings=[(.4,0),(.61,.089),(.91,.49),(1,1.09),(.94,1.48),(.67,1.77),(.43,1.83),(.21,1.72),(.072,1.59)]
    profile(s,(0,0,0),[(u*r,v*r) for u,v in rings],_st(name),n=16)
    z = rings[-1][1]*r
    tube(s,[(0,0,z-.003),(-.003,.001,z+.016),(.004,.003,z+.032)],.002,'brown',n=6)
    ball(s,(.013,.006,z+.021),(.019,.008,.0016),'leaf',rot=(.21,-.44,.23),n=8)
    if dynamic:
        # An apple rolls between its lobes, rocks and settles on the flats.
        for angle in (0,pi/3,2*pi/3):
            s.collider((0,0,1.04*r),(1.96*r,.58*r,.84*r),rz=angle)
        s.collider((0,0,.915*r),(.94*r,.94*r,1.83*r))
        s.collider((.004,.002,z+.022),(.011,.010,.020))
    else:
        s.collider((0,0,.5*z),(1.76*r,1.76*r,z))


def _demonstration(s):
    _worktable(s,1.12,.655,.79)
    # Folded linen with longitudinal stripes. The free end hangs over the front.
    with s.group((0,0,.79)):
        rows=[(-.369,-.385),(-.372,-.293),(-.365,-.173),(-.347,-.075),(-.341,-.012),
              (-.329,.003),(-.318,.004),(-.25,.004),(-.126,.004),(.116,.004),(.259,.005),(.30,.004)]
        def sheet(xs,offset,mat):
            vs,fs=[],[]
            for i,(y,z) in enumerate(rows):
                for j,x in enumerate(xs):
                    drop=max(.01,-z*2)
                    wiggle=sin(36*x+z*2)+.4*sin(53*x-z)
                    vs.append((x,y+drop*.022*wiggle-offset,z+.0017*wiggle*drop+offset))
                    if i and j:
                        k=len(vs)-1;f=k-len(xs)
                        fs.append((f-1,f,k,k-1))
            s.mesh(vs,fs,mat,smooth=True)
        sheet([-.4+.02*j for j in range(41)],0,_st('linen'))
        for x in (-.36,-.214,.205,.358):
            sheet([x,x+.009,x+.018],.00045,_st('cloth'))
        base=.0045
        rings=[(.067,0),(.073,.014),(.074,.031),(.105,.093),(.111,.152),(.097,.2),
               (.047,.260),(.037,.295),(.041,.32),(.045,.326),(.045,.333),(.036,.333),
               (.033,.326),(.032,.298),(.039,.263),(.084,.199),(.093,.15),(.057,.032)]
        profile(s,(0,.062,base),rings,m('porcelain'),n=30,closed=False)
        for r,z in [(.087,.057),(.092,.067),(.041,.318),(.045,.327)]:
            s.torus((0,.062,base+z),r,.0035,_st('cobalt'),n=26,m=5)
        for k in range(11):
            a=tau*k/11
            s.torus((.111*sin(a),.062-.111*cos(a),base+.147),.018,.004,
                    _st('cobalt'),rot=(pi/2,0,a),n=13,m=5)
        s.collider((0,.062,.164),(.18,.18,.319))
        with s.group((.162,-.012,base)):
            _fruit(s,'pear',.059)
        with s.group((-.006,-.144,base)):
            _fruit(s,'vermillion',.058)
        r=.062
        with s.actor('desk_art_apple','prop',(-.183,-.056,base+.915*r+.0009),
                     label='静物苹果',mass=.212,restitution=.115,friction=.46):
            with s.group((0,0,-.915*r)):
                _fruit(s,'scarlet',r,dynamic=True)
        s.collider((0,-.016,.002),(.796,.624,.004))


def _paintbox(s,*,dynamic=False):
    box(s,(0,0,.0085),(.185,.083,.017),'whitepaint',.005)
    for i,color in enumerate(_COLORS):
        x,y=(i%6-2.5)*.029,(i//6-.5)*.036
        rod(s,(x,y,.016),(x,y,.0186),.013,'cream',n=12,detail=1)
        rod(s,(x,y,.017),(x,y,.019),.0117,color,n=12)
    s.collider((0,0,.0095),(.185,.083,.019))


def _brushcup(s,rng,small=False):
    mat=rng.choice(('porcelain','greycream','turquoise','lightblue','lemon'))
    profile(s,(0,0,0),[(.038,0),(.042,.004),(.047,.103),(.048,.109),(.044,.11),(.041,.104),(.037,.015)],m(mat),n=14,closed=False)
    rod(s,(0,0,.04),(0,0,.048),.038,'iron',n=12)
    for j in range(3 if small else 6):
        a=(j+rng.uniform(-.27,.27))*2.19
        dx,dy=rng.uniform(.046,.072)*cos(a),rng.uniform(.049,.068)*sin(a)
        z=rng.uniform(.185,.264)
        def p(t):return (t*dx,t*dy,.035+t*z)
        rod(s,p(0),p(.79),.0041,rng.choice(('bamboo','cap','binder','navy','fawn')),n=7)
        rod(s,p(.79),p(.895),.005,'silver',r2=.006,n=7)
        rod(s,p(.895),p(1),.006,rng.choice(('brown','ochre','wine','ink')),n=7,r2=.0007)
    s.collider((0,0,.055),(.084,.084,.11))


def _art_paper(s,rng,idx):
    box(s,(0,0,.0007),(.334,.259,.0014),'page',.0003)
    if idx>=0:
        _image(s,'gallery',idx,(0,0,.0016),.309,.232,up=True)
    for dx in (-.13,.13):
        box(s,(dx,.124,.0021),(.036,.017,.001),'bookpaper',.0002,rz=.07,detail=1)


def _sink(s):
    box(s,(0,0,.383),(1.259,.576,.766),'greycream',.01,hit=True)
    for x in (-.306,.306):
        box(s,(x,-.294,.398),(.605,.025,.681),'ivory',.004)
        box(s,(x*.24,-.316,.594),(.094,.021,.014),'bracket',.005)
    for x in (-.498,.498):
        box(s,(x,0,.794),(.30,.613,.056),'porcelain',.006)
    for y in (-.257,.257):
        box(s,(0,y,.794),(.70,.1,.056),'porcelain',.006)
    box(s,(0,0,.769),(.701,.416,.019),'smoke',.008)
    rod(s,(0,0,.779),(0,0,.781),.036,'bracket')
    from waterworks import soap_studio,tap_detail
    soap_studio(s)
    with s.actor('art_tap','valve',(-.12,.081,1.01),label='水彩清洗池',water='art',
                 outlet=[0,0,0],bowl=[.12,-.081,-.231],radius=.0056,lpm=5.65,temperature=18):
        tube(s,[(0,.167,-.193),(0,.167,.023),(0,.148,.06),(0,.024,.06),(0,0,.035),(0,0,0)],.013,'silver',n=14)
        box(s,(0,.159,-.113),(.145,.023,.019),'silver',.006)
        s.rod((0,0,0),(0,0,.023),.015,'chrome',n=14)
        tap_detail(s,(0,0,0),.015)
        s.collider((0,0,.024),(.027,.028,.05),surface='metal')
        s.collider((0,.083,.058),(.027,.165,.026),surface='metal')
        s.collider((0,.167,-.084),(.027,.027,.214),surface='metal')
    s.camera('artbasin',(.164,-.858,1.458),(-.088,.042,.904),44,ev=1.57,aperture=6.4)
    rod(s,(.5,.091,.822),(.5,.091,.94),.045,'turquoise')
    rod(s,(.5,.091,.94),(.5,.091,.967),.026,'whitepaint')
    box(s,(.477,.091,.971),(.094,.029,.013),'whitepaint',.003)
    s.collider((0,0,.792),(1.295,.61,.058))


def _rear_cabinet(s,rng):
    s.box((0,0,.426),(5.8,.428,.792),'maple',bevel=.006,hit=True)
    box(s,(0,0,.04),(5.73,.379,.08),'brown',.006)
    box(s,(0,0,.841),(5.86,.453,.038),'cream',.006,hit=True)
    for j in range(12):
        x=(j-5.5)*.479
        box(s,(x,-.22,.431),(.472,.021,.742),'ivory',.003)
        box(s,(x+(.16 if j%2==0 else -.16),-.25,.598),(.018,.029,.111),'bracket',.004)
        box(s,(x,-.233,.664),(.117,.006,.038),'silver',.001)
        box(s,(x,-.237,.664),(.094,.003,.025),'bookpaper',.001)
    for i in range(4):
        with s.group((-1.1+i*.39,0,.86)):
            _brushcup(s,rng)
    for i in range(8):
        x=1.14+.136*i
        rod(s,(x,0,.86),(x,0,.978),.053,_COLORS[i],n=12)
        rod(s,(x,0,.887),(x,0,.94),.0536,'bookpaper',n=12)
        rod(s,(x,0,.978),(x,0,.991),.055,'ivory',n=12)
    for j in range(4):
        s.box((-1.96,-.041,.865+j*.011),(.637,.316,.011),
              m(('page','bookpaper','lightblue','whitecloth')[j]),rz=.013*j,bevel=.002)
    potted(s,(-2.61,0,.86),.76,4)
    potted(s,(2.57,0,.86),.8,5)


def art(s,room):
    _palette(s)
    w,d=room['w'],room['d']
    rng=seed(room,'painting')
    cx=w*.467
    with s.group((cx,d-.045,1.766)):
        box(s,(0,0,0),(3.73,.068,1.278),'silver',.006)
        _image(s,'study',0,(0,-.0345,0),3.684,1.226)
        box(s,(0,-.072,-.64),(3.73,.118,.021),'silver',.002)
        box(s,(-1.135,-.081,-.606),(.179,.088,.047),'ink',.007)
        for j in range(5):
            rod(s,(.44+j*.12,-.082,-.621),(.507+j*.12,-.082,-.621),.007,
                rng.choice(('chalk','peach','lightblue')),n=7)
    with s.group((cx,d-.505,0)):
        _demonstration(s)
    with s.group((1.056,d-.377,0)):
        _sink(s)
    with s.group((5.854,d-.048,1.728)):
        _frame(s,(0,0,0),.674,3)
        _plaque(s,7,(0,0,.526),.70)
    # Six drawing stations per row and three independently posed easels.
    for col,x in enumerate((1.361,cx,2*cx-1.361)):
        turn=(.35,0,-.35)[col]
        with s.group((x-(.231 if col==1 else 0),d-1.601,0),rz=turn):
            _easel(s,(9,1,0)[col])
            with s.group((0,-.548,0),rz=.07):
                desks.stool(s,.36,wood=(col!=0),variant=col*4)
        for row,y in enumerate((2.006,3.568,5.097)):
            with s.group((x,y,0),rz=rng.uniform(-.008,.008)):
                _worktable(s,1.36,.664,.669)
                for sign in (-1,1):
                    with s.group((sign*.34,rng.uniform(-.522,-.466),0),rz=rng.uniform(-.2,.2)):
                        desks.stool(s,.36,rng.random()<.32,variant=rng.randrange(15))
                    with s.group((sign*.342,-.104,.669),rz=rng.uniform(-.102,.102)):
                        _art_paper(s,rng,rng.choice([-1,-1,0,0,1,2,4,5,6,7,8]))
                    with s.group((sign*.568,-.085,.669),rz=rng.uniform(-.14,.14)):
                        desks._pencil(s,rng.choice(('jade','ochre','rose')))
                    if row==0 and col==2 and sign==1:
                        with s.actor('desk_art_colors','prop',(.391,.172,.68),
                                     label='十二色水彩盒',mass=.141,friction=.56,restitution=.045):
                            with s.group((0,0,-.0095)):_paintbox(s,dynamic=True)
                    elif rng.random()<.7:
                        with s.group((sign*.385,.181,.669),rz=rng.uniform(-.17,.17)):
                            _paintbox(s)
                with s.group((.021,.145,.669)):
                    _brushcup(s,rng,small=(row==1))
                rod(s,(-.181,.175,.669),(-.181,.175,.773),.046,'greycream',n=12,r2=.052)
                rod(s,(-.181,.175,.772),(-.181,.175,.774),.046,'smoke',n=12)
    with s.group((cx,.255,0),rz=pi):
        _rear_cabinet(s,rng)
    with s.group((cx,.057,1.716),rz=pi):
        box(s,(0,0,0),(5.77,.069,1.421),'bamboo',.007)
        box(s,(0,-.035,0),(5.694,.012,1.346),'dust',.002)
        for j in range(10):
            with s.group(((j%5-2)*1.11,-.045,(-.313 if j<5 else .312)),rot=(0,rng.uniform(-.039,.039),0)):
                _frame(s,(0,0,0),.729,(j+1)%10,pin=True)
        _plaque(s,6,(0,0,.933),.97)


def _hardback(s,idx):
    """Illustrated front, overhanging boards, cloth joint and exposed paper edges."""
    cloth=_SWATCHES[idx]
    box(s,(.001,0,.012),(.164,.224,.020),'bookpaper',.0008)
    for z in (.0008,.0232):
        box(s,(0,0,z),(.172,.230,.0016),cloth,.00045)
    box(s,(-.084,0,.012),(.005,.23,.024),cloth,.0018)
    _image(s,'library',idx,(0,0,.0242),.171,.229,up=True)
    box(s,(.0831,0,.009),(.00055,.222,.0006),'cream',.0001,detail=1)
    box(s,(.0831,0,.016),(.00055,.222,.0006),'cream',.0001,detail=1)


def _borrow(s,key,idx,p,rz=0):
    with s.actor('desk_read_'+key,'prop',(p[0],p[1],p[2]+.0134),rz=rz,
                 label='《'+_TITLES[idx]+'》',mass=.365,friction=.58,restitution=.065):
        with s.group((0,0,-.012)):
            _hardback(s,idx)
            s.collider((0,0,.012),(.172,.23,.024))


def _shelf_books(s,rng,width,base,depth,offset=0):
    """Individual, varying hardcover bodies with all printed spines batched together."""
    x=offset-width*.5+.011
    vs,fs,uv=[],[],[]
    k=rng.randrange(16)
    while x+ .022 < offset+width*.5:
        series=rng.randint(2,5)
        h=rng.choice((.187,.211,.235,.222,.242,.214))
        thickness=rng.uniform(.022,.045)
        for i in range(series):
            if x+thickness>offset+width*.5-.009:break
            if i==0 and rng.random()<.32:
                x+=rng.uniform(.012,.048)
                if x+thickness>offset+width*.5-.008:break
            t=thickness
            front=-depth*.5+rng.uniform(.012,.036)
            d=min(depth-.042,h*.715)
            hh=h+rng.uniform(-.005,.004)
            box(s,(x+t*.5,front+d*.5,base+hh*.5),(t,d,hh),
                _SWATCHES[k%8],min(.0017,.08*t))
            j=len(vs)
            a,b=x+.0008,x+t-.0008
            y=front-.00028
            vs.extend(((a,y,base+.001),(b,y,base+.001),(b,y,base+hh-.001),(a,y,base+hh-.001)))
            fs.append((j,j+1,j+2,j+3))
            uv.extend(_uv('spines',k))
            x+=t+.0019
            k=(k+1)%16
        if x+thickness>offset+width*.5-.009:break
        k=rng.randrange(16)
    if vs:s.mesh(vs,fs,'in_desk_spines',uv=uv)


def _cabinet(s,rng,width,tag,variant):
    """Four child-height shelf levels with occasional face-out books and stacks."""
    h=1.431
    d=.311
    clear=width-.066
    s.collider((0,0,h/2),(width,d,h))
    box(s,(0,d*.5-.009,h*.5),(width-.04,.018,h-.048),'fawn')
    for ex in (-1,1):
        s.box((ex*(width-.028)*.5,0,h*.5),(.028,d,h),'maple',bevel=.004)
    box(s,(0,.01,.047),(width-.044,d-.046,.094),'brown',.003)
    for j in range(5):
        z=.102+j*.300
        s.box((0,0,z-.012),(width-.035,d-.006,.024),'maple',bevel=.002)
        box(s,(0,-d*.5+.001,z-.012),(width-.047,.005,.016),'fawn',.001)
        if j==4:break
        if (j+variant)%4:
            _shelf_books(s,rng,clear,z,d)
        else:
            aisle=clear*.45
            _shelf_books(s,rng,clear-aisle,z,d,-aisle*.5)
            middle=(clear-aisle)*.5
            if variant%2==0:
                for ex in (-1,1):
                    with s.group((middle+ex*.105,-.073,z+.116),rot=(pi*.5-.11,0,0)):
                        _hardback(s,(variant+j+ex)%8)
                box(s,(middle,-.131,z+.009),(aisle-.024,.016,.018),'brown')
            else:
                for k in range(5):
                    with s.group((middle+rng.uniform(-.006,.006),-.015,z+.024*k),rz=pi*.5+rng.uniform(-.036,.036)):
                        _hardback(s,(j+k+variant)%8)
    box(s,(0,-.007,1.365),(width-.055,.275,.124),'fawn',.003)
    _plaque(s,tag,(0,-.159,1.365),.32)
    s.box((0,0,h+.014),(width+.016,d+.021,.028),'oak',bevel=.004)


def _chair(s,rng):
    desks.stool(s,.369,wood=True,variant=rng.randrange(15))
    for ex in (-1,1):
        _rail(s,(ex*.106,-.098,.27),(ex*.106,-.174,.695),(.026,.024),_st('wood'))
        rod(s,(ex*.106,-.19,.633),(ex*.106,-.159,.633),.0045,'bracket',n=7,detail=1)
    with s.group((0,-.153,.616),rot=(.17,0,0)):
        s.box((0,0,0),(.319,.022,.139),'maple',bevel=.009)
        s.collider((0,0,0),(.318,.032,.146))


def _banklamp(s,key):
    """An independently switched banker lamp with a curved green enamel shade."""
    with s.actor('desk_lamp_'+key,'toggle',(0,0,0),mode='light',on=True,label='阅读台灯'):
        profile(s,(0,0,0),[(.091,0),(.094,.006),(.093,.012),(.073,.026),
                             (.034,.034),(.021,.042),(.015,.066)],'brass',n=20)
        rod(s,(0,0,.056),(0,0,.318),.009,'gilt',n=12)
        for z in (.073,.277,.296):
            rod(s,(0,0,z),(0,0,z+.007),.016,'gilt',n=12)
        tube(s,[(-.121,-.048,.323),(-.121,-.012,.29),(-.113,.009,.276),
                (0,.009,.263),(.113,.009,.276),(.121,-.012,.29),
                (.121,-.048,.323)],.0046,'gilt',n=7)
        for sign in (-1,1):
            rod(s,(sign*.107,-.048,.323),(sign*.127,-.048,.323),.01,'gilt')
        verts,inside,faces=[],[],[]
        for i in range(13):
            a=pi*i/12
            for sign in (-1,1):
                verts.append((sign*.113,-.062-.063*cos(a),.304+.065*sin(a)))
                inside.append((sign*.112,-.062-.060*cos(a),.304+.061*sin(a)))
            if i:
                j=2*i
                faces.append((j-2,j-1,j+1,j))
        s.mesh(verts,faces,_st('jade'),smooth=True)
        s.mesh(inside,[q[::-1] for q in faces],_st('cream'),smooth=True)
        for k in (0,1):
            vs=[(verts[j][0],-.062,.304) for j in [k]]+verts[k::2]
            fs=[(0,i+1,i) if k else (0,i,i+1) for i in range(1,13)]
            s.mesh(vs,fs,_st('jade'))
        s.rod((-.095,-.064,.305),(.095,-.064,.305),.014,_st('bulb'),n=12)
        rod(s,(.078,-.017,.296),(.078,-.017,.178),.001,'gilt',n=5,detail=1)
        ball(s,(.078,-.017,.177),.005,'gilt',n=8)
        s.collider((0,0,.021),(.159,.159,.042))
        s.collider((0,-.059,.332),(.23,.124,.076))


def _library_table(s,rng,key):
    _worktable(s,1.852,.897,.678)
    with s.group((0,0,.678),rz=(pi if key%2 else 0)):
        _banklamp(s,str(key))
    for ex in (-1,1):
        for sign in (-1,1):
            x=ex*.469
            with s.group((x+rng.uniform(-.034,.034),sign*rng.uniform(.536,.599),0),
                         rz=(pi if sign>0 else 0)+rng.uniform(-.102,.102)):
                _chair(s,rng)
            with s.group((x,sign*.229,.678),rz=(pi if sign>0 else 0)):
                if ex==1 and sign==-1:
                    _borrow(s,str(key),(1,4,0,2)[key],(.05,-.008,0),rz=-.1)
                elif ex==-1 and sign==-1:
                    with s.group((-.067,.018,0),rz=.08):
                        desks._spread(s,(key+1)%3)
                    with s.group((.19,0,0),rz=-.091):desks._pencil(s,'ochre')
                elif sign==1 and ex==1:
                    for j in range(3):
                        with s.group((0,0,.024*j),rz=-.104+j*.083):_hardback(s,(j+key*2)%8)
                    s.collider((0,0,.036),(.169,.223,.072))
                elif key%2:
                    with s.group((-.071,0,0),rz=.04):_hardback(s,(key+4)%8)
                else:
                    with s.group((0,.087,0)):
                        desks._pouch(s,'denim','lemon')
    tube(s,[(0,.05,.684),(-.196,.067,.681),(-.742,.053,.681),
            (-.925,.046,.681),(-.932,.043,.661),(-.918,.04,.608),
            (-.889,.21,.54),(-.89,.405,.495),(-.89,.408,.082),
            (-.877,.408,.026),(-.806,.374,.022)],.0026,'iron',n=6,detail=1)
    box(s,(-.806,.374,.006),(.085,.079,.012),'bracket',.002,detail=1)
    box(s,(-.806,.374,.019),(.031,.024,.019),'knob',.002,detail=1)


def _cart(s,rng,x,y):
    with s.actor('desk_bookcart','slide',(x,y,0),delta=[0,-.45,0],label='推回借阅书车'):
        with s.group(rz=pi/2):
            w=.98
            for ex in (-1,1):
                for ey in (-1,1):
                    a=ex*.457;b=ey*.152
                    rod(s,(a-.018,b,.056),(a+.018,b,.056),.056,'knob',n=14)
                    rod(s,(a-.021,b,.056),(a+.021,b,.056),.025,'silver',n=10)
                    box(s,(a,b,.102),(.026,.034,.091),'silver',.003)
                tube(s,[(a,-.152,.132),(a,-.152,.94),(a,-.127,.977),
                        (a,.127,.977),(a,.152,.94),(a,.152,.132)],.016,'turquoise',n=8)
                box(s,(a,0,.549),(.023,.305,.776),'turquoise',.004)
            for j in range(3):
                z=.156+j*.318
                box(s,(0,0,z),(.962,.36,.027),'lightblue',.003)
                box(s,(0,-.173,z+.021),(.964,.013,.056),'turquoise',.002)
                box(s,(0,.159,z+.062),(.946,.016,.136),'turquoise',.002)
                if j<2:
                    _shelf_books(s,rng,w-.116,z+.014,.311)
                else:
                    for i in range(4):
                        with s.group(((i-1.5)*.21,-.034,z+.13),rot=(pi*.5-.311,0,0)):
                            _hardback(s,(i+3)%8)
            _plaque(s,1,(0,-.182,.784),.302)
            s.collider((0,0,.55),(.978,.367,1.052))


def _pouf(s,r,c):
    profile(s,(0,0,0),[(r*.84,.012),(r*.93,.016),(r,.071),(r,.216),
                         (r*.991,.244),(r*.962,.25),(r*.99,.26),(r*.98,.291),
                         (r*.88,.32),(r*.69,.33),(r*.31,.327),(.011,.323)],m(c),n=24)
    s.torus((0,0,.25),r*.981,.004,m('whitecloth'),n=24,m=5)
    s.collider((0,0,.16),(1.79*r,1.79*r,.32))


def _corner(s,d):
    # Low group reading area with a turned rug, book stand and circular seats.
    x,y=1.97,d-1.302
    s.rod((x,y,.001),(x,y,.009),1.133,_st('rug'),n=54)
    for r,c in ((1.019,'lightblue'),(1.049,'whitecloth'),(.71,'lightblue')):
        s.torus((x,y,.009),r,.004,m(c),n=48,m=5)
    for j,(dx,dy,color) in enumerate(((-.71,.228,'blush'),(.03,.756,'lemon'),
                                       (.738,.183,'lightblue'),(.076,-.768,'turquoise'))):
        with s.group((x+dx,y+dy,.008),rz=j*.3):_pouf(s,.286,color)
    with s.group((x,y,.009)):
        s.rod((0,0,0),(0,0,.036),.222,'oak',n=20)
        s.rod((0,0,.028),(0,0,.333),.095,'maple',r2=.069,n=20)
        s.rod((0,0,.331),(0,0,.369),.331,'maple',n=30)
        s.collider((0,0,.185),(.502,.502,.37))
        _borrow(s,'story',3,(.101,-.012,.369),rz=.165)
        with s.group((-.126,.03,.369),rz=-.22):_hardback(s,7)
    with s.group((x,d-.057,1.881)):
        _plaque(s,0,(0,0,.466),1.22)
        for j in range(3):
            _frame(s,((j-1)*.803,0,-.127),.619,(2,7,11)[j])
    with s.group((.567,d-.444,0)):
        rod(s,(0,0,0),(0,0,.046),.18,'gilt',n=24)
        rod(s,(0,0,.036),(0,0,1.538),.016,'brown',n=12)
        profile(s,(0,0,1.304),[(.249,0),(.25,.009),(.151,.307),(.143,.307),(.239,.014)],_st('cream'),n=30,closed=False)
        ball(s,(0,0,1.351),(.091,.091,.108),'warmwhite',n=12)
        s.collider((0,0,.785),(.306,.306,1.57))


def reading(s,room):
    _palette(s)
    d=room['d']
    rng=seed(room,'reading')
    for i in range(6):
        x=1.033+i*1.003
        with s.group((x,.209,0),rz=pi):
            _cabinet(s,rng,.979,(2,4,2,3,5,4)[i],i)
    for i in range(3):
        with s.group((4.122+i*.997,d-.202,0)):
            _cabinet(s,rng,.973,(3,5,2)[i],7+i)
    for i in range(3):
        with s.group((1.594+i*1.99,.062,2.096),rz=pi):
            _frame(s,(0,0,0),1.095,(10,4,8)[i])
    for i in range(2):
        with s.group((4.16+i*1.84,d-.192,1.46)):
            potted(s,(0,0,0),.79,i+3)
    with s.group((5.137,d-.044,2.143)):
        _plaque(s,1,(0,0,0),1.23)
    for j,y in enumerate((2.114,4.267)):
        for i,x in enumerate((1.737,4.856)):
            with s.group((x,y,0)):
                _library_table(s,rng,2*j+i)
    _corner(s,d)
    _cart(s,rng,5.932,d-1.418)
