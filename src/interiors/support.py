"""Fit-out for the narrow utility bays. Their equipment and plan are inferred."""
from math import pi, sin, cos
from random import Random

from .common import m, box, rod, ball, profile, arc, potted, stack
from . import staff
from .lab import _tex, _mat, _handle

_HALF = pi/2


def _loft(s, rings, mat, n=28, smooth=True):
    """Elliptic horizontal sections given as x-radius, y-radius, z, y-offset."""
    vertices, faces = [], []
    for j, (rx, ry, z, offset) in enumerate(rings):
        for i in range(n):
            a = i*(2*pi/n)
            vertices.append((rx*cos(a), offset+ry*sin(a), z))
            if j:
                v = (j-1)*n+i
                w = (j-1)*n+(i+1)%n
                faces.append((v, w, w+n, v+n))
    s.mesh(vertices, faces, mat, smooth=smooth)


def _tiles(s, length, rows):
    """Glazed wall tile with a soft blue pencil trim."""
    glaze = [_mat(s, 'glaze'+str(k), t, .23, clearcoat=.21) for k, t in enumerate(
             ('e8eee8','e5ebe7','e9ede8','e7ede8','e6ebe4'))]
    blue = _mat(s, 'waterline', '76aabb', .23)
    count = max(1, round(length/.3))
    w = length/count
    rng = Random(count)
    s.box((0, -.005, .1*rows), (length, .01, .2*rows), m('silver'))
    for j in range(rows):
        for i in range(count):
            x = (i+.5)*w-length*.5
            s.box((x, -.015, .1+.2*j), (w-.0028, .012, .197),
                  rng.choice(glaze), bevel=.0017)
    s.box((0, -.022, rows*.2-.12), (length, .01, .051), blue, bevel=.003)
    s.box((0, -.022, rows*.2-.16), (length, .01, .009), blue, bevel=.002)


def _tap(s, key):
    rod(s, (0, 0, 0), (0, 0, .015), .033, 'silver', n=20)
    s.rod((0, 0, .014), (0, 0, .054), .024, 'chrome', n=18)
    s.collider((0,0,.027),(.048,.048,.054))
    with s.actor(key, 'hinge', (0, 0, .109), angle=.94, label='洗手池水龙头', water='basin', outlet=[0,-.156,.045], bowl=[0,-.224,-.242], radius=.0058, lpm=6.7, temperature=17):
        # The thumb lever belongs to the swivel head. It is a second click target.
        s.rod((0,0,-.055),(0,0,.002),.024,'chrome',n=18)
        rod(s,(0,0,-.031),(.046,0,-.031),.019,'silver')
        rod(s,(.039,0,-.031),(.039,.008,.044),.008,'silver')
        rod(s,(.047,0,-.030),(.049,0,-.030),.008,'navy',detail=1)
        s.collider((0,0,.021),(.031,.031,.151))
        s.collider((0,-.078,.119),(.023,.156,.024))
        s.collider((0,-.156,.073),(.026,.026,.058))
        s.path([(0, 0, 0), (0, 0, .061)]+arc((0, 0, .07), (0, 0, .126), (0, -.075, .126), 6)+
               arc((0, -.089, .126), (0, -.156, .126), (0, -.156, .049), 6),
               .0115, 'chrome', n=12)
        rod(s, (0, -.156, .047), (0, -.156, .071), .014, 'silver', n=14)
        rod(s, (0, -.156, .045), (0, -.156, .048), .011, 'knob')
        from waterworks import tap_detail
        tap_detail(s,(0,-.156,.045),.014)


