"""Paired school desks, stools, books and bags. All coordinates in metres.

The photographed summer lesson informs the steel joinery and worn laminate.
The ordinary classroom arrangement and sizes are estimates. See desks/notes.md.
"""
from math import atan2, cos, sin, pi, tau
from random import Random


def _m(key):
    return 'in_desk_' + key


def palette(s):
    for key, color, rough, metal in [
        ('paint', '#c2bfb0', .49, .10), ('shade', '#aaa696', .55, .12),
        ('trim', '#848074', .48, .21), ('ply', '#a97243', .51, 0),
        ('sleeve', '#cecabb', .46, .13), ('lock', '#665f51', .42, .46),
        ('blueband', '#4875bb', .38, .07),
        ('core', '#dab278', .47, 0), ('beech', '#864325', .45, 0),
        ('rubber', '#393c3a', .79, 0), ('ink', '#242933', .72, 0),
        ('pages', '#ece7d6', .83, 0), ('edges', '#bfb7a1', .87, 0),
        ('tape', '#d7ded9', .66, 0), ('graphite', '#46494d', .49, .12),
        ('rose', '#cc6a72', .71, 0), ('denim', '#42638e', .78, 0),
        ('jade', '#62a799', .75, 0), ('sky', '#86bacb', .79, 0),
        ('purple', '#81709e', .74, 0), ('red', '#ad3f43', .75, 0),
        ('ochre', '#e7a048', .6, 0), ('navy', '#243556', .77, 0),
        ('peach', '#ebaa9e', .71, 0), ('lemon', '#efd182', .59, 0),
    ]:
        s.mat(_m(key), color, rough=rough, metal=metal)
        if any(key in palette for palette in _PACKS):
            s.mat(_m('fabric_'+key),color,rough=.84,tex='textures/desk/canvas.jpg')
    s.mat(_m('print'), '#e7e5de', rough=.75, tex='textures/desk/readers.jpg')
    for key,tint in [('lacquer','#f2ded3'),('blond','#fff9f1'),('oldseat','#b57e69')]:
        s.mat(_m(key), tint, rough=.41, clearcoat=.092, ior=1.39,
              tex='textures/desk/varnish.jpg', normal='textures/desk/touch.jpg',
              roughMap='textures/desk/sheen.jpg')


def _grade(room):
    if room.get('grade'):
        n = str(room['grade'])[0]
    else:
        n = room.get('name', '?')[:1]
    if n and n in '一二三四五六':
        return 1 + '一二三四五六'.index(n)
    if n and n in '123456':
        return int(n)
    return min(6, max(1, room.get('floor', 2)*2))


def layout(room):
    """Yield (row, pair, x, y, desk height, seat height), front to back."""
    w, d = room['w'], room['d']
    # 600 x 400 per pupil. Model 8 to 5 by grade; local variation by row.
    grade = _grade(room)
    nominal = (8, 7, 7, 6, 6, 5)[grade-1]
    ncols = 3 if w >= 6.03 else 2 if w >= 4.35 else 1
    nrows = max(1, min(7, 1+int((d-3.35)/.852)))
    xmin, xmax = .47 + .60, w - .91 - .60
    spacing = min(2.11, (xmax-xmin)/max(1, ncols-1))
    first = (xmin+xmax-spacing*(ncols-1))*.5
    pitch = min(1.01, (d-3.35)/max(1, nrows-1))
    rng = Random('desk/grid/' + str(room['id']))
    for row in range(nrows):
        for col in range(ncols):
            x = first + col*spacing + rng.uniform(-.012, .012)
            y = d - 2.005 - row*pitch + rng.uniform(-.012, .012)
            if row == 0 and room.get('activity') and col < ncols-1:
                y += .45
            size = nominal + (1 if row == 0 and col == 0 and nominal <= 7 else
                              -1 if row >= nrows-2 and col == ncols-1 else 0)
            yield row, col, x, y, round(.79-.03*size, 3), round(.46-.02*size, 3)


