"""Fixtures in the music/dance and audiovisual rooms.

The dance-room reference is the third photograph in the 17 July 2024
DXSYB article. Local +X points to the corridor, +Y to the front wall.
The reverse angle and the multimedia seating layout are reconstructions.
All printed matter is original. There is no recorded sound or score.
"""
from math import pi, floor, cos, sin, exp, atan2
from random import Random


def _m(name):
    return 'in_arts_' + name


def _print(s, name, emit=0):
    return s.mat(_m(name), '#ffffff', rough=.66, emit=emit,
                 tex=f'textures/arts/{name}.jpg')


def _palette(s, studio):
    table = [
        ('ink', '#1b2024', .44, .08), ('grille', '#303439', .56, .09),
        ('black', '#121416', .27, .05), ('ecru', '#eceae0', .34, .05),
        ('liner', '#afa99a', .48, .08), ('walnut', '#6a3925', .3, .04),
        ('rim', '#a56538', .32, .04), ('felt', '#70202a', .82, 0),
        ('green', '#20473f', .8, 0), ('pin', '#cdab72', .27, .72),
    ]
    if studio:
        table += [
            ('key', '#fbf6e4', .22, .02), ('ebony', '#15161a', .19, .02),
            ('blue', '#2388b9', .35, .02), ('lid', '#3b9fca', .32, .02),
            ('blue_lip', '#196489', .45, .02), ('lime', '#4e962b', .39, .04),
            ('sea', '#188f83', .36, .04), ('sky', '#3067aa', .36, .04),
            ('red', '#c03e30', .36, .04), ('sun', '#e6a828', .36, .04),
            ('case', '#2b1c18', .2, .02), ('piping', '#854638', .36, .02),
            ('mirror', '#e6f0f0', .035, 1.0), ('bench', '#553029', .45, 0),
            ('smoke', '#7b888c', .43, .11), ('bass', '#b55831', .45, .08),
        ]
    else:
        table += [('veneer', '#914f34', .42, .07), ('trim', '#533426', .39, .03),
                  ('fabric_piping', '#66252c', .84, .0), ('housing', '#d8d8d0', .46, .07),
                  ('lens', '#313f52', .15, .35), ('dome', '#26292f', .61, .12)]
        for n, col in enumerate(('#9a3341', '#97343c', '#a43742')):
            s.mat(_m('velvet' + str(n)), col, rough=.88, scale=.078, tex='textures/arts/weave.jpg')
        s.mat(_m('beam'), '#eef8ff', rough=.1, emit=3.2)
    for name, col, rough, metal in table:
        if name=='case':
            s.mat(_m(name),'#d5dadc',rough=.237,clearcoat=.26,
                  tex='textures/arts/walnut.jpg',normal='textures/arts/lacquer_n.jpg',
                  scale=(1.272,.723))
        elif name=='bench':
            s.mat(_m(name),'#ffffff',rough=.447,tex='textures/arts/hide.jpg',
                  normal='textures/arts/hide_n.jpg',scale=.22)
        elif name=='green':
            s.mat(_m(name),'#ffffff',rough=.768,tex='textures/arts/chalk.jpg',scale=1.675)
        elif name=='veneer':
            s.mat(_m(name),'#e1e2df',rough=.39,clearcoat=.127,
                  tex='textures/rooms/red_veneer.jpg',scale=(.631,1.204))
        else:
            s.mat(_m(name), col, rough=rough, metal=metal)


def _framed(s, p, w, h, name, rz=0):
    with s.group(p, rz=rz):
        s.box((0, 0, 0), (w, .024, h), 'alum', bevel=.003)
        s.box((0, -.0132, 0), (w-.022, .0026, h-.022), 'paper', bevel=.0007)
        s.panel((0, -.0154, 0), w-.044, h-.044, _print(s, name))


def _book(s):
    """Blank stave workbook with lifted inner edges and bent paper leaves."""
    cover=_m('sea')
    with s.group((0,-.483,.942),rot=(-.171,0,0)):
        s.box((0,.004,.114),(.374,.005,.229),cover,bevel=.002)
        for side in (-1,1):
            s.box((side*.091,.0007,.114),(.181,.006,.226),'paper',bevel=.002)
            points=[];faces=[];uv=[]
            for j in range(17):
                u=j/16
                v=u if side==1 else 1-u
                bend=.011*sin(v*pi)**.7+.003*sin(2*pi*v)
                for top in range(2):
                    points.append((side*(.001+.18*v),-.0035-bend,.002+.224*top))
                    uv.append((u,top))
                if j:
                    a=2*j-2
                    faces.append((a,a+2,a+3,a+1))
            s.mesh(points,faces,_print(s,'workbook'),uv=uv,smooth=True)
            s.path([(side*.163,-.018,0),(side*.163,-.018,.037),
                    (side*.158,-.016,.045),(side*.157,-.014,.044)],
                   .0015,_m('pin'),n=6)


def _quilt(s):
    """A shallow crowned seat, with pressed buttons and stitched edge piping."""
    s.collider((0,0,.168),(.677,.331,.062))
    s.box((0,0,.154),(.682,.329,.04),_m('bench'),bevel=.018)
    nx,ny=66,34
    verts=[];faces=[];uv=[]
    for j in range(ny+1):
        y=.164*(2*j/ny-1)
        for i in range(nx+1):
            x=.341*(2*i/nx-1)
            xi=min(2,max(-2,round(x/.126)))
            dx=x-xi*.126
            dy=abs(y)-.067
            dist=(dx*dx+dy*dy)**.5
            ripple=.00125*cos(8*atan2(dy,dx)+29*dist)*exp(-dist/.031)
            crease=.013*exp(-(dist/.022)**2)+.002*exp(-(dist/.047)**2)
            edge=min(.341-abs(x),.164-abs(y))
            lift=.2-.032*exp(-edge/.008)
            fillet=.018*max(0,1-(.164-abs(y))/.024)**3
            px=x*(1-fillet/.341)
            py=y*(1-.054*max(0,1-(.341-abs(x))/.023)**3)
            verts.append((px,py,lift-crease+ripple))
            uv.append((px/.22,py/.22))
            if i and j:
                a=j*(nx+1)+i
                faces.append((a-nx-2,a-nx-1,a,a-1))
    s.mesh(verts,faces,_m('bench'),uv=uv,smooth=True)
    way=[]
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(8):
            theta=(j+k/7)*pi/2
            way.append((a*.324+.017*cos(theta),b*.147+.017*sin(theta),.164))
    s.path(way,.0023,_m('piping'),n=6,closed=True)
    for j in range(-2,3):
        for sy in (-.067,.067):
            s.ball((.126*j,sy,.189),(.0078,.0078,.0038),_m('piping'),n=10)


def _keyboard(s):
    # A0 and B0, seven complete octaves C1...B7, then C8.
    # 23.5 mm spacing gives a total visible width of 1.222 m.
    pitch = .0235
    for i in range(52):
        x = (i+.5) * pitch
        s.box((x, .0785, -.0095), (pitch-.0009, .157, .019), _m('key'), bevel=.0012)
        # Black keys sit a little off-centre in the gaps between white keys.
        shift = {0: -.0016, 1: .0016, 3: -.0021, 4: 0, 5: .0021}.get((i-2) % 7)
        if i == 0:
            shift = 0
        if shift is not None and i < 51:
            s.box((x+.5*pitch+shift, .1105, .007), (.0128, .091, .014),
                  _m('ebony'), bevel=.0018)