def _basin(s, idx, mirror):
    # Carved porcelain bowl, wall apron, brass trap and a braided inlet.
    h = .732
    with s.group((0, -.341, h)):
        _loft(s, [(.059, .055, -.182, 0), (.104, .103, -.164, 0),
                  (.194, .151, -.121, 0), (.249, .183, -.065, 0), (.271, .204, -.024, 0),
                  (.272, .204, -.005, 0), (.266, .202, .003, 0), (.233, .17, .003, 0),
                  (.229, .165, -.002, 0), (.208, .149, -.048, 0), (.16, .119, -.095, 0),
                  (.099, .083, -.122, 0), (.031, .031, -.133, 0)], m('porcelain'), n=34)
        s.rod((0, 0, -.14), (0, 0, -.129), .034, 'chrome', n=18)
        rod(s, (0, 0, -.129), (0, 0, -.128), .022, 'iron', n=16)
        for k in range(6):
            a = k*pi/3
            x, y = .012*cos(a), .012*sin(a)
            rod(s, (x, y, -.129), (x, y, -.127), .003, 'knob', n=7, detail=1)
        s.collider((0, 0, -.074), (.508, .371, .143))
    box(s, (0, -.117, h-.043), (.50, .172, .085), 'porcelain', .022, hit=True)
    for side in (-1, 1):
        box(s, (side*.179, -.206, h-.131), (.034, .359, .04), 'silver', .004)
        s.rod((side*.179, -.043, .408), (side*.179, -.322, h-.13), .012, 'alum')
    s.path([(0, -.341, .56), (0, -.341, .362)]+
           arc((0, -.34, .34), (0, -.34, .276), (0, -.282, .275), 5)+
           arc((0, -.262, .275), (0, -.191, .276), (0, -.191, .352), 5)+
           arc((0, -.191, .373), (0, -.191, .42), (0, -.132, .42), 5)+[(0, -.02, .42)],
           .023, 'chrome')
    rod(s, (0, -.341, .449), (0, -.341, .488), .030, 'silver', n=16)
    rod(s, (.122, -.023, .475), (.122, -.09, .475), .016, 'silver')
    s.path(arc((.122, -.09, .475), (.04, -.224, .365), (0, -.122, h-.07), 12),
           .007, 'steel', n=8)
    with s.group((0, -.117, h)):
        _tap(s, 'wc_tap%d'%idx)
        if idx==5:s.camera('basin',(.374,-.948,.577),(.012,-.21,.08),39,ev=1.6,aperture=6.7)
    box(s, (0, -.047, 1.395), (.685, .042, .989), 'silver', .012)
    s.box((0, -.07, 1.395), (.658, .008, .962), mirror, bevel=.004)
    for x in (-.307, .307):
        for z in (.956, 1.84):
            rod(s, (x, -.074, z), (x, -.081, z), .009, 'silver', n=10, detail=1)


def _stall_pan(s):
    """In-floor pan raised on a shallow tiled plumbing plinth."""
    with s.group((0, -.759, 0)):
        _loft(s, [(.051, .05, .016, .125), (.077, .091, .024, .116),
                  (.086, .131, .056, .092), (.097, .243, .116, 0),
                  (.105, .264, .135, 0), (.122, .284, .139, 0),
                  (.127, .291, .124, 0)][::-1], m('porcelain'))
        rod(s, (0, .125, .014), (0, .125, .021), .052, 'iron', n=20)
        box(s, (0, .253, .188), (.252, .089, .132), 'porcelain', .038)
        for k in (-1, 1):
            box(s, (k*.167, 0, .12), (.127, .574, .026), 'porcelain', .012)
            for j in range(12):
                box(s, (k*.164, -.209+.038*j, .134), (.098, .014, .004),
                    'porcelain', .002, detail=1)
        # Leave an opening beneath the lip so the sloped ceramic is visible.
        for sign in (-1, 1):
            box(s, (sign*.177, 0, .067), (.141, .584, .109), 'ivory', .005)
    s.path([(0, -.14, .885), (0, -.14, .264)] +
           arc((0, -.14, .229), (0, -.14, .184), (0, -.219, .184), 6)+
           [(0, -.46, .184)], .027, m('enamel'))
    for z in [.298, .63]:
        rod(s, (0, -.14, z-.014), (0, -.14, z+.014), .031, 'silver', n=14)
        box(s, (0, -.073, z), (.038, .114, .034), 'silver', .003)


def _stall_seat(s, width):
    with s.group((0, -.454, 0)):
        _loft(s, [(.157, .202, 0, .03), (.16, .201, .052, .03), (.131, .153, .151, .042),
                  (.164, .198, .233, 0), (.205, .256, .315, 0), (.208, .26, .362, 0),
                  (.194, .248, .376, 0), (.152, .181, .376, 0), (.14, .164, .359, 0),
                  (.129, .148, .278, .015), (.076, .071, .207, .063), (.011, .01, .199, .066)],
              m('porcelain'), n=36)
        rod(s, (0, .06, .207), (0, .06, .232), .076, 'water', n=22)
        _loft(s, [(.197, .245, .381, 0), (.205, .253, .39, 0), (.196, .245, .408, 0),
                  (.158, .194, .407, 0), (.147, .188, .40, 0), (.148, .185, .381, 0)], m('ivory'))
        # Keep the open lid in front of the cistern, including the rear edge.
        for sign in (-1,1):
            x=sign*.079
            box(s,(x,.184,.408),(.038,.04,.018),'silver',.004)
            rod(s,(x-.021,.184,.419),(x+.021,.184,.419),.009,'silver')
        with s.actor('wc_lid', 'hinge', (0, .184, .419), angle=-1.582, axis=[1,0,0], label='坐便盖'):
            s.ball((0, -.206, .007), (.201, .216, .017), m('porcelain'), n=28)
            s.collider((0, -.206, .007), (.362, .426, .031))
            for sign in (-1,1):
                box(s,(sign*.079,-.018,.002),(.026,.043,.012),'ivory',.003)
        s.collider((0, .05, .200), (.389, .526, .4))
        box(s, (0, .265, .254), (.294, .171, .309), 'porcelain', .038)
    for sign in (-1, 1):
        x = (width*.5-.123)*sign
        s.path([(sign*(width*.5-.01), -.325, .683), (x, -.325, .683), (x, -.921, .683),
                (sign*(width*.5-.01), -.921, .683)], .018, 'chrome', n=10)