def _slab(s, w, d, h, thickness, variant, *, seat=False, hit=False, wood=False, blue=False, tone=None):
    # Lower plywood core and bevel under a continuous UV-mapped lacquer cap.
    rim = .0035
    s.box((0,0,h-(thickness+rim)*.5), (w-.001,d-.001,thickness-rim),
          _m('beech' if wood else 'ply'), bevel=.0022, hit=hit)
    a, b = w*.5, d*.5
    corner = .006 if seat else .0038
    loop = [(-a+corner,-b),(a-corner,-b),(a,-b+corner),(a,b-corner),
            (a-corner,b),(-a+corner,b),(-a,b-corner),(-a,-b+corner)]
    verts = [(0,0,h)]
    for z, inset in [(h,.0015),(h-.001,0),(h-rim,0)]:
        verts.extend((x*(1-inset/a), y*(1-inset/b), z) for x,y in loop)
    faces = []
    for i in range(1,9):
        j = i%8+1
        faces.extend(((0,i,j),(i,i+8,j+8,j),(i+8,i+16,j+16,j+8)))
    # Capped top variants reuse the same three swatches at different UV scales.
    swatch=0 if wood else (variant%3 if tone is None else tone)
    u0, v0 = .5, 1 - (swatch+.5)/3
    if seat:
        u0 = .165 + .165*((variant//3)%5)
    sx = (-1 if variant%2 else 1) / 1.205
    sy = (-1 if variant%4 >= 2 else 1) / 1.205
    uv = [(u0+x*sx,v0+y*sy) for x,y,z in verts]
    s.mesh(verts, faces, _m('blond' if blue else ('oldseat' if wood else 'lacquer')), uv=uv)


def _trestle(s, side, x, top, depth, small=False):
    """Flared stamped steel cheeks on a square post, like the work10 desks."""
    q=.61 if small else 1.
    a=depth*.5
    z=top-.231*q
    # The thin plate flares smoothly toward the folded steel book bin.
    stations=((0.,a*.85),(.014,a*.67),(.034,a*.52),(.061,a*.43),
              (.103,a*.35),(.231,.039*q))
    thick=.018*q
    vs=[]
    for drop,w in stations:
        for dx,dy in [(-thick*.5,-w),(thick*.5,-w),(thick*.5,w),(-thick*.5,w)]:
            vs.append((x+dx,dy,top-drop*q))
    fs=[(0,1,2,3),tuple(len(vs)-i for i in range(1,5))]
    for row in range(0,len(vs)-4,4):
        for j in range(4):
            k=row+j;m=row+(j+1)%4
            fs.append((k,k+4,m+4,m))
    s.mesh(vs,fs,_m('paint'))
    # Dark sockets, two retaining bolts and a raised pressed rib.
    ribx=x+side*thick*.5
    s.box((ribx,0,top-.122*q),(.007*q,.042*q,.205*q),_m('sleeve'),bevel=.002)
    centers=[(.028+i*.030)*q for i in range(7)]
    holes=[];faces=[]
    for i,drop in enumerate(centers):
        u=ribx+side*.0037*q
        if i in (3,6):
            s.rod((u,0,top-drop),(u+side*.004*q,0,top-drop),.008*q,_m('lock'),n=6,detail=1)
        r=(.007 if i in (3,6) else .0052)*q
        start=len(holes)
        for j in range(8):
            t=j*tau/8*side
            holes.append((u,r*cos(t),top-drop+r*sin(t)))
        faces.append(tuple(range(start,start+8)))
    s.mesh(holes,faces,_m('graphite'))
    leg=.033*(.74 if small else 1.)
    s.box((x,0,z*.5+.012),(leg,leg,z-.014),_m('paint'),bevel=.0019)
    s.box((x,0,.006+leg*.5),(leg,depth-.021,leg),_m('paint'),bevel=.002)
    for sign in (-1,1):
        s.box((x,sign*(a-.011),leg*.5+.003), (leg+.005,.022,leg+.006),
              _m('rubber'),bevel=.0025)


def table(s, h=.64, variant=1, *, adjustable=False, blue=False, tone=None):
    """A 1.20 x .40 two-seat steel desk. Shelf opening faces local -Y."""
    if blue:
        # Soft blue edge binding around the lighter laminate (new1, new4).
        _slab(s,1.178,.378,h,.027,variant,blue=True,tone=2)
        for side in (-1,1):
            s.box((0,side*.194,h-.0135),(1.197,.012,.027),_m('blueband'),bevel=.004)
            s.box((side*.594,0,h-.0135),(.012,.38,.027),_m('blueband'),bevel=.003)
    else:
        _slab(s,1.2,.4,h,.023 if adjustable else .027,variant,tone=tone)
    s.collider((0,0,h-.0135), (1.20,.4,.027))
    for side in (() if blue else (-1,1)):
        for level in (.010,.020):
            s.box((0,side*.1996,h-level),(1.192,.00045,.0014),_m('core'),detail=1)
            s.box((side*.5996,0,h-level),(.00045,.393,.0014),_m('core'),detail=1)
    # Folded sheet book bin and rolled front edge.
    drop = .099 if h < .61 else .118
    base = h - drop
    s.box((0,.005,base+.003), (1.116,.326,.006), _m('shade'), bevel=.0018)
    s.box((0,-.157,base+.006), (1.117,.012,.015), _m('paint'), bevel=.0025)
    under=h-(.023 if adjustable else .027)
    s.box((0,.166,(under+base)*.5), (1.128,.01,under-base), _m('paint'),bevel=.0015)
    if not adjustable:
        s.box((0,.154,.116), (1.114,.022,.023), _m('shade'), bevel=.0015)
        s.box((0,.154,.1282), (.744,.016,.0016), _m('trim'), detail=1)
    s.collider((0,.003,base+.006), (1.115,.33,.013))
    for end in (-1,1):
        x = end*.561
        s.collider((x,0,(h-.021)*.5), (.031,.363,h-.021))
        s.box((x,.001,(under+base)*.5), (.009,.337,under-base), _m('paint'), bevel=.0015)
        if adjustable:
            _trestle(s,end,x,base+.002,.361)
            s.rod((x+end*.004,0,h-.047),(x+end*.009,0,h-.047),.0063,_m('lock'),n=8,detail=1)
            for sign in (-1,1):
                s.rod((x,sign*.142,h),(x,sign*.142,h+.0004),.0042,_m('trim'),n=8,detail=1)
            continue
        s.box((x,0,.108), (.023,.328,.023), _m('shade'),bevel=.001)
        for sign in (-1,1):
            y = sign*.164
            s.box((x,y,(h-.020)*.5), (.029,.029,h-.034), _m('paint'), bevel=.0018)
            s.box((x,y,.009), (.032,.032,.018), _m('rubber'), bevel=.002)
            s.rod((x+end*.014,y,h-.048), (x+end*.016,y,h-.048),
                  .0043,'steel',n=8,detail=1)
    s.box((0,.005,(base+under)*.5), (.005,.32,under-base),_m('shade'),bevel=.001)


def stool(s, h=.36, wood=False, *, variant=1, collision=True, dynamic=False, adjustable=False):
    """Four slightly splayed legs and staggered stretchers as in the classroom photos."""
    edge = .287 if wood else .296
    thick = .021 if wood else .017
    _slab(s,edge,edge-.017,h,thick,variant,seat=True,wood=wood,hit=dynamic)
    if collision and not dynamic:
        s.collider((0,0,h*.5), (edge,edge-.017,h))
    if adjustable and not wood and not dynamic:
        for end in (-1,1):
            _trestle(s,end,.114*end,h-thick,.257,True)
        s.box((0,0,h*.45),(.228,.019,.019),_m('shade'),bevel=.001)
        return
    frame = _m('beech' if wood else 'paint')
    leg = .028 if wood else .018
    foot = 0 if wood else .012
    span = h-thick-foot*.5
    rise = .008 if wood else .025
    angle = atan2(rise,span)
    # After the two small rotations, the lowest and highest corners touch
    # the floor or foot cap and the underside of the seat respectively.
    length = (span-leg*sin(angle)*(1+cos(angle)))/cos(angle)**2
    for ex in (-1,1):
        for ey in (-1,1):
            x = ex*(.103 + rise*.5)
            y = ey*(.096 + rise*.5)
            s.box((x,y,span*.5+foot*.5), (leg,leg,length),
                  frame,rot=(ey*angle,-ex*angle,0),bevel=.0014, hit=dynamic)
            if foot:
                s.box((ex*(.103+rise),ey*(.096+rise),foot*.5),
                      (leg+.003,leg+.003,foot),_m('rubber'),bevel=.0015,hit=dynamic)
            elif not dynamic:
                s.rod((ex*.103,ey*.096,h), (ex*.103,ey*.096,h+.0006),
                      .0038,_m('trim'),n=8,detail=1)
    for i in (-1,1):
        s.box((0,i*(.096+rise*.65),h*.33), (.206+rise*1.3,leg*.88,leg),frame,bevel=.001)
        s.box((i*(.103+rise*.76),0,h*.245), (leg*.88,.192+rise*1.52,leg),frame,bevel=.001)
        s.box((0,i*.096,h-thick-.011), (.206,leg,.022), frame, bevel=.001,detail=1)
        s.box((i*.103,0,h-thick-.011), (leg,.19,.022), frame, bevel=.001,detail=1)


def _texcoords(cell, u, v):
    # The 2k atlas is 4 x 3, with a two-pixel inset to prevent page bleed.
    return ((512*(cell%4)+2+508*u)/2048, 1-(682*(cell//4)+2+678*(1-v))/2048)


_BOOK_COLORS = ('lemon', 'sky', 'navy', 'ochre', 'jade', 'peach')
_TITLES = ('语文课本', '数学课本', '科学课本', '英语课本', '作业本', '田字格练习本')


def _closed(s, cell, *, dynamic=False, shelf=False):
    w, d, t = (.153,.208,.007) if cell >= 4 else (.174,.232,.013)
    a, b = w*.5, d*.5
    color = _m(_BOOK_COLORS[cell])
    s.box((0,0,t*.5), (w-.002,d-.002,t-.001), _m('pages'),bevel=.00065)
    s.box((0,0,.00032), (w,d,.00064),color,bevel=.00024)
    s.box((-a+.001,0,t*.5), (.0025,d,t), color, bevel=.0008)
    if dynamic:
        s.collider((0,0,t*.5), (w,d,t))
    if not shelf:
        s.box((0,0,t-.00031), (w,d,.0006), color,bevel=.00018)
        uv = [_texcoords(cell,u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))]
        s.mesh([(-a,-b,t+.00005),(a,-b,t+.00005),(a,b,t+.00005),(-a,b,t+.00005)],
               [(0,1,2,3)], _m('print'), uv=uv)
        s.box((a-.00085,0,t*.44),(.0005,d-.003,.00045),_m('edges'),detail=1)
    else:
        s.box((0,0,t-.00036), (w,d,.00072), color,bevel=.00021)
    return t


def _spread(s, index):
    # Raised text block, with a low gutter and relaxed outer corners.
    profile = [(0,.0045),(.008,.009),(.024,.0128),(.055,.0135),(.118,.010),(.169,.007)]
    b = .113
    material = _m(('peach','sky','navy')[index])
    s.box((0,0,.0006), (.343,.229,.0012),material,bevel=.00045)
    for side in (-1,1):
        cell = 6 + 2*index + int(side > 0)
        points = profile if side==1 else [(-x,z) for x,z in reversed(profile)]
        top, uv, faces, edge, outline = [], [], [], [], []
        for i,(x,z) in enumerate(points):
            top.extend(((x,-b,z),(x,b,z)))
            u = x/.169+(1 if side == -1 else 0)
            uv.extend((_texcoords(cell,u,0),_texcoords(cell,u,1)))
            edge.extend(((x,-b,.001),(x,-b,z),(x,b,.001),(x,b,z)))
            if i > 0:
                k = 2*i
                faces.append((k-2,k,k+1,k-1))
                j = 4*i
                outline.extend(((j-4,j,j+1,j-3),(j-2,j-1,j+3,j+2)))
        k = len(edge)
        outline.append((0,1,3,2) if side<0 else (k-4,k-2,k-1,k-3))
        s.mesh(top,faces,_m('print'),uv=uv,smooth=True)
        s.mesh(edge,outline,_m('pages'))
        s.box((side*.1691,0,.004), (.0004,.224,.0005), _m('edges'),detail=1)


def _pencil(s, color):
    # Hexagonal painted shaft, carved cedar, graphite, ferrule and eraser.
    s.rod((0,-.068,.0039),(0,.066,.0039),.004,_m(color),n=6)
    s.rod((0,-.080,.0039),(0,-.068,.0039),.00125,_m('core'),r2=.004,n=6)
    s.rod((0,-.0835,.0039),(0,-.080,.0039),.00016,_m('graphite'),r2=.00125,n=8)
    s.rod((0,.066,.0039),(0,.076,.0039),.0042,'alum',n=8)
    s.rod((0,.076,.0039),(0,.082,.0039),.0037,_m('rose'),n=8)


def _soft(s, p, stations, color, n=12, exponent=.5):
    """Rounded rectangular sections in ascending Z, for tapered fabric gussets."""
    ox, oy, oz = p
    vs, fs = [], []
    for j, (z,a,b) in enumerate(stations):
        for i in range(n):
            c = cos(tau*i/n)
            t = sin(tau*i/n)
            vs.append((ox+a*abs(c)**exponent*(1 if c>=0 else -1),
                       oy+b*abs(t)**exponent*(1 if t>=0 else -1),oz+z))
            if j:
                k, l = j*n+i, j*n+(i+1)%n
                fs.append((k-n,l-n,l,k))
    for i in range(1,n-1):
        fs.append((0,i+1,i))
        k = len(vs)-n
        fs.append((k,k+i,k+i+1))
    uv = [((x+.47*z)/.063,(y-.84*z)/.063) for x,y,z in vs]
    s.mesh(vs,fs,_m('fabric_'+color),uv=uv,smooth=True)


def _pouch(s, main, accent, *, dynamic=False):
    _soft(s,(0,0,0),[(0,.081,.023),(.004,.093,.032),(.022,.097,.034),
                      (.04,.091,.026),(.045,.086,.018),(.047,.081,.010)],
          main,n=32,exponent=.46)
    if dynamic:
        s.collider((0,0,.0235),(.187,.061,.047))
    # The zipper follows the rounded shoulders.
    path=[(-.095,0,.019),(-.091,0,.038),(-.081,0,.047),(.081,0,.047),
          (.091,0,.038),(.095,0,.019)]
    s.path(path,.003,_m(accent),n=6)
    s.rod((-.082,0,.049),(.082,0,.049),.0014,_m('tape'),n=6,detail=1)
    s.box((.058,0,.051), (.012,.007,.004),'alum',bevel=.001)
    s.box((.07,-.002,.053),(.019,.006,.0016),_m('trim'),rz=-.17,bevel=.0005)
    s.box((-.003,-.033,.021),(.058,.0028,.014),_m(accent),bevel=.0014)
    s.box((-.004,-.0346,.021),(.031,.0007,.0027),_m('pages'),detail=1)
    def edge(u):
        return abs(u)**.46*(1 if u>=0 else -1)
    seam=[(.0948*edge(cos(tau*j/32)),.0331*edge(sin(tau*j/32)),.009)
          for j in range(32)]
    s.path(seam,.00091,_m(accent),closed=True,n=5,detail=1)
    s.path([(-.093,-.011,.018),(-.106,-.007,.02),(-.106,.007,.02),
            (-.093,.011,.018)],.0023,_m(accent),n=6,detail=1)


_PACKS = [('denim','navy','sky'), ('purple','rose','peach'), ('navy','red','pages'),
          ('jade','navy','lemon'), ('ink','denim','sky'), ('rose','purple','peach')]


def _pack(s, colors):
    main, contrast, trim = colors
    _soft(s,(0,0,0),[(0,.097,.058),(.014,.114,.068),(.085,.121,.071),
                      (.218,.118,.069),(.281,.105,.061),(.308,.078,.046),
                      (.317,.042,.029)],main,n=16,exponent=.53)
    _soft(s,(0,-.076,.024),[(0,.075,.013),(.013,.093,.026),(.087,.092,.027),
                             (.112,.074,.017)],contrast,n=12)
    s.collider((0,-.008,.145),(.222,.171,.29))
    # Main compartment and lower pocket zippers.
    s.path([(-.114,-.022,.113),(-.112,-.022,.22),(-.101,-.021,.277),
            (-.083,-.017,.299),(-.047,-.015,.316),(.047,-.015,.316),
            (.083,-.017,.299),(.101,-.021,.277),(.112,-.022,.22),(.114,-.022,.113)],
            .004,_m(contrast),n=6)
    s.path([(-.085,-.088,.085),(-.079,-.094,.116),(-.061,-.094,.126),
            (.061,-.094,.126),(.079,-.094,.116),(.085,-.088,.085)],.0028,_m(trim),n=6)
    s.box((.043,-.098,.115),(.008,.007,.023),'alum',bevel=.002,detail=1)
    s.box((0,-.1025,.070),(.114,.0037,.013),_m(trim),bevel=.0018)
    s.box((0,-.070,.200),(.070,.005,.025),_m(contrast),bevel=.0025)
    s.box((0,-.073,.200),(.045,.002,.006),_m(trim),bevel=.001)
    s.path([(-.040,.016,.306),(-.033,.019,.344),(-.021,.02,.353),
            (.021,.02,.353),(.033,.019,.344),(.040,.016,.306)],.007,_m(contrast),n=6)
    for sign in (-1,1):
        # Flat webbing loops behind the pack, from the seam to the base.
        x = sign*.056
        stations = [(x,.049,.289),(x,.084,.260),(x+.011*sign,.109,.18),
                    (x+.017*sign,.104,.104),(x+.025*sign,.056,.045)]
        verts = [(u+dx,v,z) for u,v,z in stations for dx in (-.017,.017)]
        strip = [(j,j+1,j+3,j+2) for j in range(0,8,2)]
        s.mesh(verts,strip+[q[::-1] for q in strip],_m(contrast),detail=1)
        s.box((x+.017*sign,.103,.102),(.039,.012,.016),_m('ink'),bevel=.002,detail=1)
        s.box((sign*.112,-.008,.105),(.018,.063,.099),_m(contrast),bevel=.008)
        s.box((sign*.114,-.008,.151),(.018,.064,.008),_m(trim),bevel=.002)


def _flask(s, colors):
    shell, lid, strap = (_m(v) for v in colors)
    s.rod((0,0,0),(0,0,.012),.0365,lid,n=14)
    s.rod((0,0,.011),(0,0,.148),.035,shell,n=16)
    s.rod((0,0,.148),(0,0,.154),.035,'alum',n=16)
    s.rod((0,0,.154),(0,0,.183),.036,lid,r2=.033,n=14)
    s.rod((0,0,.183),(0,0,.188),.033,strap,r2=.03,n=14)
    s.box((0,-.034,.165),(.022,.007,.024),strap,bevel=.003)
    s.path([(.032,0,.148),(.053,0,.14),(.06,0,.109),
            (.051,0,.073),(.045,0,.112),(.032,0,.148)],.0026,strap,n=6)
    s.collider((0,0,.094),(.067,.067,.188))


def _geometry_kit(s, color):
    """School ruler with centimetre graduations."""
    s.box((0,0,.0013),(.169,.027,.0026),_m(color),bevel=.0007)
    for j in range(16):
        x=-.075+j*.01
        s.box((x,.009,.0028),(.0008,.009 if j%5==0 else .005,.0005),
              _m('ink'),detail=1)


def _workplace(s, rng, grade, active, *, clear=False, class_id='', styling=None):
    """One 60 cm place setting, in desk-top coordinates."""
    colors = rng.choice(_PACKS)
    mode = rng.random()
    if active:
        # Put both grabbable objects on the corridor side of the entrance desk.
        subject = 0 if grade < 3 else 1
        with s.actor('desk_book','prop',(-.052,-.025,.008),rz=.056,
                     label=_TITLES[subject],mass=.295,friction=.57,restitution=.055):
            with s.group((0,0,-.0065)):
                _closed(s,subject,dynamic=True)
        with s.actor('desk_case','prop',(.164,-.022,.025),rz=1.435,
                     label='拉链笔袋',mass=.142,friction=.65,restitution=.09):
            with s.group((0,0,-.0235)):
                _pouch(s,colors[0],colors[2],dynamic=True)
        return

    # Draw the same desk-by-desk sequence even when textbooks are put away.
    # The active book, case, stools and all tables keep their original poses.
    if styling is None:styling=Random('desk/accessories/'+str(mode))
    if mode>.89:
        if rng.random()<.52:
            x=rng.uniform(-.18,.18)
            if clear:return
            with s.group((x,.127,0),rz=.34):
                _flask(s,colors)
        return
    if mode>.75:
        with s.group((rng.uniform(-.091,.124),rng.uniform(-.061,.099),0),
                     rz=rng.uniform(-.64,.43)):
            if clear:return
            _pouch(s,colors[2],colors[0])
            s.collider((0,0,.0235),(.186,.061,.047))
        return
    opened = mode < .33
    if opened:
        index = rng.choice((0,0,1,2) if grade<=2 else (1,1,2))
        with s.group((rng.uniform(-.074,-.053),rng.uniform(-.048,-.012),0),
                     rz=rng.uniform(-.155,.169)):
            if not clear:
                _spread(s,index)
                s.collider((0,0,.004),(.34,.226,.008))
    else:
        cx = rng.uniform(-.135,.012)
        cy = rng.uniform(-.043,.021)
        stack = rng.choice((1,1,1,1,2,2,3))
        base = 0
        for book in range(stack):
            cell = (rng.randrange(4) if book+1 < stack else
                    rng.choice((0,0,1,2,4,5,5) if grade<3 else (0,1,2,3,4,4)))
            with s.group((cx+rng.uniform(-.008,.008),cy+rng.uniform(-.006,.006),base),
                         rz=rng.uniform(-.217,.217)):
                if not clear:
                    if class_id=='203' and book==stack-1 and styling.random()<.65:cell=3
                    base += _closed(s,cell)
        if not clear:s.collider((cx,cy,base*.5),(.164,.219,base))
    extra = rng.random()
    if extra < .205:
        with s.group((styling.uniform(.190,.216),rng.uniform(-.057,.061),0),
                     rz=pi*.5+rng.uniform(-.302,.304)):
            if clear:return
            _pouch(s,colors[0],colors[2])
            s.collider((0,0,.0235),(.186,.061,.047))
    elif extra < .365:
        with s.group((styling.uniform(.186,.222),rng.uniform(.092,.139),0),rz=rng.uniform(-.7,.62)):
            if clear or styling.random()<.34:return
            _flask(s,colors)
    elif extra < .545:
        with s.group((styling.uniform(.185,.221),styling.uniform(-.071,.045),0),rz=pi*.5+rng.uniform(-.24,.26)):
            if clear:return
            _geometry_kit(s,'sky')
    elif extra < .877:
        with s.group((styling.uniform(.187,.217),styling.uniform(-.095,.005),0),rz=rng.uniform(-.38,.24)):
            color=rng.choice(('ochre','jade','rose','denim'))
            if not clear:_pencil(s,color)
    if extra > .545 and rng.random() < .28 and not clear:
        s.box((.179,.121,.007),(.046,.024,.014),_m('pages'),rz=.07,bevel=.003)
        s.box((.175,.121,.007),(.031,.025,.0146),_m('denim'),rz=.07,bevel=.001)


def _folded_bag(s,main):
    """A folded cloth bag between the two inverted seats, as in work3."""
    _soft(s,(0,0,0),[(.001,.088,.122),(.006,.100,.128),(.022,.096,.131),
                      (.028,.081,.116)],main,n=12)
    _soft(s,(.005,.015,.021),[(0,.077,.094),(.012,.086,.104),(.026,.081,.097),
                              (.029,.066,.08)],main,n=12)
    for sign in (-1,1):
        x=.043*sign
        s.path([(x,-.101,.017),(x*1.26,-.131,.022),(x*1.09,-.149,.022),
                (0,-.161,.025)],.005,_m('navy'),n=6)
    s.box((.023,.073,.051),(.046,.021,.002),_m('sky'),rz=.08,bevel=.0008,detail=1)
    s.collider((0,0,.025),(.192,.253,.050))


def _practice(s,room,rng,places):
    """One class has cleared the floor, leaving all 18 desks against the sides.

    The two side rows and inverted stools are from work3. The storage order
    and table count are fitted to the classroom dimensions.
    """
    w,d=room['w'],room['d']
    count=len(places)//2
    for i,(_,_,_,_,h,seat) in enumerate(places):
        right=i>=count
        index=i%count
        x=(w-.875 if right else .865)+rng.uniform(-.025,.025)
        y=d*.5+(index-(count-1)/2)*.508 + (-.047 if right else .052)
        # The open shelf of the first accessible table faces the front door.
        with s.group((x,y,0),rz=(pi if right else 0)+rng.uniform(-.011,.011),
                     name='practice_desk_'+str(i)):
            table(s,h,rng.randrange(12),adjustable=True)
            if i in (1,3,13,14):
                with s.group((0,-.012,h),rz=.042*(i%4-2)):
                    _folded_bag(s,'denim' if i%3 else 'navy')
            for side in (-1,1):
                u=.30*side
                if right and index==count-1 and side==1:
                    with s.group((u,0,h)):
                        _workplace(s,rng,3,True)
                    # The last seat is still upright, with the books in reach.
                    center=seat*.62
                    with s.actor('desk_stool','prop',(u,-.368,center+.001),rz=.08,
                                 label='钢架方凳',mass=2.18,friction=.69,restitution=.036):
                        with s.group((0,0,-center)):
                            stool(s,seat,False,variant=rng.randrange(15),dynamic=True)
                    continue
                turn=rng.uniform(-.115,.115)
                with s.group((u,rng.uniform(-.013,.013),h+seat),rot=(pi,0,turn)):
                    stool(s,seat,wood=(i+side)%5==0 or i in (2,11,15),variant=rng.randrange(15),
                          collision=False,adjustable=True)
                s.collider((u,0,h+seat*.5),(.29,.274,seat),rz=turn)
            if i%4==0:
                with s.group((-.287,-.022,0),rz=.04):
                    _pack(s,rng.choice(_PACKS))


# Three observed tones. The precise distribution by class is estimated.
_TINTS = {'102':(1,1,0,1,2),'103':(1,0,0,1,2),'104':(0,2,2,0,1),
       '106':(0,0,1,0,2),'108':(2,0,0,2,0),'202':(2,2,2,0),
       '203':(2,2,1,0,2),'204':(1,1,0,1,2),'206':(2,0,2,0,2),
       '208':(2,1,2,2,1)}


def populate(s,room):
    """Furnish one ordinary classroom. Leave both doors and the central aisles clear."""
    palette(s)
    rng = Random('desk/life/' + str(room['id']))
    grade = _grade(room)
    places = list(layout(room))
    # Hardware varies in the evidence. Younger classes get the adjustable
    # trestles here; this assignment and the room numbers are conjectural.
    adjustable=grade<=3
    blue=room['id']=='207'
    if room['id']=='107' and len(places)==18:
        _practice(s,room,rng,places)
        return
    last_col = max(item[1] for item in places)
    last_row = places[-1][0]
    activity = bool(room.get('activity'))
    for row, col, x, y, h, seat in places:
        style=Random('desk/finish/%s/%s/%s'%(room['id'],row,col))
        tone=style.choice(_TINTS.get(room['id'],(0,1,2)))
        moved = activity and row==0 and col<last_col
        theta = 0 if moved else rng.uniform(-.012,.012)
        with s.group((x,y,0),rz=theta,name=f'desk_{row}_{col}'):
            table(s,h,variant=rng.randrange(12),adjustable=adjustable,blue=blue,tone=tone)
            empty_pair=(activity and (row,col) in ((1,0),(1,1),(2,0))) or (
                         row>0 and not activity and style.random()<.116)
            for side in (-1,1):
                active = row==0 and col==last_col and side==1
                # In the summer activity room the empty stools near the window
                # are inverted on their desks, as in lesson1 and lesson2.
                stored = activity and row>=last_row-1 and col==0
                if not (moved or stored):
                    with s.group((side*.30,0,h)):
                        clear=empty_pair or style.random()<(.23 if activity else .117)
                        _workplace(s,rng,grade,active,clear=clear,class_id=room['id'],styling=style)
                if not stored and rng.random() < .41:
                    origin = h-(.099 if h<.61 else .118)+.006
                    with s.group((side*rng.uniform(.17,.39),-.032,origin),
                                 rz=pi*.5+rng.uniform(-.12,.12)):
                        _closed(s,rng.randrange(6),shelf=True)
                variant = rng.randrange(15)
                wood = rng.random()<.155
                cx = side*.30 + rng.uniform(-.028,.028)
                rot = rng.uniform(-.145,.145)
                if stored:
                    with s.group((cx,0,h+seat),rot=(pi,0,rot)):
                        stool(s,seat,wood,variant=variant,collision=False,adjustable=adjustable)
                    s.collider((cx,0,h+seat*.5),(.277,.265,seat),rz=rot)
                    continue
                if active:
                    center = seat*.62
                    with s.actor('desk_stool','prop',(cx,-.366,center+.001),rz=rot,
                                 label='钢架方凳',mass=2.18,friction=.69,restitution=.036):
                        with s.group((0,0,-center)):
                            stool(s,seat,False,variant=variant,dynamic=True)
                    continue
                bag = rng.random()<(.12 if activity else .285)
                back = rng.uniform(.33,.368) if bag else rng.uniform(.247,.373)
                with s.group((cx,-back,0),rz=rot):
                    stool(s,seat,wood,variant=variant,adjustable=adjustable)
                if bag:
                    angle=rng.uniform(-.18,.18)+(pi if style.random()<.31 else 0)
                    with s.group((side*style.uniform(.296,.38),style.uniform(-.042,.002),0),rz=angle):
                        _pack(s,rng.choice(_PACKS))