def _piano(s, x):
    """Upright facing the floor from the rear wall, with pedals and an open music rest."""
    dark = _m('case')
    with s.group((x, .093, 0), rz=pi, name='arts_upright'):
        s.box((0, -.193, .626), (1.43, .357, 1.14), dark, bevel=.011, hit=True)
        s.box((0, -.398, .383), (1.315, .065, .514), _m('walnut'), bevel=.005)
        s.box((0, -.436, .396), (1.29, .011, .465), dark, bevel=.003)
        s.box((0, -.245, .103), (1.45, .416, .098), dark, bevel=.012)
        s.box((0, -.332, .681), (1.462, .588, .082), dark, bevel=.012)
        s.collider((0, -.503, .702), (1.462, .256, .117))
        s.box((0, -.62, .68), (1.428, .017, .013), _m('walnut'), bevel=.003)
        s.box((0, -.526, .724), (1.248, .16, .009), _m('ink'))
        s.box((0, -.444, .748), (1.24, .011, .022), _m('felt'))
        with s.actor('arts_piano', 'piano', (-.611, -.6025, .7475), label='钢琴键盘',
                     width=1.222, depth=.157, pitch=.0235):
            _keyboard(s)
        for side in (-1, 1):
            sx = side * .676
            s.box((sx, -.304, .109), (.098, .597, .093), dark, bevel=.014)
            for yy in (-.083, -.546):
                s.rod((sx-.025, yy, .038), (sx+.025, yy, .038), .038, _m('pin'), n=20)
                s.rod((sx-.028, yy, .038), (sx+.028, yy, .038), .016, _m('ink'), detail=1)
            s.box((sx, -.544, .387), (.071, .079, .498), dark, bevel=.009)
            s.box((sx, -.544, .179), (.086, .101, .024), _m('pin'), bevel=.003)
            s.box((sx, -.54, .604), (.102, .137, .075), dark, bevel=.017)
            s.box((sx, -.487, .75), (.119, .269, .086), dark, bevel=.015)
            s.box((sx, -.363, .973), (.105, .116, .426), dark, bevel=.01)
            s.collider((sx, -.537, .324), (.102, .137, .64))
            for z in (.816, 1.151):
                s.rod((sx, -.42, z), (sx, -.427, z), .005, _m('pin'), detail=1)
        # Fixed open fallboard. The interactive top lid has its own clear hinge sweep.
        s.box((0, -.397, .998), (1.237, .052, .39), dark, bevel=.008)
        s.box((0, -.43, .836), (1.218, .02, .151), dark, bevel=.005)
        s.panel((0, -.441, .82), .141, .0217, _print(s, 'plate'))
        s.rod((-.613, -.443, .778), (.613, -.443, .778), .0048, _m('pin'), n=10)
        s.box((0, -.447, 1.041), (.746, .018, .207), dark,
              rot=(-.168, 0, 0), bevel=.006)
        s.box((0, -.468, .929), (.8, .097, .022), dark, bevel=.006)
        s.rod((-.371, -.513, .942), (.371, -.513, .942), .005, _m('pin'))
        for side in (-1, 1):
            s.rod((side*.372, -.484, .93), (side*.372, -.428, .849),
                  .004, _m('pin'), detail=1)
        _book(s)
        for xk in (-.081, 0, .081):
            s.box((xk, -.455, .09), (.046, .008, .056), _m('ink'), bevel=.004)
            s.rod((xk, -.46, .09), (xk, -.555, .075), .011, 'brass', r2=.013)
            s.ball((xk, -.564, .073), (.021, .046, .01), 'brass', n=14)
        s.box((0, -.21, 1.198), (1.45, .433, .014), dark, bevel=.004)
        s.box((0, -.25, 1.2075), (1.325, .29, .005), _m('black'))
        for i in range(35):
            xk = (i-17)*.036
            s.rod((xk, -.384, 1.211), (xk+.021, -.117, 1.211), .0018, _m('pin'), n=6, detail=1)
        with s.actor('arts_lid', 'hinge', (0, -.015, 1.23), axis=[1, 0, 0],
                     angle=-.54, label='钢琴顶盖'):
            s.box((0, -.216, 0), (1.487, .46, .034), dark, bevel=.008, hit=True)
            s.rod((-.692, 0, -.004), (.692, 0, -.004), .006, _m('pin'))
            s.box((0, -.443, -.013), (.135, .026, .012), _m('pin'), bevel=.003)
    with s.actor('arts_bench', 'prop', (x, 1.103, .327), mass=7.3, friction=.69,
                 restitution=.07, label='钢琴凳'):
        s.box((0, 0, .104), (.687, .334, .073), dark, bevel=.011, hit=True)
        _quilt(s)
        for sx in (-.305, .305):
            for sy in (-.125, .125):
                s.box((sx, sy, -.127), (.041, .041, .392), dark, bevel=.005, hit=True)
                s.box((sx, sy, -.32), (.044, .044, .012), 'rubber', bevel=.002)
                s.box((sx, sy, -.299), (.043, .043, .014), 'brass', bevel=.002, detail=1)


def _barre(s, y0, y1):
    """White portable ballet barre, cast disc feet, telescopic legs and collars."""
    x = .458
    z = .958
    with s.actor('arts_barre','slide',(x,y0,z),delta=[0,0,-.181],label='调节把杆高度'):
        length=y1-y0
        s.rod((0,0,0),(0,length,0),.027,'maple',n=24)
        s.collider((0,length/2,0),(.055,length,.055))
        for y in (0,length):
            s.ball((0,y,0),(.027,.009,.027),'maple',n=16)
        for y in (.31,length-.31):
            s.rod((0,y,-.317),(0,y,-.012),.019,'chrome',n=16)
            s.rod((0,y,-.057),(0,y,-.016),.024,_m('ecru'),n=16)
            s.rod((0,y-.042,0),(0,y+.042,0),.033,_m('ecru'),n=16)
            for sign in (-1,1):
                s.rod((.029,y+sign*.028,0),(.036,y+sign*.028,0),.005,'steel',n=6)
            for i in range(7):
                h=-.222+.024*i
                s.rod((.017,y,h),(.0196,y,h),.0034,_m('ink'),n=8,detail=1)
            s.collider((0,y,-.035),(.038,.038,.067))
    for y in (y0+.31, y1-.31):
        s.rod((x, y, .002), (x, y, .009), .187, 'rubber', n=28)
        s.rod((x, y, .009), (x, y, .023), .196, _m('ecru'), r2=.177, n=32)
        s.rod((x, y, .023), (x, y, .057), .177, _m('ecru'), r2=.038, n=32)
        s.rod((x, y, .055), (x, y, .65), .027, _m('ecru'), n=16)
        s.rod((x, y, .635), (x, y, .702), .032, _m('ink'), n=16)
        s.torus((x,y,.705),.026,.004,'chrome',n=18,m=6)
        s.rod((x,y,.058),(x,y,.109),.033,_m('ecru'),n=16)
        for j in range(5):
            a=2*pi*j/5
            s.rod((x+.054,y+.018*sin(a),.67+.018*cos(a)),
                  (x+.072,y+.018*sin(a),.67+.018*cos(a)),.008,_m('ink'),n=8,detail=1)
        s.rod((x, y, .67), (x+.058, y, .67), .007, 'chrome', n=8)
        s.rod((x+.049, y, .67), (x+.068, y, .67), .021, _m('ink'), n=8)
        s.collider((x,y,.351),(.056,.056,.702))