def _stall(s, width, key, depth, mt, sitting=False):
    # Local origin is the back wall. Front cubicle doors swing into the open aisle.
    if sitting:
        _stall_seat(s, width)
    else:
        for sign in (-1, 1):
            w = width*.5-.225
            box(s, (sign*(.225+w*.5), -depth*.5, .056), (w-.005, depth-.065, .112),
                'whitepaint', .003)
        for y, length in [(-.248, .448), (-(depth+1.05)*.5, depth-1.05)]:
            box(s, (0, y, .056), (.452, length, .112), 'whitepaint', .003)
        s.collider((0, -depth*.5, .057), (width, depth-.052, .114))
        _stall_pan(s)
    z = .59 if sitting else .967
    box(s, (0, -.129, z), (.41, .205, .294), 'porcelain', .032, hit=sitting)
    box(s, (0, -.129, z+.155), (.424, .214, .026), 'porcelain', .009)
    rod(s, (0, -.126, z+.165), (0, -.126, z+.175), .029, 'silver', n=16)
    s.path(arc((.166, -.129, z-.141), (.249, -.194, z-.42), (.288, -.084, z-.283), 11),
           .007, 'steel', n=8)
    rod(s, (.288, -.084, z-.283), (.288, -.021, z-.283), .018, 'silver')
    # Toilet roll and roll holder.
    x = width*.5
    box(s, (x-.057, -.716, .848), (.096, .163, .160), 'silver', .025)
    rod(s, (x-.074, -.782, .845), (x-.074, -.647, .845), .062, 'page', n=20)
    rod(s, (x-.074, -.788, .845), (x-.074, -.641, .845), .016, 'silver', n=12)
    box(s, (x-.137, -.713, .762), (.002, .121, .158), 'page', .0006)
    # Front stile and toe clearance.
    door = min(.798, width-.147)
    for sign in (-1, 1):
        w = (width-door-.016)*.5
        box(s, (sign*(width*.5-w*.5), -depth, 1.02), (w, .035, 1.763), 'silver', .003)
        s.box((sign*(width*.5-w*.5), -depth-.018, 1.02), (w-.009, .01, 1.752),
              mt, bevel=.003)
    with s.actor('wc_door'+str(key), 'hinge', (-door*.5, -depth-.027, 1.018),
                 angle=-1.612, open=(key==1), label='隔间门'):
        s.box((door*.5, 0, 0), (door, .029, 1.674), mt, bevel=.005, hit=True)
        for a in (-1, 1):
            rod(s, (0, 0, .634*a-.059), (0, 0, .634*a+.059), .016, 'silver')
        x = door-.103
        s.rod((x, -.047, -.106), (x, .037, -.106), .037, 'chrome', n=18)
        rod(s, (x, -.052, -.106), (x, -.047, -.106), .024, 'turquoise', n=16)
        _handle(s, x, -.016, .041)
        box(s, (x, .052, -.106), (.118, .025, .024), 'silver', .008)


def _soap(s, x, y, z):
    box(s, (x, y, z), (.135, .107, .224), 'porcelain', .026)
    box(s, (x, y-.05, z), (.039, .017, .112), 'lightblue', .008)
    box(s, (x, y-.008, z-.118), (.103, .079, .034), 'greycream', .009)
    rod(s, (x, y-.011, z-.135), (x, y-.011, z-.145), .009, 'silver', detail=1)


def _bin(s, key, height, color):
    r = height*.327
    profile(s, (0,0,0), [(r*.844, .004), (r*.87, .028), (r, height-.055),
                         (r, height-.038), (r*.925, height-.038), (r*.792, .039)], color)
    s.torus((0, 0, height-.043), r, .007, m('knob'), n=20, m=6)
    with s.actor(key, 'hinge', (0, r, height-.024), angle=-1.516, axis=[1,0,0], label='翻盖桶'):
        s.rod((0, -r, -.006), (0, -r, .026), r+.009, color, r2=r-.006, n=24)
        s.box((0, -r*1.77, .022), (r*.61, .035, .028), m('silver'), bevel=.007)
    box(s, (0, -r, .028), (.091, .064, .026), 'iron', .008)
    s.collider((0, 0, (height-.041)*.5), (1.87*r, 1.87*r, height-.041))


def wc(s, room):
    """Child-height wash stations, five separate cubicles and a clear passage."""
    w, d = room['w'], room['d']
    mt = _mat(s, 'cubicle', '9ecad6', .39, clearcoat=.25)
    mirror = _mat(s, 'mirror', 'e5e9e6', .038, .987)
    with s.group((w*.5, d, 0)):
        _tiles(s, w, 10)
    with s.group((w*.5, 0, 0), pi):
        _tiles(s, w, 10)
    with s.group((0, d*.5, 0), _HALF):
        _tiles(s, d-.05, 8)
    left = .428
    depth = 1.512
    cnt = 5
    pitch = min(1.144, (w-left-1.164)/cnt)
    for i in range(cnt+1):
        x = left+i*pitch
        s.box((x, d-depth*.5, 1.018), (.031, depth-.043, 1.75), mt, bevel=.004, hit=True)
        box(s, (x, d-depth*.5, 1.899), (.039, depth, .025), 'silver', .004)
        for y in (d-.166, d-depth+.069):
            rod(s, (x, y, .004), (x, y, .177), .019, 'silver')
            rod(s, (x, y, 0), (x, y, .023), .038, 'silver')
        if i<cnt:
            with s.group((x+pitch*.5, d, 0), name='wc_stall'):
                _stall(s, pitch, i, depth, mt, sitting=i==cnt-1)
    box(s, (left+pitch*cnt*.5, d-depth, 1.929), (pitch*cnt+.044, .048, .061), 'silver', .008)
    with s.group((w*.442, 0, 0), pi, name='wc_basin'):
        for j in range(4):
            with s.group(((j-1.5)*.886, 0, 0)):
                _basin(s, j, mirror)
        for j in [-1, 0, 1]:
            _soap(s, j*.886, -.079, 1.108)
        s.box((0, -.046, 2.169), (1.266, .041, .326), m('silver'), bevel=.008)
        s.panel((0, -.068, 2.169), 1.234, .301, _tex(s, 'savewater'))
        box(s, (1.984, -.134, 1.037), (.33, .202, .369), 'whitepaint', .034)
        box(s, (1.984, -.147, .916), (.276, .197, .064), 'knob', .012)
        box(s, (1.984, -.211, .858), (.198, .069, .089), 'page', .008)
    with s.group((w*.442-1.96, .285, 0), pi):
        _bin(s, 'wc_bin', .529, m('cool'))
    # Hose bib, tied mop and utility trough by the shaded end of the washroom.
    with s.group((.624, .449, 0), pi):
        box(s, (0, .042, .087), (.598, .621, .161), 'porcelain', .025, hit=True)
        for k in (-1,1):
            box(s, (k*.272, .042, .242), (.061, .618, .201), 'porcelain', .018)
            box(s, (0, .042+k*.278, .242), (.529, .059, .202), 'porcelain', .018)
        s.rod((0, .414, .599), (0, .237, .599), .019, 'chrome')
        rod(s, (0, .237, .599), (0, .237, .562), .016, 'silver')
        s.path(arc((0, .237, .562), (.25, .296, .169), (.13, -.026, .187), 15),
               .014, m('lightblue'))
        s.rod((-.117, .054, .211), (.153, .297, 1.493), .015, 'maple')
        for j in range(15):
            x = -.117+.011*(j-7)
            s.path([(x, .061, .244), (x+.024*cos(j), .015, .211),
                    (x+.033*sin(j), -.083, .173)], .009, m('smoke'), n=7)
    for x in (1.448, w*.726):
        box(s, (x, 1.035, .002), (.139, .139, .004), 'silver', .002)
        for j in range(7):
            box(s, (x+(j-3)*.016, 1.035, .0045), (.008, .11, .001), 'knob', 0, detail=1)