def _tub(s, y, lid=False):
    """Nestable blue bins on either side of the barre, one openable."""
    x=.42
    s.box((x, y, .018), (.325, .425, .035), _m('blue'), bevel=.015)
    s.collider((x, y, .146), (.368, .472, .29))
    for sign in (-1, 1):
        s.box((x+sign*.169, y, .156), (.012, .449, .284), _m('blue'),
              rot=(0, sign*.089, 0), bevel=.005)
        s.box((x, y+sign*.218, .156), (.349, .011, .284), _m('blue'),
              rot=(-sign*.089, 0, 0), bevel=.005)
        s.box((x+sign*.185, y, .284), (.016, .47, .022), _m('blue_lip'), bevel=.006)
        s.box((x, y+sign*.233, .284), (.378, .019, .022), _m('blue_lip'), bevel=.006)
        s.box((x, y+sign*.237, .258), (.135, .02, .026), _m('blue_lip'), bevel=.008)
        for a in (-.193, .193):
            s.box((x+sign*.175, y+a, .162), (.015, .015, .24), _m('lid'),
                  rot=(0, sign*.089, 0), bevel=.004, detail=1)
    def cover():
        s.box((.184, 0, 0), (.398, .496, .026), _m('lid'), bevel=.009, hit=lid)
        s.box((.184, 0, .014), (.34, .436, .01), _m('blue'), bevel=.005)
        for a in (-1, 1):
            s.box((.184+a*.178, 0, .017), (.012, .456, .01), _m('lid'), bevel=.004)
            s.box((.184, a*.227, .017), (.366, .011, .01), _m('lid'), bevel=.004)
    if lid:
        with s.actor('arts_tub', 'hinge', (x-.184, y, .311), axis=[0, 1, 0],
                     angle=-1.45, label='收纳箱盖'):
            cover()
        for i, col in enumerate(('red', 'sun', 'sky')):
            s.box((x, y, .075+i*.066), (.292, .36, .062), _m(col), rz=i*.044,
                  bevel=.018)
    else:
        with s.group((x-.184, y, .311)):
            cover()


def _cube(s, x, y, key, movable=False, rz=0):
    """Box stool with contrast ply edges and matt coloured faces."""
    mount = s.actor('arts_stool', 'prop', (x,y,.184), rz=rz, mass=2.35,
                    friction=.57, restitution=.11, label='彩色方凳') if movable else s.group((x,y,.183),rz=rz)
    with mount:
        s.box((0,0,0), (.345,.345,.351), _m(key), bevel=.009)
        s.collider((0,0,0), (.352,.352,.364))
        for side in (-1,1):
            s.box((side*.17,0,0),(.012,.35,.358), _m('ecru'), bevel=.004)
            s.box((side*.177,0,0),(.003,.33,.329), _m(key), bevel=.001)
            for sy in (-1,1):
                s.box((side*.165,sy*.173,0),(.018,.009,.357), _m('ecru'),bevel=.003)
                for sz in (-1,1):
                    s.rod((side*.177,sy*.146,sz*.143),(side*.18,sy*.146,sz*.143),
                          .0035,'alum',n=8,detail=1)
            s.box((0,0,side*.175),(.347,.347,.008), _m('ecru'),bevel=.003)
            s.box((0,0,side*.181),(.319,.319,.003), _m(key),bevel=.001)


def _board(s, p, width, height, rz=0):
    with s.group(p, rz=rz):
        # The smaller side panels remain visible next to the pull-down screen.
        s.box((0, .026, 0), (width, .046, height), _m('rim'), bevel=.006)
        s.box((0, .004, 0), (width-.038, .019, height-.035), 'alum', bevel=.003)
        w = width-.078
        h = height-.077
        with s.actor('arts_board','board',(0,-.011,0),label='绿板',width=w,height=h):
            s.box((0,.006,0), (w,.012,h), _m('green'), bevel=.002)
        for side in (-1,1):
            s.box((side*w*.245,-.015,0),(.023,.012,h+.011), _m('rim'), bevel=.002)
            s.box((side*w*.245,-.021,0),(.009,.004,h+.009), _m('pin'), bevel=.001)
        z = -.5*height+.013
        s.box((0,-.037,z),(w,.104,.017),'alum',bevel=.003)
        s.box((0,-.089,z+.008),(w,.008,.025),'alum',bevel=.002)
        for i, length in enumerate((.076,.041,.059,.067,.036)):
            x = .275*w+.078*i
            s.rod((x,-.037,z+.014),(x+length,-.045-i%2*.012,z+.014),.005,'paper',detail=1)
        s.box((-.21*w,-.041,z+.014),(.125,.053,.011),'rubber',bevel=.002)
        s.box((-.21*w,-.041,z+.032),(.132,.058,.028),'maple',bevel=.005)


def _ac(s,x,z):
    with s.group((x,.15,z),rz=pi):
        s.box((0,.006,0),(1.03,.245,.31),_m('ecru'),bevel=.041)
        s.box((0,-.104,.038),(1.019,.079,.212),_m('ecru'),bevel=.032)
        s.box((0,-.116,-.091),(.915,.022,.067),_m('ink'),bevel=.009)
        for i in range(18):
            xx=(i-8.5)*.048
            s.box((xx,-.131,-.089),(.003,.026,.049),_m('smoke'),rz=.185,detail=1)
        with s.actor('arts_vent','hinge',(0,-.129,-.063),axis=[1,0,0],
                     angle=.97,label='空调导风板'):
            s.box((0,-.027,-.014),(.894,.059,.009),_m('ecru'),
                  rot=(.5,0,0),bevel=.003)
        s.box((.338,-.145,.0),(.094,.007,.032),_m('liner'),bevel=.003)
        s.box((.353,-.15,.0),(.013,.004,.006),_m('sea'),bevel=.001)
        s.path([(.46,.058,.01),(.59,.058,.0),(.643,.055,-.057),(.667,.049,-.115),
                (.667,.047,-.166),(.667,.12,-.175)],.029,_m('ecru'))
        s.box((.409,.099,-.617),(.085,.044,.085),_m('ecru'),bevel=.004)
        s.box((.413,.071,-.617),(.04,.037,.038),_m('liner'),bevel=.005)
        s.path([(.463,.041,-.123),(.476,.041,-.39),(.472,.038,-.583),
                (.453,.038,-.672),(.413,.057,-.683),(.413,.057,-.624)],.005,_m('liner'))


def _gaps(a,b,openings,clearance=.17):
    for item in sorted(openings):
        c, span = item[:2]
        start,end=c-span/2-clearance,c+span/2+clearance
        if a<min(b,start):
            yield a,min(b,start)
        a=max(a,end)
    if a<b:
        yield a,b


def _rolling_mirror(s, w, limit):
    """Two framed leaves stored beside the exterior wall, clear of both aisles."""
    # The castors roll along X, between the last storage bin and the first chairs.
    # At rest the mirror faces the studio, leaving the long view to the orchestra.
    with s.actor('arts_mirror','slide',(.586,limit-.362,1.145),
                 delta=[min(2.58,w*.455-.586),0,0],duration=2.12,label='推拉练功镜'):
        with s.group((0,0,-1.145)):
            s.box((-.014,0,1.145),(.058,2.184,1.962),'oak',bevel=.009)
            s.collider((0,0,1.145),(.102,2.218,2.015))
            for sign in (-1,1):
                yy=sign*.54
                # Fail-safe plywood backing and the recessed reflective face.
                s.box((-.049,yy,1.145),(.016,1.037,1.907),'maple',bevel=.004)
                s.box((.019,yy,1.145),(.015,1.071,1.951),_m('ink'),bevel=.004)
                s.box((.031,yy,1.145),(.012,1.059,1.944),_m('mirror'),bevel=.002)
                s.box((0,sign*1.086,1.139),(.102,.048,2.029),'alum',bevel=.006)
                s.box((.053,sign*1.086,1.139),(.008,.021,2.018),_m('rim'),bevel=.003)
                s.box((-.008,0,1.145+sign*.992),(.106,2.186,.047),'alum',bevel=.005)
                # Side handles can be reached while standing clear of the wheels.
                s.path([(0,sign*1.108,.94),(0,sign*1.169,.961),
                        (0,sign*1.169,1.201),(0,sign*1.108,1.222)],.011,'chrome')
                s.rod((0,sign*1.168,1.008),(0,sign*1.168,1.154),.014,'rubber')
                for z in (.282,2.015):
                    s.rod((.042,sign*1.086,z),(.058,sign*1.086,z),.005,'steel',n=8,detail=1)
                py=sign*.953
                s.box((0,py,.122),(.678,.071,.052),'alum',bevel=.006)
                s.collider((0,py,.074),(.677,.074,.148))
                for side in (-1,1):
                    px=side*.282
                    s.rod((px,py,.062),(px,py,.104),.016,'chrome')
                    s.rod((px,py-.021,.041),(px,py+.021,.041),.041,'rubber',n=16)
                    s.rod((px,py-.025,.041),(px,py+.025,.041),.021,'alum',n=14)
                    for k in (-1,1):
                        s.box((px,py+k*.026,.061),(.024,.006,.072),'steel',bevel=.003)
                    s.box((side*.332,py,.122),(.021,.072,.053),'rubber',bevel=.005)
            s.box((.029,0,1.145),(.023,.014,1.951),'alum',bevel=.003)
            s.box((-.054,0,1.145),(.022,.027,1.951),'alum',bevel=.003)


def _mirrors(s, room):
    # The front wall is outside the published frame. Keep end doors unobstructed.
    w,d = room['w'],room['d']
    for a,b in _gaps(.31,w-.37,room.get('doors_end',[]),.25):
        if b-a < .71:
            continue
        length=b-a
        z=1.27
        n=max(1,round(length/1.09))
        width=length/n
        s.box(((a+b)/2,d-.026,z),(length,.043,2.216),_m('smoke'),bevel=.006)
        for i in range(n):
            x=a+width*(i+.5)
            s.box((x,d-.054,z),(width-.005,.014,2.168),_m('mirror'),bevel=.002)
            for sign in (-1,1):
                s.box((x+sign*(width/2-.024),d-.063,z-1.066),
                      (.026,.007,.021),'alum',bevel=.001,detail=1)
        for h in (.168,2.375):
            s.box(((a+b)/2,d-.056,h),(length+.024,.056,.041),'alum',bevel=.006)


def music(s,room):
    """Music & movement studio. Rear camera view follows lesson3.webp."""
    _palette(s,True)
    w,d,h=room['w'],room['d'],room['h']
    _piano(s,1.07)
    _ac(s,1.014,min(2.735,h-.47))
    span = min(3.82, w-2.62)
    x = max(w*.512,1.88+.5*span)
    _board(s,(x,.054,1.662),span,1.322,pi)
    long=d>12
    if long:
        limit=.574*d
        _ensemble(s,w,d,limit)
        _rolling_mirror(s,w,limit)
        d=limit
        room={**room,'d':d,'doors':[v for v in room['doors'] if v[0]<limit]}
    else:
        _mirrors(s,room)
    # Corridor windows are sometimes curtained. Restrict printed matter to piers.
    openings=room.get('doors',[])+room.get('right_windows',[])
    wallparts=list(_gaps(.22,d-.22,openings,.125))
    slots=[]
    for a,b in sorted(wallparts,key=lambda ab:ab[1]-ab[0],reverse=True):
        if b-a >= .25:
            slots.append(((a+b)/2,min(.47,b-a-.015)))
    if len(slots)==1 and max(b-a for a,b in wallparts)>1.29:
        yy,ww=slots[0]
        slots=[(yy-.32,ww),(yy+.32,ww)]
    for (yy,ww),tag in zip(slots,('listen','rhythm','touch','listen')):
        _framed(s,(w-.018,yy,1.884),ww,ww*2.55,tag,rz=-pi/2)
    # Two short rows of colourful wooden stools, out of the door swing.
    gaps = sorted(_gaps(.32,d-.36,room.get('doors',[]),.42),
                  key=lambda ab:ab[1]-ab[0], reverse=True)
    rng=Random(354)
    if gaps:
        a,b=gaps[0]
        count=min(9,floor((b-a)/.383))
        for i in range(count):
            yy=(a+b)/2+(i-(count-1)/2)*.383
            for j in range(2 if i in (0,1,2,3,count-1) else 1):
                key=('sky','lime','red','sea','lime','sky','sun','red','sea')[(i+2*j)%9]
                _cube(s,w-.414-.392*j,yy,key,movable=(i==1 and j==1),
                      rz=rng.uniform(-.045,.045))
    # Low blue storage bins sit along the exterior wall in the reference.
    left_start=1.68
    count=max(2,min(5,floor((d-5.08)/.524)))
    for i in range(count):
        _tub(s,left_start+i*.524,lid=(i==0))
    _barre(s,left_start+count*.524-.115,d-(2.27 if long else 1.45))
    if long:
        _tub(s,d-1.88)
    else:
        for i in range(2):
            _tub(s,d-1.014+i*.524)


def _seat_support(s,x):
    with s.group((x,0,0)):
        s.box((0,.007,.023),(.083,.38,.043),_m('ink'),bevel=.012)
        s.box((0,-.026,.243),(.062,.113,.425),_m('grille'),bevel=.013,
              rot=(-.092,0,0))
        s.box((0,-.019,.464),(.058,.38,.218),_m('trim'),bevel=.018)
        s.box((0,.002,.583),(.071,.412,.047),_m('veneer'),bevel=.018)
        for sign in (-1,1):
            s.rod((0,.007+.137*sign,.044),(0,.007+.137*sign,.05),.011,
                  'steel',n=6,detail=1)
        s.rod((-.038,-.047,.397),(.038,-.047,.397),.041,_m('ink'),n=16)
        s.box((0,-.168,.496),(.058,.062,.28),_m('trim'),rot=(.187,0,0),bevel=.014)