def _privacy(s, room, cloth):
    """Overlapping cloth panels on two curtain tracks with metal eyelets."""
    top = 2.309
    y0 = room['d']-1.619
    for x in (.375, 2.865):
        rod(s, (x, y0, top), (x, y0, room['h']), .012, 'silver')
        box(s, (x, y0, top), (.048, .202, .031), 'silver', .007)
    for layer in range(2):
        y = y0+.06-layer*.12
        rod(s, (.326, y, top), (2.915, y, top), .012, 'silver', n=16)
        # The moving leaf slides past the fixed one, keeping its pleats.
        pos = (.385+layer*1.105, y, top)
        with (s.actor('care_privacy', 'slide', pos, delta=[-1.052, 0, 0], open=True,
                      label='诊察隔帘') if layer else s.group(pos)):
            vertices, faces, uv = [], [], []
            cols = 117
            for i in range(cols):
                t = i/(cols-1)
                x = t*1.347
                for j in range(8):
                    f = j/7
                    y1 = .043*sin(18*pi*t+.42*f)+.006*sin(45*t-3*f)
                    z = -.052-f*(1.903+.008*sin(32*t)+.009*sin(11*t))
                    vertices.append((x, y1, z))
                    uv.append((t*1.75, 1-f*2.6))
                    if i and j:
                        n = i*8+j
                        faces.append((n-9, n-8, n, n-1))
            s.mesh(vertices, faces, cloth, uv=uv, smooth=True)
            for j in (0, 7):
                s.path(vertices[j::8], .004, m('whitecloth'), n=6)
            for i in range(10):
                x = 1.347*i/9
                s.torus((x, 0, 0), .022, .0025, m('silver'), rot=(0, _HALF, 0), n=13, m=5)
                rod(s, (x, 0, -.021), (x, 0, -.069), .0031, 'silver', n=7)


def _linen(s, fabric):
    """Rounded pillow with a raised seam and a loose folded flannel sheet."""
    with s.group((-.651, .021, .703), -.04):
        pts, faces, uv = [], [], []
        n = 48
        for j, (f, h) in enumerate(((.033,.014),(.76,.01),(.97,.027),(1.,.044),(.955,.068),
                                    (.866,.094),(.68,.117),(.45,.126),(.23,.128),(.02,.13))):
            for i in range(n):
                t = i*(2*pi/n)
                x = .179*f*cos(t)/(abs(cos(t))+.00001)**.53
                y = .264*f*sin(t)/(abs(sin(t))+.00001)**.53
                z = h+.007*sin(11*t)*f**5+.005*cos(17*t)*f**4
                pts.append((x,y,z))
                uv.append((.5+x*1.9,.5+y*1.9))
                if j:
                    a = n*(j-1)+i
                    b = n*(j-1)+(i+1)%n
                    faces.append((a,b,b+n,a+n))
        faces.extend([(9*n,9*n+i,9*n+i+1) for i in range(1,n-1)])
        s.mesh(pts, faces, fabric, uv=uv, smooth=True)
        s.path(pts[3*n:4*n], .0023, m('whitecloth'), closed=True, n=6)
    # Horizontal stack of washed cotton towels, each with its own folded edge.
    for i in range(3):
        with s.group((.62+.007*i, .012*i, .725+i*.039), .012*(i-1)):
            s.box((0, 0, 0), (.379, .564, .047), fabric, bevel=.022)
            for sign in (-1, 1):
                box(s, (0, sign*.208, .024), (.342, .014, .002), 'lightblue', .001)
                box(s, (0, sign*.226, .024), (.342, .004, .002), 'lightblue', .001)


def _bed(s, fabric, vinyl):
    for sign in (-1, 1):
        for side in [-1, 1]:
            x = sign*.774
            y = side*.284
            rod(s, (x, y, .054), (x, y, .595), .021, 'silver', n=14)
            rod(s, (x, y, .04), (x, y, .135), .024, 'porcelain', n=14)
            s.rod((x, y-.019, .046), (x, y+.019, .046), .046, m('knob'), n=16)
            rod(s, (x, y-.022, .046), (x, y+.022, .046), .025, 'silver', n=14)
        rod(s, (-.772, sign*.284, .285), (.772, sign*.284, .285), .011, 'silver')
        box(s, (0, sign*.318, .549), (1.852, .035, .076), 'enamel', .008)
        s.collider((sign*.774, 0, .28), (.086, .612, .56))
        rod(s, (sign*.774, -.288, .28), (sign*.774, .288, .28), .012, 'silver')
        x = sign*.936
        z = .776 if sign>0 else .915
        s.path([(x, -.307, .487), (x, -.307, z-.064)] +
               arc((x, -.307, z-.047), (x, -.307, z), (x, -.264, z), 5)+
               arc((x, .264, z), (x, .307, z), (x, .307, z-.047), 5)+
               [(x, .307, .487)], .016, 'chrome', n=12)
        for y in [-.184, 0, .184]:
            rod(s, (x, y, .555), (x, y, z), .008, 'silver', n=9)
        box(s, (x, 0, .54), (.03, .653, .061), 'enamel', .005)
    s.box((0, 0, .627), (1.824, .694, .15), vinyl, bevel=.037, hit=True)
    for z in (.592,.679):
        pts = []
        for x,y,a in [(1,1,0),(-1,1,_HALF),(-1,-1,pi),(1,-1,3*_HALF)]:
            for j in range(7):
                pts.append((.871*x+.041*cos(a+pi*j/12), .306*y+.041*sin(a+pi*j/12),z))
        s.path(pts, .0031, m('cream'), closed=True, n=6)
    s.box((-.051, 0, .699), (1.652, .689, .013), fabric, bevel=.006)
    _linen(s, fabric)