def _seat(s,span,rng,row,number,key=None,up=False):
    """A fixed sloping shell and a cushion pivoting about the cross member."""
    cloth=_m('velvet'+str(rng.randrange(3)))
    width=span-.079
    theta=.175
    with s.group((0,-.223,.627),rot=(theta,0,0)):
        s.box((0,-.043,0),(width,.04,.535),_m('veneer'),bevel=.019)
        s.box((0,-.013,.015),(width+.002,.025,.511),_m('fabric_piping'),bevel=.011)
        s.box((0,.017,.018),(width-.007,.072,.506),cloth,bevel=.033)
        s.box((0,.046,.183),(width-.024,.039,.139),cloth,bevel=.018)
        s.box((0,.045,-.083),(width-.021,.038,.097),cloth,bevel=.018,detail=1)
        s.box((0,-.064,.179),(.084,.005,.027),_m('pin'),bevel=.002,detail=1)
        u0,u1=(number-1)/10,number/10
        v0,v1=1-row/10,1-(row-1)/10
        s.mesh([(-.032,-.067,.17),(.032,-.067,.17),(.032,-.067,.188),(-.032,-.067,.188)],
               [(0,1,2,3)],_print(s,'seat_ids'),uv=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],detail=1)
        for off in (-.034,.034):
            s.rod((off,-.067,.179),(off,-.068,.179),.0025,_m('ink'),n=8,detail=1)
        s.collider((0,0,.002),(width,.125,.538))
    a=1.302 if up else 0
    pivot=(0,-.047,.397)
    name='arts_flip_'+str(key)
    if key is not None:
        mount=s.actor(name,'hinge',pivot,axis=[1,0,0],angle=1.302,
                      label=f'{row}排{number}座 · 翻起座垫')
    else:
        mount=s.group(pivot,rot=(a,0,0))
    with mount:
        s.box((0,.159,-.037),(width,.41,.031),_m('veneer'),bevel=.014)
        s.box((0,.159,-.017),(width,.404,.017),_m('fabric_piping'),bevel=.008)
        s.box((0,.162,.013),(width-.005,.405,.07),cloth,bevel=.031)
        s.collider((0,.16,-.004),(width,.404,.099))
        for side in (-1,1):
            s.box((side*(width/2-.022),.123,-.059),(.019,.28,.02),_m('ink'),
                  bevel=.004,detail=1)


def _rows(s,room):
    w,d=room['w'],room['d']
    aisle=.97
    pitch=.554
    n=max(2,min(5,floor((w-1.85-aisle)/(2*pitch))))
    if n==3 and w>=6.86:
        n=4
        pitch=(w-1.66-aisle)/(2*n)
    start=4.46 if d>12 else 1.168
    r=max(3,min(10 if d>12 else 7,floor((d-start-2.35)/.987)+1 if d>12 else floor((d-2.65)/.87)))
    ry=min(1.092 if d>12 else .992,(d-start-2.392)/(r-1))
    rng=Random(93219)
    for side in (-1,1):
        edge=min(w/2,w-.942-n*pitch-aisle/2)+side*aisle/2
        for j in range(r):
            y=start+j*ry
            with s.group((edge,y,0)):
                for i in range(n+1):
                    _seat_support(s,side*i*pitch)
                for i in range(n):
                    with s.group((side*(i+.5)*pitch,0,0)):
                        key=f'{side+1}_{j}_{i}' if i==0 or (i==n-1 and j in (0,r-1)) else None
                        raised=key is None and ((j*3+i+side)%8==1)
                        _seat(s,pitch,rng,r-j,n-i if side<0 else n+i+1,key,raised)


def _speaker(s,x,y,z):
    with s.group((x,y,z)):
        s.box((0,.102,0),(.182,.094,.22),_m('ink'),bevel=.015)
        s.box((0,-.014,0),(.295,.232,.498),_m('grille'),bevel=.024,hit=True)
        s.box((0,-.132,0),(.278,.02,.479),_m('ink'),bevel=.009)
        for z,r in ((-.072,.11),(.128,.055)):
            s.rod((0,-.138,z),(0,-.146,z),r,_m('black'),n=24)
            s.rod((0,-.146,z),(0,-.155,z),r*.88,_m('grille'),n=24,r2=r*.74)
            s.torus((0,-.154,z),r*.816,.009,_m('dome'),rot=(pi/2,0,0),n=24,m=6)
            s.ball((0,-.155,z),(r*.365,.018,r*.365),_m('black'),n=16)
        for x in (-.117,.117):
            for z in (-.214,.214):
                s.rod((x,-.141,z),(x,-.146,z),.0048,'steel',n=6,detail=1)
        s.box((0,-.144,-.214),(.075,.006,.017),_m('pin'),bevel=.002)


def _projector(s, x, y, h):
    s.box((x,y,h-.012),(.226,.173,.024),_m('liner'),bevel=.005)
    s.rod((x,y,h-.302),(x,y,h-.014),.028,_m('ecru'),n=16)
    s.rod((x,y,h-.42),(x,y,h-.287),.019,'alum',n=16)
    s.rod((x,y,h-.312),(x,y,h-.284),.031,_m('grille'),n=14)
    s.box((x,y,h-.412),(.278,.214,.026),_m('liner'),bevel=.009)
    s.path([(x+.062,y,h-.016),(x+.057,y-.046,h-.153),(x+.026,y-.056,h-.282),
            (x+.04,y-.177,h-.397),(x+.04,y-.187,h-.477),(x+.04,y-.136,h-.482)],
           .006,_m('ink'))
    with s.actor('arts_projector','toggle',(x,y,h-.489),mode='screen',link='arts_video',
                 label='投影机',on=True):
        s.box((0,0,0),(.397,.261,.138),_m('housing'),bevel=.021,hit=True)
        s.box((0,0,-.04),(.398,.262,.01),_m('liner'),bevel=.004)
        s.box((-.085,.127,0),(.179,.016,.078),_m('ink'),bevel=.008)
        for i in range(16):
            xx=-.16+i*.01
            s.box((xx,.137,0),(.004,.009,.073),_m('housing'),bevel=.001)
        for i in range(9):
            s.box((.198,-.101+i*.012,0),(.004,.006,.058),_m('grille'),bevel=.001)
        s.rod((.089,.121,.0),(.089,.154,0),.059,_m('grille'),n=24)
        s.rod((.089,.152,.0),(.089,.163,0),.051,_m('black'),n=24)
        s.ball((.089,.161,0),(.044,.012,.044),_m('lens'),n=20)
        s.rod((.089,.166,0),(.089,.174,0),.036,_m('beam'),n=24)
        s.box((-.131,-.04,-.07),(.044,.016,.003),_m('beam'),bevel=.001)


def _screen(s,x,d,h,width):
    top=min(h-.503,2.754)
    height=.5625*width
    drop=height+.184
    s.box((x,d-.207,top+.035),(width+.193,.119,.107),_m('ecru'),bevel=.014)
    s.box((x,d-.207,top-.019),(width+.07,.028,.006),_m('black'),bevel=.002)
    for side in (-1,1):
        dx=side*(width/2+.078)
        s.box((x+dx,d-.207,top+.034),(.042,.121,.108),_m('grille'),bevel=.006)
        s.box((x+side*(width/2-.079),d-.093,top+.054),(.054,.207,.031),
              'alum',bevel=.004)
    with s.actor('arts_screen','screenRoll',(x,d-.207,top),length=drop,
                 link='arts_video',label='投影幕布',on=True):
        s.box((0,0,-drop/2),(width+.07,.006,drop),_m('black'),bevel=.002)
        s.box((0,-.004,-drop/2-.042),(width,.003,height),'paper')
        s.panel((0,-.007,-drop/2-.042),width-.016,height-.009,
                _print(s,'water_cycle',emit=.58))
        s.rod((-.5*width-.053,0,-drop),(.5*width+.053,0,-drop),
              .019,_m('ink'),n=16)
        for side in (-1,1):
            s.rod((side*(.5*width+.053),0,-drop),(side*(.5*width+.066),0,-drop),
                  .021,_m('grille'),n=16)


def _lectern(s,x,y):
    with s.group((x,y,0),rz=pi):
        # Steel multimedia console, with microphone, keyboard tray and front lock.
        s.box((0,0,.383),(1.019,.597,.714),_m('housing'),bevel=.018,hit=True)
        s.box((0,.167,.784),(1.019,.25,.087),_m('housing'),bevel=.005)
        for side in (-1,1):
            s.box((side*.445,-.13,.784),(.129,.336,.087),_m('housing'),bevel=.005)
        s.box((0,0,.043),(1.051,.624,.082),_m('grille'),bevel=.014)
        s.box((0,0,.853),(1.147,.703,.056),'oak',bevel=.012,hit=True)
        s.box((0,.299,.945),(1.146,.073,.15),_m('veneer'),bevel=.011)
        for side in (-1,1):
            s.box((side*.523,0,.913),(.086,.677,.092),'oak',bevel=.012)
            s.box((side*.416,.308,.427),(.031,.037,.722),'alum',bevel=.004)
        s.box((0,.303,.435),(.778,.024,.617),_m('veneer'),bevel=.011)
        s.box((0,.323,.426),(.671,.014,.472),_m('trim'),bevel=.004)
        for i in range(22):
            s.box(((i-10.5)*.03,.334,.426),(.025,.015,.47),
                  _m('veneer'),bevel=.003)
        s.box((0,-.306,.427),(.93,.026,.634),_m('liner'),bevel=.011)
        for side in (-1,1):
            s.box((side*.225,-.321,.427),(.441,.012,.62),_m('housing'),bevel=.005)
            s.box((side*.051,-.331,.571),(.045,.013,.102),_m('ink'),bevel=.005)
            for i in range(6):
                s.box((side*.225,-.328,.187+.017*i),(.223,.003,.006),_m('grille'),detail=1)
        with s.actor('arts_tray','slide',(0,-.31,.762),delta=[0,-.269,0],label='键盘托盘'):
            s.box((0,.136,0),(.728,.319,.026),_m('grille'),bevel=.005,hit=True)
            s.box((0,-.034,.023),(.744,.031,.082),_m('housing'),bevel=.006)
            s.box((0,-.056,.025),(.146,.022,.017),_m('grille'),bevel=.007)
            s.box((0,.109,.022),(.444,.15,.021),_m('ink'),bevel=.005)
            for row in range(5):
                for j in range(16):
                    if row==0 and 2<j<9:
                        continue
                    length=.146 if row==0 and j==2 else .02
                    off=.063 if length>.1 else .0
                    s.box(((j-7.5)*.021+off-.041,.057+row*.024,.036),
                          (length,.021,.009),_m('grille'),bevel=.002,detail=1)
        s.box((-.116,.086,.887),(.311,.181,.014),_m('ink'),bevel=.006)
        s.rod((-.116,.108,.888),(-.116,.108,1.083),.028,_m('ink'))
        with s.actor('arts_monitor','toggle',(-.116,.082,1.122),link='arts_video',
                     mode='screen',label='讲台显示器',on=True):
            with s.group(rot=(-.247,0,0)):
                s.box((0,0,0),(.473,.04,.287),_m('grille'),bevel=.011,hit=True)
                s.box((0,-.018,0),(.47,.013,.284),_m('ink'),bevel=.006)
                s.panel((0,-.025,.006),.436,.245,_print(s,'water_cycle',emit=.58))
                for i in range(11):
                    s.box((-.106+i*.021,.021,.104),(.012,.003,.007),
                          _m('ink'),bevel=.001,detail=1)
        s.box((.334,.097,.901),(.133,.157,.04),_m('ink'),bevel=.011)
        s.path([(.332,.137,.92),(.332,.135,1.14),(.327,.12,1.193),
                (.316,.071,1.243),(.291,-.052,1.299),(.282,-.095,1.311)],
               .006,_m('grille'),n=10)
        s.rod((.285,-.075,1.305),(.27,-.136,1.325),.016,_m('ink'),r2=.012)
        s.ball((.272,-.129,1.324),(.018,.037,.017),_m('grille'),rot=(-.32,0,-.18))
        with s.actor('arts_eraser','prop',(.32,-.167,.902),rz=.193,mass=.071,
                     friction=.66,restitution=.19,label='板擦'):
            s.box((0,0,-.011),(.127,.058,.013),_m('felt'),bevel=.004)
            s.box((0,0,.006),(.132,.062,.024),'maple',bevel=.006)
            s.collider((0,0,0),(.132,.062,.036))


def _absorbers(s,w):
    # Slotted timber panelling, interpreted from a school event banner.
    length=w-.94
    s.box((w/2,.029,1.665),(length,.046,1.593),_m('trim'),bevel=.006)
    n=round(length/.047)
    for i in range(n):
        x=w/2+((i+.5)/n-.5)*length
        s.box((x,.061,1.663),(length/n-.006,.021,1.52),
              _m('veneer') if i%11 else _m('rim'),bevel=.002)
    for z in (.902,2.429):
        s.box((w/2,.066,z),(length+.014,.034,.041),_m('trim'),bevel=.005)
    _framed(s,(w/2,.092,1.85),1.88,.226,'quiet',rz=pi)


def media(s,room):
    """AV classroom. The arrangement is illustrative; no verified seating plan."""
    _palette(s,False)
    w,d,h=room['w'],room['d'],room['h']
    a,b=max(_gaps(.261,w-.266,room.get('doors_end',[]),.245),key=lambda ab:ab[1]-ab[0])
    center=(a+b)/2
    span=b-a
    screen=min(3.09,span-.98,1.7778*(h-1.66))
    _board(s,(center,d-.056,1.59),min(4.66,span-.86),1.343)
    _screen(s,center,d,h,screen)
    _projector(s,center+.089,d-3.84,h)
    for side in (-1,1):
        _speaker(s,center+side*min(2.595,.5*span-.19),d-.164,2.161)
    _lectern(s,max(.992,center-.5*screen-.462),d-1.186)
    _rows(s,room)
    _absorbers(s,w)
    if d>12:
        _control(s,w,h)
    gaps=list(_gaps(.273,d-.27,room.get('doors',[])+room.get('right_windows',[])))
    if gaps:
        lo,hi=max(gaps,key=lambda ab:ab[1]-ab[0])
        if hi-lo>1.19:
            _framed(s,(w-.018,.5*(lo+hi),1.76),1.165,.218,'hall',rz=-pi/2)


def _drum(s,x,y,z,r,height):
    with s.group((x,y,z)):
        s.rod((0,0,.008),(0,0,height-.008),r,_m('bass'),n=28)
        for level in (.013,height-.013):
            s.rod((0,0,level-.013),(0,0,level+.013),r+.008,'alum',n=32)
            s.rod((0,0,level-.014),(0,0,level+.014),r-.009,_m('key'),n=32)
        for i in range(8):
            a=i*pi/4
            x,y=(r+.009)*cos(a),(r+.009)*sin(a)
            s.rod((x,y,.013),(x,y,height-.013),.004,'chrome',n=6)
            s.rod((x,y,.148*height),(x,y,.852*height),.008,'alum',n=8,detail=1)
            s.rod((x,y,height-.01),(x,y,height+.003),.006,'alum',n=6,detail=1)