def _scale(s):
    # The ruler's heights are referenced to the top of the footplate.
    box(s, (0, -.076, .041), (.449, .599, .081), 'enamel', .024, hit=True)
    box(s, (0, -.126, .088), (.415, .45, .014), 'iron', .007)
    for k in range(17):
        y = -.326+k*.025
        box(s, (0, y, .096), (.398, .007, .002), 'smoke', .001, detail=1)
    box(s, (0, .145, 1.134), (.114, .062, 2.132), 'silver', .009, hit=True)
    s.panel((0, .112, 1.395), .093, 1.60, _tex(s,'ruler'))
    with s.actor('care_height', 'slide', (0, .071, 1.781), delta=[0,0,-.582], label='身高测量尺'):
        box(s, (0, -.131, 0), (.128, .337, .027), 'turquoise', .007, hit=True)
        box(s, (0, .038, .016), (.141, .076, .064), 'turquoise', .009)
        box(s, (0, -.286, -.017), (.127, .023, .018), 'greycream', .005)
    # Readout offset to the side to leave the scale readable.
    rod(s, (0, .153, 1.127), (.272, .153, 1.127), .017, 'silver')
    with s.group((.272, .123, 1.137), rot=(-.30, 0, 0)):
        box(s, (0, 0, 0), (.26, .105, .145), 'enamel', .014)
        box(s, (0, -.055, .017), (.214, .009, .058), 'knob', .004)
        with s.actor('care_meter','toggle',(0, -.061, .017),mode='screen',on=True,label='电子秤显示'):
            s.panel((0,0,0), .198, .044, _tex(s,'scale',.28))
        for j in range(4):
            box(s, ((j-1.5)*.045, -.055, -.038), (.032, .009, .016),
                'lightblue' if j<3 else 'turquoise', .004)


def _scope(s):
    """Monolithic pickup with a flexible-looking tube and rigid collision proxies."""
    with s.actor('care_scope','prop',(0,0,.017),label='听诊器',mass=.22,friction=.63):
        # Chestpiece, return loop and earpieces each make contact when the prop tips.
        s.collider((-.109, .021, -.006), (.070, .070, .020))
        s.collider((-.109, .021, .011), (.033, .033, .016))
        s.collider((-.155, -.053, .001), (.038, .126, .022), rz=-.093)
        s.collider((-.061, -.122, -.008), (.157, .049, .015))
        s.collider((.029, -.068, -.008), (.134, .048, .015))
        for sign in (-1,1):
            s.collider((.029+sign*.064, .025, -.008), (.037, .150, .015))
        rod(s, (-.109, .021, -.016), (-.109, .021, -.003), .035, 'silver', n=22)
        rod(s, (-.109, .021, -.003), (-.109, .021, .004), .028, 'knob', n=22)
        rod(s, (-.109, .021, .004), (-.109, .021, .017), .016, 'silver', n=18)
        s.path(arc((-.109, .021, .014), (-.23, -.115, -.005), (-.106, -.14, -.009), 15)+
               arc((-.092, -.14, -.009), (.029, -.146, -.009), (.029, -.082, -.009), 9),
               .0065, m('ink'), n=10)
        for sign in [-1,1]:
            x = .029+sign*.066
            s.path(arc((.029, -.082, -.009), (x, -.076, -.008), (x, -.016, -.008), 7),
                   .0058,m('ink'),n=9)
            s.path(arc((x, -.018, -.008), (x+.032*sign, .091, -.008),
                       (x-.008*sign, .094, -.008),10),.004,'chrome',n=9)
            s.ball((x-.014*sign,.094,-.008),(.012,.007,.007),m('knob'),n=10)