def _music_stand(s,active=False):
    foot=_m('ink')
    for i in range(3):
        a=2*pi*i/3
        x,y=.248*cos(a),.248*sin(a)
        s.rod((0,0,.167),(x,y,.015),.0095,foot,n=9)
        s.ball((x,y,.013),(.016,.016,.013),'rubber',n=8)
        s.rod((0,0,.067),(x*.67,y*.67,.065),.0045,foot,n=6,detail=1)
    s.rod((0,0,.068),(0,0,.613),.016,_m('black'))
    s.rod((0,0,.604),(0,0,.649),.02,_m('grille'))
    s.rod((0,0,.623),(0,0,.949),.011,'chrome')
    s.rod((0,0,.627),(.044,0,.627),.006,foot,n=6)
    s.collider((0,0,.42),(.039,.039,.827))
    pivot=(0,0,.93)
    mount=(s.actor('arts_score_rest','hinge',pivot,axis=[1,0,0],angle=-.45,
                   label='调节谱架角度') if active else s.group(pivot))
    with mount:
        with s.group(rot=(-.443,0,0)):
            s.box((0,-.017,.009),(.442,.012,.289),foot,bevel=.005,hit=True)
            s.box((0,-.048,-.132),(.448,.061,.012),_m('grille'),bevel=.004)
            s.box((0,-.077,-.128),(.448,.008,.022),foot,bevel=.003)
            s.box((0,-.028,.022),(.383,.009,.271),_m('sea'),bevel=.003)
            for a in (-1,1):
                s.box((.093*a,-.034,.012),(.178,.006,.256),'paper',bevel=.002)
                s.box((.146*a,-.041,.13),(.024,.012,.044),_m('smoke'),bevel=.002)
            # Blank ruled manuscript sheets, intentionally without notes.
            for i in range(5):
                for j in range(5):
                    z=-.081+.046*i+.0049*j
                    for a in (-1,1):
                        s.box((.093*a,-.0376,z),(.16,.0008,.00055),_m('smoke'),detail=2)


def _orchestra_chair(s):
    for x in (-.156,.156):
        for side in (-1,1):
            s.rod((1.09*x,.176*side,.012),(x,.14*side,.391),.012,'chrome',n=9)
            s.rod((1.09*x,.176*side,.002),(1.09*x,.176*side,.021),.014,'rubber',n=8)
        s.rod((x,-.133,.354),(x,-.206,.714),.012,'chrome',n=9)
        s.rod((x,-.167,.355),(x,.15,.355),.012,_m('ink'),n=9)
    s.box((0,0,.389),(.395,.366,.061),_m('ink'),bevel=.026)
    s.box((0,-.188,.667),(.395,.043,.177),_m('grille'),bevel=.018,
          rot=(.163,0,0))
    s.collider((0,0,.206),(.384,.35,.412))
    s.collider((0,-.188,.595),(.383,.056,.324),rot=(.163,0,0))


def _instrument_shelf(s,w,d):
    # Waist-high teaching cabinet at the orchestra end, away from the door.
    x=w/2
    with s.group((x,d-.383,0)):
        width=min(4.414,w-2.49)
        s.box((0,0,.044),(width-.088,.504,.087),_m('walnut'),bevel=.007)
        s.box((0,.275,.437),(width,.02,.744),'oak',bevel=.005)
        for z in (.091,.429,.789):
            s.box((0,0,z),(width,.575,.032),'maple',bevel=.006,hit=True)
        for i in range(7):
            s.box(((i/6-.5)*width,0,.438),(.026,.558,.692),'maple',bevel=.003,hit=True)
        for i in range(6):
            xx=(i/6-5/12)*width
            for j in (0,1):
                z=(.111,.449)[j]
                if (j+i)%3==0:
                    _drum(s,xx,0,z,.182,.237)
                else:
                    s.box((xx,.004,z+.077),(width/6-.08,.49,.15),
                          (_m('smoke'),_m('blue'),_m('sea'))[(i+j)%3],bevel=.018)
                    s.box((xx,.004,z+.16),(width/6-.058,.512,.031),
                          _m('ecru'),bevel=.008)
                    s.box((xx,-.244,z+.102),(.132,.008,.039),_m('ink'),bevel=.004)
        for i in range(3):
            _drum(s,-.225+i*.483,-.02,.805,.213-.027*i,.255-.027*i)
        # A pair of mallets can be picked up and moved independently.
        for i in range(2):
            with s.actor('arts_mallet_'+str(i),'prop',(1.643,-.162+.093*i,.834),rz=.102-.2*i,
                         label='鼓槌',mass=.078,friction=.62,restitution=.28):
                s.rod((-.166,0,0),(.133,0,0),.008,'maple')
                s.collider((-.018,0,0),(.294,.016,.016))
                s.ball((.142,0,0),.022,_m('felt'),hit=True,n=12)
                s.rod((-.166,0,0),(-.07,0,0),.009,_m('ink'))
        for i in range(2):
            xx=-1.73+i*.727
            for sign in (-1,1):
                s.box((xx,sign*.059,.826),(.658,.031,.041),'oak',bevel=.005)
            for j in range(13):
                key=('red','sun','lime','sea','sky','blue','bass')[j%7]
                xk=xx+(j-6)*.048
                s.box((xk,0,.861),(.044,.333-.0122*j,.028),_m(key),bevel=.004)
                for sign in (-1,1):
                    s.rod((xk,.059*sign,.874),(xk,.059*sign,.88),.006,'alum',n=8,detail=1)


def _percussion(s,x,y):
    from .common import profile
    for i in range(2):
        with s.group((x+.665*i,y+.14*i,0),rz=i*.36):
            level=.614 if i==0 else 1.04
            for k in range(3):
                a=2*pi*k/3
                xx,yy=.291*cos(a),.291*sin(a)
                s.rod((0,0,.276),(xx,yy,.013),.012,'chrome',n=10)
                s.rod((0,0,.113),(.62*xx,.62*yy,.111),.005,'alum',n=8)
                s.ball((xx,yy,.015),(.023,.023,.015),'rubber',n=10)
                if i==0:
                    s.rod((0,0,.534),(.156*cos(a),.156*sin(a),.616),.009,'chrome',n=8)
            s.rod((0,0,.093),(0,0,.495),.017,'chrome')
            s.rod((0,0,.49),(0,0,level+.044),.01,'chrome')
            s.rod((0,0,.493),(0,0,.523),.023,_m('ink'))
            s.rod((0,0,.508),(.044,0,.508),.006,'chrome')
            s.collider((0,0,level*.5),(.042,.042,level))
            if i==0:
                _drum(s,0,0,.614,.187,.143)
                s.collider((0,0,.688),(.359,.359,.15))
                for k in range(2):
                    with s.group((0,(k-.5)*.099,.77),rz=.38+.19*k):
                        s.rod((-.163,0,0),(.145,0,0),.007,'maple',r2=.003,n=10)
                        s.ball((.149,0,0),(.009,.005,.005),'maple',n=10)
            else:
                # Shallow pressed brass disc and centre bell.
                with s.group((0,0,level),rot=(.135,-.165,0)):
                    profile(s,(0,0,0),[(.001,.032),(.029,.032),(.047,.013),(.084,.009),
                            (.173,-.007),(.236,-.018),(.237,-.015),(.178,-.003),(.084,.013),
                            (.048,.022),(.027,.038),(.001,.039)],'brass',n=40,closed=False)
                    s.rod((0,0,.032),(0,0,.046),.013,_m('felt'))
                    s.rod((0,0,.046),(0,0,.064),.005,'chrome')
                    s.box((0,0,.061),(.038,.006,.008),'chrome',bevel=.002)
                    s.collider((0,0,0),(.431,.431,.036))


def _monitor_desk(s,mid,y):
    with s.group((mid-.017,y-.678,.776)):
        s.box((0,0,.011),(.459,.164,.022),_m('black'),bevel=.005)
        for i in range(6):
            for j in range(21):
                if i==0 and 4<=j<=8 or j in (14,15) and i==2:
                    continue
                long=i==0 and j==3
                xx=-.214+.0207*j+(.052 if long else .0)+(.009 if j>=16 else 0)
                yy=(i-2.5)*.0235
                size=.122 if long else .0185
                s.box((xx,yy,.026),(size,.020,.011),_m('grille'),bevel=.0025,detail=1)
                if i>0:
                    s.box((xx-.003,yy+.003,.0317),(.004,.001,.0004),_m('liner'),detail=2)
        s.path([(0,.079,.011),(-.022,.134,.006),(-.093,.194,.004),
                (-.122,.246,.004),(-.105,.447,.002)],.0025,_m('ink'))
        s.box((.349,.031,.002),(.193,.204,.004),_m('grille'),bevel=.001)
        s.ball((.339,.036,.014),(.036,.059,.021),_m('black'),n=20)
        s.ball((.339,.069,.031),(.005,.014,.006),_m('liner'),n=10)
        s.path([(.339,.088,.019),(.388,.154,.009),(.445,.224,.003),
                (.471,.324,.004),(.434,.425,.007)],.0021,_m('ink'),n=6)
        for xx in (-.312,.294):
            s.path([(xx,.296,.314),(xx,.344,.233),(xx-.041,.401,.048),
                    (xx-.03,.432,.008),(xx+.106,.456,.005)],.004,_m('ink'),n=8)
        # Monitoring headphones lie flat on the operator's left.
        with s.group((-.731,.104,.036),rz=.352):
            pts=[(.107*cos(pi*i/18),.141*sin(pi*i/18),.002) for i in range(19)]
            s.path(pts,.012,_m('black'),n=9)
            s.path(pts[4:15],.016,_m('grille'),n=10)
            for side in (-1,1):
                xx=.088*side
                s.rod((xx,-.019,-.03),(xx,-.019,.022),.047,_m('black'),n=20)
                s.torus((xx,-.019,-.019),.041,.016,_m('ink'),n=20,m=7)
                s.rod((xx,-.019,.021),(xx,-.019,.026),.041,_m('grille'),n=20)
                s.rod((xx,-.019,.026),(xx,-.019,.027),.018,_m('ink'),n=16)
            s.path([(-.124,-.031,-.006),(-.188,-.067,-.021),(-.274,-.066,-.029),
                    (-.31,-.033,-.03),(-.329,.076,-.03),(-.382,.083,-.031),
                    (-.398,-.017,-.03),(-.542,-.028,-.018)],.0027,_m('black'),n=6)


def _ensemble(s,w,d,limit):
    _instrument_shelf(s,w,d)
    _percussion(s,w/2+1.298,d-1.443)
    # Backs of chairs face the open dance floor. Aisles stay clear at the right.
    for j in range(2):
        for i in range(5):
            x=w/2+(i-2)*1.067
            y=limit+1.24+j*1.604+.092*(i-2)**2
            with s.group((x,y,0),rz=(i-2)*.148):
                _orchestra_chair(s)
                with s.group((0,.663,0)):
                    _music_stand(s,j==0 and i==4)
    with s.group((w/2,limit+5.096,0),rz=pi):
        _music_stand(s)
    _framed(s,(w/2-.4,d-.024,1.985),.654,.931,'festival')
    _framed(s,(w/2+.4,d-.024,1.985),.654,.931,'practice')


def _control(s,w,h):
    """A rear glazed booth, long desk, equipment rack and fader bank."""
    end=w-1.61
    y=3.192
    start=.192
    mid=(end+start)/2
    span=end-start
    s.box((mid,y,.547),(span,.102,1.094),_m('trim'),bevel=.006,hit=True)
    s.box((mid,y,(h+2.366)/2),(span,.102,h-2.366),_m('trim'),bevel=.004,hit=True)
    for sign in (-1,1):
        xx=mid+sign*(span/2-.202)
        s.box((xx,y,1.728),(.404,.106,1.286),'oak',bevel=.003,hit=True)
    for i in range(3):
        xx=mid+(i-1)*(span-.81)/3
        s.box((xx,y,1.73),((span-.81)/3,.013,1.289),'glass',hit=True)
    for i in range(4):
        xx=mid+(i-1.5)*(span-.81)/3
        s.box((xx,y,1.73),(.036,.108,1.289),'alum',bevel=.003)
    for z in (1.096,2.351):
        s.box((mid,y,z),(span+.006,.143,.041),'alum',bevel=.004)
    n=round(span/.055)
    for i in range(n):
        x=mid+((i+.5)/n-.5)*span
        for lo,hi in ((.049,1.061),(2.391,h-.048)):
            s.box((x,y+.062,(lo+hi)/2),(span/n-.006,.023,hi-lo),_m('veneer'),bevel=.003)
    s.box((mid,y-.48,.752),(span-.35,.708,.048),'oak',bevel=.01,hit=True)
    for k in (-1,0,1):
        s.box((mid+k*(span/2-.271),y-.466,.364),(.066,.643,.728),'oak',
              bevel=.008,hit=True)
    for i in range(2):
        x=mid-.321+.622*i
        s.rod((x,y-.36,.782),(x,y-.36,1.083),.034,_m('ink'))
        s.box((x,y-.351,.786),(.284,.19,.021),_m('ink'),bevel=.005)
        with s.actor('arts_preview'+str(i),'toggle',(x,y-.39,1.121),mode='screen',
                     label='监看屏',on=True):
            s.box((0,0,0),(.604,.042,.359),_m('black'),bevel=.012,hit=True)
            s.panel((0,-.023,.0),.578,.325,_print(s,'preview' if i==1 else 'water_cycle',emit=.58))
    _monitor_desk(s,mid,y)
    with s.group((mid+1.134,y-.514,.842),rot=(.141,0,0)):
        s.box((0,0,0),(.711,.432,.079),_m('grille'),bevel=.014,hit=True)
        for i in range(14):
            xx=(i-6.5)*.046
            s.box((xx,-.088,.042),(.007,.164,.005),_m('black'))
            s.box((xx,-.084+.069*sin(i*.61),.053),(.022,.036,.023),
                  _m('ecru') if i<12 else _m('felt'),bevel=.004)
            for j in range(4):
                yy=.035+j*.045
                s.rod((xx,yy,.043),(xx,yy,.063),.011,_m('ink') if j<3 else _m('rim'),n=8)
                s.box((xx,yy+.006,.063),(.002,.009,.002),'paper',detail=1)
    with s.group((mid-1.67,y-.469,.776)):
        s.box((0,0,.241),(.523,.573,.482),_m('black'),bevel=.009,hit=True)
        for i in range(5):
            z=.062+.089*i
            s.box((0,-.29,z),(.486,.024,.079),_m('grille'),bevel=.004)
            for x in (-.188,.188):
                s.rod((x,-.294,z),(x,-.326,z),.024,_m('ink'))
            for j in range(10):
                s.box((.018*j-.083,-.303,z),(.011,.005,.009),_m('pin'),detail=1)
    for i in (-1,1):
        with s.group((mid+i*.835,1.819,0),rz=.213*i):
            _orchestra_chair(s)