def _firstaid(s):
    with s.actor('care_case','prop',(0,0,.101),mass=1.4,label='保健箱',friction=.61):
        box(s, (0, 0, -.019), (.342, .218, .158), 'porcelain', .014, hit=True)
        box(s, (0, 0, .077), (.349, .226, .041), 'turquoise', .012, hit=True)
        for sign in [-1,1]:
            box(s, (sign*.11, -.114, .052), (.038, .016, .054), 'silver', .004)
        _handle(s, 0, -.109, .067, .116, False)
        for a,b in [(.09,.027),(.027,.09)]:
            box(s, (0, -.109, -.024), (a, .004, b), 'turquoise', .001)
            box(s, (0, 0, .098), (a, b, .004), 'whitepaint', .001)


def _desk(s):
    h = .782
    s.box((0, 0, h-.021), (1.515, .757, .042), 'maple', bevel=.008, hit=True)
    box(s, (0, .314, .482), (1.375, .032, .531), 'enamel', .005, hit=True)
    box(s, (.465, -.011, .395), (.465, .638, .691), 'cream', .006, hit=True)
    box(s, (.465, -.011, .042), (.453, .615, .083), 'greycream', .005)
    for j in range(3):
        z = .186+.214*j
        box(s, (.465, -.334, z), (.443, .021, .204), 'enamel', .004)
        _handle(s, .465, -.344, z+.025, .125, False)
    for sign in (-1, 1):
        box(s, (-.671, sign*.294, .378), (.049, .049, .742), 'enamel', .004)
        box(s, (-.671, sign*.294, .014), (.059, .059, .028), 'knob', .005)
    box(s, (-.671, 0, .402), (.036, .603, .319), 'enamel', .003)
    with s.group((-.43, .122, h), .021):
        _firstaid(s)
    with s.group((.235, .038, h), -.25):
        _scope(s)
    stack(s, (-.179, -.171, h), w=.195,d=.265,height=.058,tags=('turquoise','ivory','navy'),rz=-.07)
    box(s, (-.179, -.168, h+.059), (.135, .052, .002), 'page', .001, rz=-.07)
    profile(s, (.607,.187,h),[(.047,.002),(.049,.109),(.046,.112),(.043,.11),(.041,.003)],m('silver'))
    for j in range(6):
        x = .607+.026*cos(j*pi/3)
        y = .187+.026*sin(j*pi/3)
        rod(s, (x,y,h+.016), (x+.024*cos(j*pi/3),y+.034*sin(j*pi/3), h+.183-.009*(j%4)),
            .004, ('cap','navy','iron')[j%3],n=8)


def _waiting(s, vinyl):
    for sign in [-1,1]:
        box(s, (sign*.589, 0, .228), (.041, .057, .447), 'silver', .009)
        box(s, (sign*.589, 0, .032), (.052, .472, .052), 'silver', .012)
        box(s, (sign*.589, -.19, .59), (.035, .041, .489), 'silver', .011, rot=(.122,0,0))
    box(s, (0, 0, .374), (1.611, .063, .068), 'silver', .007)
    for j in [-1,0,1]:
        x = .526*j
        s.box((x, 0, .432), (.507, .445, .071), vinyl, bevel=.031)
        s.box((x, -.201, .699), (.507, .054, .303), vinyl, bevel=.024, rot=(.118,0,0))
    s.collider((0, 0, .237), (1.573, .445, .467))
    s.collider((0, -.2, .694), (1.573, .058, .303), rot=(.118,0,0))


def _cart(s):
    for i in (-1,1):
        for j in (-1,1):
            x,y = i*.283, j*.166
            rod(s, (x, y, .051), (x, y, .877), .013, 'silver')
            s.rod((x-.012, y, .041), (x+.012, y, .041), .041, m('knob'))
            rod(s, (x-.014, y, .041), (x+.014, y, .041), .023, 'silver')
        rod(s, (i*.283, -.168, .877), (i*.283, .168, .877), .015, 'silver')
    for z in [.19,.519,.782]:
        box(s, (0,0,z), (.577,.342,.028), 'whitepaint', .005)
        for sign in (-1,1):
            box(s, (0, .165*sign, z+.025), (.562, .016, .039), 'enamel', .003)
            box(s, (.278*sign, 0, z+.025), (.016, .333, .039), 'enamel', .003)
    for x,y,sz in [(-.11,.011,.529),(.109,-.001,.529),(-.119,-.003,.204),(.122,.013,.204)]:
        box(s,(x,y,sz+.055),(.202,.252,.114),'page',.003)
        box(s,(x,y-.126,sz+.016),(.201,.003,.028),'turquoise',.0007)
        box(s,(x-.047,y-.128,sz+.071),(.071,.003,.018),'lightblue',.0005)
    for i in range(3):
        x = -.182+i*.162
        profile(s,(x,0,.796),[(.053,.001),(.068,.007),(.068,.123),(.063,.147),(.031,.156),
                              (.031,.183)],m('porcelain'),n=18)
        rod(s,(x,0,.974),(x,0,.996),.037,'silver',n=16)
        box(s,(x,-.066,.866),(.071,.012,.041),'lightblue' if i==1 else 'turquoise',.002)
    s.collider((0,0,.395), (.593,.362,.79))


def infirmary(s, room):
    """A consultation desk, screened examination bay, storage and height station."""
    w, d = room['w'], room['d']
    linen = s.mat('in_lab_medcloth', '#e8eeea', tex='textures/rooms/linen.jpg',
                  scale=.71, rough=.88, twoside=True)
    seafoam = s.mat('in_lab_medfold', '#91c6ba', tex='textures/rooms/linen.jpg',
                    scale=.67, rough=.89, twoside=True)
    vinyl = _mat(s,'medvinyl','3d827d',.48)
    with s.group((1.577,d-.773,0), name='care_bed'):
        _bed(s, linen, vinyl)
    _privacy(s,room,seafoam)
    with s.group((.744,d-1.378,0), .038, name='care_cart'):
        _cart(s)
    with s.group((1.498,.396,0), name='care_bench'):
        _waiting(s,vinyl)
    # Scale and vision chart face the open central lane.
    with s.group((w*.623,.291,0),pi, name='care_scale'):
        _scale(s)
    with s.group((3.224,.041,1.475),pi):
        box(s,(0,0,0),(.593,.059,1.011),'enamel',.009)
        s.panel((0,-.031,0),.558,.967,_tex(s,'eyes',.088))
    staff.file_cabinet(s,(w-1.743,d-.235,0),tag='care_archive',openable=True)
    staff.file_cabinet(s,(w-.813,d-.235,0),tag='care_supply',choice=1,openable=True)
    # Keep the desk and waiting stool outside the corridor door sweep.
    with s.group((w*.536,d-1.357,0),pi,name='care_table'):
        _desk(s)
    staff.chair(s,(w*.535,d-.629,.0004),pi-.098)
    staff.chair(s,(w*.482,d-1.984,.0004),-.085)
    with s.group((w*.663,d-1.174,0),pi+.118):
        _bin(s,'care_bin',.422,m('enamel'))
    box(s,(w*.547,d-.024,2.066),(1.72,.037,.433),'silver',.009)
    s.panel((w*.547,d-.044,2.066),1.692,.405,_tex(s,'clinic'))
    potted(s,(2.652,.462,0),1.11,3)
    _care_sink(s, room)


def _care_sink(s, room):
    """A ceramic wash place and wall clock on the solid section beside the door."""
    if room.get('right_windows'):
        return
    pos, span = room.get('doors', [[1.05,1.]])[0]
    side = 1 if pos<room['d']/2 else -1
    cy = pos+side*(span*.5+1.049)
    if cy<.666 or cy>room['d']-.931:
        return
    with s.group((room['w'], cy, 0), -_HALF, name='care_wash'):
        _tiles(s, 1.182, 8)
        mirror = _mat(s, 'mirror', 'e5e9e6', .038, .987)
        _basin(s, 5, mirror)
        _soap(s, .472, -.079, 1.158)
        rod(s, (0,-.002,2.356), (0,-.072,2.356), .198, 'iron', n=48)
        rod(s, (0,-.0735,2.356), (0,-.079,2.356), .179, 'whitepaint', n=48)
        from math import radians
        s.torus((0,-.081,2.356), .18, .011, m('silver'), rot=(_HALF,0,0), n=52, m=6)
        # Clock dial is mapped to a disc so there are no visible square corners.
        v = [(0,-.080,2.356)]
        uv = [(.5,.5)]
        f = []
        for i in range(48):
            t = i*pi/24
            v.append((.177*cos(t),-.080,2.356+.177*sin(t)))
            uv.append((.5+.5*cos(t),.5+.5*sin(t)))
            f.append((0,1+i,1+(i+1)%48))
        s.mesh(v,f,_tex(s,'clock'),uv=uv)
        for i,(length,angle,width,color) in enumerate([
            (.088, 312.5, .007, 'jet'), (.132, 150, .004, 'jet'), (.146, 44, .0017, 'cap')]):
            angle = radians(angle)
            y = -.084-.003*i
            rod(s,(0,y,2.356),(length*sin(angle),y,2.356+length*cos(angle)), width,color,n=8)
        rod(s, (0,-.083,2.356), (0,-.098,2.356), .012, 'cap', n=14)
