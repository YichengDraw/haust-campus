"""Specialist classrooms. Fixtures and lesson content are reconstructions.
Local metres, +Y points at the teaching wall. See work/lab/references.md.
"""
from math import pi, sin, cos
from random import Random
from .common import arc

_AL = 'alum'
_RUB = 'rubber'
_HALF = pi / 2
_UP = (-_HALF, 0, 0)


def _mat(s, name, color, rough=.55, metal=0., **kw):
    return s.mat('in_lab_' + name, '#' + color, rough=rough, metal=metal, **kw)


def _tex(s, name, emit=0., rough=.68):
    return _mat(s, name, 'ffffff', rough, tex='textures/lab/'+name+'.jpg', emit=emit)


def tangram(s, p, rz=0, tag='tangram', active=True):
    """220 x 180 x 18 mm; position is the centre of the footprint at its base."""
    shell = _mat(s, 'case', 'e46a29', .38)
    x, y, z = p
    center = (x, y, z + .009 + (.001 if active else 0))
    with (s.actor('lab_' + tag, 'prop', center, rz=rz, label='七巧板', mass=.24,
                  restitution=.08, friction=.67) if active else s.group(center, rz)):
        if not active:
            s.box((0, 0, 0), (.22, .18, .018), shell, bevel=.002, hit=True)
            s.panel((0, 0, .0092), .216, .176, _tex(s, 'tangram'), rot=_UP)
            return
        s.box((0, 0, -.0015), (.22, .18, .015), shell, bevel=.003)
        s.collider((0, 0, 0), (.22, .18, .018))
        s.box((-.024, 0, .0063), (.157, .157, .0006), 'paper')
        # Seven exact plane polygons with small gaps between the painted blocks.
        polys = [
            ('fbd13a', ((0, 0), (4, 0), (2, 2))),
            ('e23736', ((0, 0), (2, 2), (0, 4))),
            ('7651ae', ((2, 4), (4, 2), (4, 4))),
            ('8dc346', ((1, 3), (2, 2), (3, 3), (2, 4))),
            ('3887cf', ((0, 4), (1, 3), (2, 4))),
            ('f58c2a', ((2, 2), (3, 1), (3, 3))),
            ('26b496', ((3, 1), (4, 0), (4, 2), (3, 3)))]
        for idx, (color, xy) in enumerate(polys):
            n = len(xy)
            cx, cy = (sum(t)/n for t in zip(*xy))
            v = [(-.024 + .037*(a*.97 + cx*.03 - 2), .037*(b*.97 + cy*.03 - 2), h)
                 for h in (.0066, .009) for a, b in xy]
            f = [list(reversed(range(n))), list(range(n, 2*n))]
            f.extend([[i, (i+1)%n, (i+1)%n+n, i+n] for i in range(n)])
            s.mesh(v, f, _mat(s, 'puzzle'+str(idx), color, .36))
        for j in range(3):
            s.box((.081, .048*(1-j), .0068), (.042, .042, .0016), 'paper', bevel=.0008)
            for a in (-1, 1):
                s.box((.081+a*.007, .048*(1-j), .0079), (.012, .017, .0005),
                      _RUB, rz=(a+j)*pi/4, detail=1)


def _materials(s, science):
    m = {
        'sticky': _mat(s, 'sticky', 'f8e08c', .73),
        'labels': _tex(s, 'labels'),
        'ivory': _mat(s, 'ivory', 'd9d6bd', .43, .18),
        'frame': _mat(s, 'frame', 'b9c5c2', .43, .27),
        'enamel': _mat(s, 'enamel', 'e7e6d8', .36, .13),
        'black': _mat(s, 'black', '24282b', .42),
        'edge': _mat(s, 'edge', '363c42', .39, .13),
        'blue': _mat(s, 'blue', '315386', .42),
        'green': _mat(s, 'green', '24594e', .63),
        'cord': _mat(s, 'cord', '26292a', .76),
        'red': _mat(s, 'red', 'be3925', .39),
        'orange': _mat(s, 'orange', 'e19333', .39),
        'gray': _mat(s, 'gray', '737e85', .39, .19),
        'pane': _mat(s, 'pane', 'c6e0e2', .12, alpha=.13, glass=True, transmission=.93, twoside=True),
        'lens': _mat(s, 'lens', 'b5d3df', .13, .34),
        'led': _mat(s, 'led', '5eda7d', .25, emit=1.5),
    }
    if science:
        m.update(
            teal=_mat(s, 'teal', '448781', .42, .24),
            slate=_mat(s, 'slate', '444949', .38, tex='textures/lab/patina.jpg',
                       roughMap='textures/lab/finish.jpg', world=True, scale=.785),
            notebook=_tex(s, 'notebook'),
            sky=_mat(s, 'sky', '9cced8', .27),
            lamp=_mat(s, 'lamp', 'ffde89', .27, emit=3.1),
            circuit=_tex(s, 'circuit', .40),
            water=_mat(s, 'water', 'b2dce9', .14, alpha=.43, twoside=True),
            sheet=_tex(s, 'sheet'))
    else:
        m.update(
            top=_mat(s, 'top', 'e8e8e0', .36, tex='textures/lab/patina.jpg',
                     roughMap='textures/lab/finish.jpg', world=True, scale=.61),
            lessonpaper=_tex(s, 'lessonpaper'),
            pad=_mat(s, 'pad', '324560', .91),
            lesson=_tex(s, 'lesson', .48, .28),
            desktop=_tex(s, 'desktop', .45, .28),
            keyboard=_mat(s,'keyboard','ffffff',.49,tex='textures/lab/keyboard.jpg',
                          normal='textures/lab/keys_n.jpg',nStrength=.71))
        for state in ('idle','bloom','sketch','saving','violet'):
            m[state] = _tex(s,state,.25 if state=='idle' else .47,.29)
    return m


def _front(s, room, m, science):
    w, d, h = (room[k] for k in ('w', 'd', 'h'))
    cx = w*.5
    width = min(w*.75, 4.54)
    title = _tex(s, 'sc_sign' if science else 'it_sign')
    board_h = min(1.26, h-1.60)
    z = .90 + board_h*.5
    sy = d-.106
    # Brushed border, green writing panels and eraser tray.
    s.box((cx, d-.038, z), (width, .068, board_h+.077), _AL, bevel=.013)
    s.box((cx, d-.08, z), (width-.066, .016, board_h), m['green'], bevel=.004)
    for sign in [-1, 1]:
        s.box((cx+sign*(width*.5-.026), d-.080, z), (.026, .026, board_h+.025), _AL, bevel=.006)
    s.box((cx, d-.105, .868), (width-.036, .145, .018), _AL, bevel=.004)
    s.box((cx, d-.173, .88), (width-.038, .011, .023), _AL, bevel=.003)
    s.box((cx+width*.40, d-.128, .89), (.138, .071, .024), m['black'], bevel=.005)
    s.box((cx+width*.40, d-.128, .911), (.145, .075, .018), 'oak', bevel=.003)
    for j, color in enumerate(['paper', m['orange'], 'paper', m['sky'] if science else m['blue']]):
        x = cx-width*.43+j*.093
        s.rod((x, d-.124, .883), (x+.074, d-.13, .883), .0052, color, n=8, detail=1)
    # Two chalk surfaces flank the teaching display.
    sw = min(2.08, (board_h-.08)*16/9)
    bw = (width-sw-.227)*.5
    for side in (-1, 1):
        bx = cx+side*(sw*.5+.068+bw*.5)
        with s.actor('lab_board'+str(side), 'board', (bx, d-.09, z),
                     width=bw, height=board_h-.035, label='写粉笔字'):
            s.panel((0, 0, 0), bw, board_h-.035, m['green'])
    s.box((cx, d-.024, z+board_h*.5+.268), (3.55, .037, .363), _AL, bevel=.006)
    s.panel((cx, d-.044, z+board_h*.5+.268), 3.516, .341, title)
    if science:
        # Hanging pull-down screen and an overhead short-throw projector.
        ztop = z+board_h*.5+.069
        s.box((cx, d-.176, ztop), (sw+.194, .104, .091), m['enamel'], bevel=.018)
        s.box((cx, d-.184, ztop-.045), (sw+.093, .02, .016), m['black'])
        top = ztop-.041
        drop = top-.919
        with s.actor('lab_roll', 'screenRoll', (cx, d-.18, top), length=drop,
                     link='lab_projector', on=True, label='投影幕布'):
            s.box((0, 0, -drop*.5), (sw+.071, .009, drop), m['black'])
            s.panel((0, -.007, z-top), sw, sw*9/16, m['circuit'])
            s.rod((-sw*.5-.062, 0, -drop), (sw*.5+.062, 0, -drop), .013, m['edge'])
            s.torus((0, 0, -drop-.02), .021, .0028, _RUB, rot=(_HALF, 0, 0), n=14, m=5)
        py = d-min(2.67, d*.36)
        pz = h-.50
        s.box((cx, py, h-.019), (.205, .128, .038), m['frame'], bevel=.005)
        s.rod((cx, py, h-.03), (cx, py, pz+.034), .022, m['frame'])
        s.box((cx, py, pz), (.367, .298, .119), m['enamel'], bevel=.024)
        s.box((cx, py, pz-.006), (.369, .299, .012), m['frame'], bevel=.006, detail=1)
        for j in range(12):
            s.box((cx-.154+j*.012, py+.149, pz), (.005, .003, .064), m['gray'], detail=1)
        s.rod((cx+.091, py+.144, pz), (cx+.091, py+.18, pz), .046, m['edge'], n=20)
        with s.actor('lab_projector', 'toggle', (cx+.091, py+.18, pz), mode='screen',
                     on=True, link='lab_projector', label='投影机'):
            s.rod((0, 0, 0), (0, .002, 0), .036, _mat(s, 'project', 'e0f0fc', .24, emit=2.1), n=20)
    else:
        s.box((cx, d-.134, z), (sw+.086, .09, sw*9/16+.083), m['black'], bevel=.019)
        sy = d-.181
        for j in range(9):
            s.box((cx+sw*.40+.016*j, d-.18, z-sw*9/32-.02), (.010, .005, .006),
                  m['gray'], bevel=.001, detail=1)
        with s.actor('lab_screen', 'toggle', (cx, sy, z), mode='screen', on=True, label='教学大屏'):
            s.panel((0, 0, 0), sw, sw*9/16, m['lesson'])
    # Only the solid span between doorways is used for a framed chart.
    segments = []
    a = .44
    openings = list(room.get('doors') or []) + [win[:2] for win in room.get('right_windows', [])]
    for center, span in sorted(openings):
        segments.append((a, center-span*.5-.48))
        a = center+span*.5+.48
    segments.append((a, d-.5))
    a, b = max(segments, key=lambda ab: ab[1]-ab[0])
    if b-a > .79:
        cy = (a+b)*.5
        s.box((w-.018, cy, 1.775), (.032, .731, 1.003), _AL, bevel=.006)
        s.panel((w-.035, cy, 1.775), .706, .971,
                _tex(s, 'microscope' if science else 'typing'), rz=-_HALF)
    else:
        x = w-.821
        s.box((x, .025, 1.775), (.731, .034, 1.003), _AL, bevel=.006)
        s.panel((x, .044, 1.775), .706, .971, _tex(s, 'microscope' if science else 'typing'), rz=pi)


def _handle(s, x, y, z, length=.126, vertical=True, detail=0):
    a, b = (0, length*.5) if vertical else (length*.5, 0)
    s.path([(x-a, y, z-b), (x-a, y-.025, z-b), (x-a*.9, y-.032, z-b*.9),
            (x+a*.9, y-.032, z+b*.9), (x+a, y-.025, z+b), (x+a, y, z+b)],
           .005, 'chrome', n=7, detail=detail)


def _rear_cabinets(s, room, m, science):
    """Two cream 900 mm cabinets like the ones in the school's office photo."""
    rng = Random(str(room['id'])+'steel')
    for i in range(2):
        with s.group((.92+i*.916, .458, 0), pi, name='lab_steel'):
            s.box((0, .396, .984), (.9, .021, 1.84), m['ivory'], bevel=.003)
            s.box((0, .216, .406), (.9, .371, .800), m['ivory'], bevel=.002)
            s.collider((0, .216, .949), (.9, .372, 1.898))
            for sign in [-1, 1]:
                s.box((sign*.44, .214, 1.35), (.02, .385, 1.099), m['ivory'])
                s.box((sign*.216, .013, .353), (.427, .03, .541), m['ivory'], bevel=.007)
                _handle(s, sign*.035, -.003, .449)
                s.box((sign*.216, .011, .71), (.426, .037, .154), m['ivory'], bevel=.005)
                _handle(s, sign*.216, -.007, .70, .101, False)
                s.rod((sign*.216, -.007, .75), (sign*.216, -.012, .75), .011, 'steel', detail=1)
            s.box((0, .205, .043), (.9, .388, .079), m['ivory'])
            for h in [.799, 1.158, 1.526, 1.896]:
                s.box((0, .215, h), (.892, .387, .019), m['ivory'], bevel=.002)
            for j in range(3):
                z = [.809, 1.168, 1.536][j]
                x0 = -.390 if (j+i)%2 else .055
                for k in range(rng.randint(3, 5)):
                    x = x0+.068*k
                    z1 = z+rng.uniform(.286, .323)
                    mat = rng.choice([m['blue'], m['blue'], m['gray'], m['green'], m['orange']])
                    s.box((x, .210, (z1+z)*.5), (.064, .244, z1-z), mat, bevel=.002)
                    s.box((x, .087, z1-.108), (.045, .003, .14), 'paper')
                    s.rod((x, .087, z+.045), (x, .083, z+.045), .013, _AL, detail=1)
                    s.rod((x, .083, z+.045), (x, .081, z+.045), .008, m['black'], detail=1)
                x = .219 if x0<0 else -.219
                if science and j==1:
                    for k in range(2):
                        tangram(s, (x, .187, z+k*.018), .04*k, active=False)
                else:
                    for k in range(3+j):
                        s.box((x, .214, z+.017+k*.034), (.321, .232, .034),
                              rng.choice([m['blue'], m['ivory'], 'paper', m['red']]),
                              rz=rng.uniform(-.12, .12), bevel=.003)
            for sign in [-1, 1]:
                with s.actor('lab_glass%d_%s'%(i, sign), 'hinge', (sign*.436, .008, 1.348),
                             angle=sign*1.52, label='玻璃柜门'):
                    x = -sign*.217
                    s.collider((x, 0, 0), (.428, .024, 1.068))
                    for k in [-1, 1]:
                        s.box((x+.184*k, 0, 0), (.058, .027, 1.068), m['ivory'], bevel=.003)
                        s.box((x, 0, .498*k), (.313, .027, .072), m['ivory'], bevel=.002)
                    s.box((x, 0, 0), (.313, .004, .926), m['pane'])
                    _handle(s, x-sign*.184, -.013, -.03)
                    if sign>0:
                        s.rod((x-sign*.184, -.014, .084), (x-sign*.184, -.023, .084),
                              .012, 'chrome')
            s.box((0, -.008, 1.905), (.101, .008, .022), m['gray'], detail=1)


def _monitor(s, m, key, tex, angle, label):
    """Pillar, cable chase and 21 inch panel. Local origin at the base."""
    s.box((0, 0, .011), (.223, .154, .019), m['black'], bevel=.009)
    s.box((0, .034, .123), (.055, .042, .221), m['edge'], bevel=.007)
    s.box((0, .024, .233), (.124, .043, .138), m['black'], bevel=.008)
    s.box((0, .048, .234), (.219, .018, .064), m['edge'], bevel=.004, detail=1)
    with s.group((0, 0, .25), rot=(angle, 0, 0)):
        s.box((0, 0, 0), (.481, .039, .286), m['black'], bevel=.008, hit=True)
        s.box((0, -.0196, -.132), (.474, .003, .017), m['edge'], bevel=.001)
        with s.actor(key, 'toggle', (0, -.0207, .005), label=label, mode='screen', on=True):
            s.panel((0, 0, 0), .459, .258, tex)
            s.box((.211, -.0005, -.137), (.009, .0014, .002), m['led'])
        s.box((0, -.0218, -.132), (.036, .001, .005), _AL, detail=1)
        for k in (-1, 1):
            for j in range(4):
                s.box((k*.151, .020, .078+.008*j), (.113, .003, .003), _RUB, detail=1)
    s.path([(-.058, .048, .184), (-.041, .063, .115), (-.016, .070, .048),
            (-.066, .086, .005), (-.149, .074, .001)], .0035, _RUB, n=6, detail=1)


def _controls(s, m, rng, width, number=0):
    # Two grommets take the cables through the desk into the tray below.
    mx = min(.235, width*.5-.087)
    kx = mx-.292
    ka = rng.uniform(-.083, .07)
    ky = rng.uniform(-.147, -.107)
    for gx in (-.156, mx):
        s.rod((gx, .18, -.001), (gx, .18, .002), .024, m['edge'], n=16)
        s.rod((gx, .18, .002), (gx, .18, .0023), .016, _RUB, n=16)
        s.torus((gx, .18, .002), .021, .0015, m['gray'], n=15, m=4, detail=1)
    with s.group((kx, ky, 0), ka):
        s.box((0, 0, .009), (.403, .145, .018), m['black'], bevel=.006)
        s.panel((0, 0, .0184), .399, .141, m['keyboard'], rot=_UP)
        # Relief along the six key rows, visible at table-height.
        for j in range(6):
            s.box((-.001, -.059+j*.022, .0187), (.391, .0012, .001),
                  _RUB, bevel=.0003, detail=2)
    dx, dy = kx-.086*cos(ka)-.070*sin(ka), ky-.086*sin(ka)+.070*cos(ka)
    bend = rng.uniform(-.014, .007)
    s.path(arc((dx, dy, .011), (dx+.01, dy+.041,.005), (-.158+bend,.07,.0025), 6)+
           arc((-.158+bend,.081,.0025),(-.164+bend,.16,.009),(-.156,.18,.001), 6),
           .0024, _RUB, n=6)
    s.box((mx, -.116, .0016), (.147, .183, .0032), m['pad'], bevel=.0015)
    x, y = mx+rng.uniform(-.023, .018), rng.uniform(-.152, -.081)
    a = rng.uniform(-.28, .24)
    with s.group((x, y, .003), a):
        s.ball((0, 0, .0175), (.029, .052, .018), m['edge'], n=12)
        s.box((0, .035, .027), (.0015, .033, .003), _RUB, detail=1)
        s.rod((-.004, .020, .032), (.004, .020, .032), .009, _RUB, n=10, detail=1)
    t = rng.uniform(-.046, .044)
    s.path(arc((x-.046*sin(a), y+.046*cos(a),.016), (x-.079*sin(a), -.014,.0022),
               (mx+t,.032,.0035), 6)+arc((mx+t,.042,.0035),(mx+t*1.6,.148,.006),
               (mx,.18,.001),9),.0023,m['cord'],n=6)
    if number:
        # One shared number atlas, including the front edge of each workstation.
        with s.group((width*.5-.047,.067,.0005),rot=_UP):
            _number_tag(s, m, number, .055)
        with s.group((-width*.5+.067,-.257,-.02)):
            _number_tag(s, m, number, .044)
        # A small stack of work sheets or an unbranded notebook.
        if number%5 in (1, 2, 4):
            with s.group((-.249, .087, 0), .087*sin(number)):
                _book(s, m, .117, .155, 'lessonpaper', number)
        elif number%4==0:
            s.box((-.225, .104, .001), (.067,.069,.002),m['sticky'],rz=-.13,bevel=.001)
            for j in range(3):
                s.box((-.232, .118-j*.011,.0022),(.035-j*.006,.001,.0004),
                      m['blue'],rz=-.13,detail=1)


def _number_tag(s, m, number, width):
    x, y = number%8/8, 1-(number//8+1)/8
    verts = [(-width*.5,0,-width*.25),(width*.5,0,-width*.25),
             (width*.5,0,width*.25),(-width*.5,0,width*.25)]
    s.mesh(verts,[(0,1,2,3)],m['labels'],uv=[(x,y),(x+.125,y),(x+.125,y+.125),(x,y+.125)])


def _book(s, m, w, d, face, number):
    thick = .009 + .002*(number%3)
    col = (m['teal'] if 'teal' in m else m['blue']) if number%2 else m['orange']
    s.box((0,0,thick*.5), (w,d,thick), col, bevel=.002)
    s.box((.002,0,thick*.5), (w-.002,d-.002,thick-.0025), 'paper', bevel=.001)
    s.panel((0,0,thick+.00025),w-.002,d-.002,m[face],rot=_UP)
    s.box((-w*.5, 0, thick*.5), (.006,d,thick+.0009), col, bevel=.002)
    if number%2:
        x = .044*w
        s.rod((x,-d*.382,thick+.005), (x+w*.201,d*.287,thick+.005), .004, m['blue'], n=8)
        s.rod((x+w*.201,d*.287,thick+.005), (x+w*.231,d*.37,thick+.005),
              .004, _AL, r2=.0006, n=8, detail=1)


def _headphones(s, m):
    # Headband rests over the monitor edge, with a slim dangling cable.
    s.path([(-.183,-.061,.251),(-.184,-.054,.329)]+
           arc((-.184,-.053,.349),(-.186,-.049,.422),(-.187,.005,.422),8)+
           arc((-.187,.012,.422),(-.19,.077,.422),(-.19,.078,.344),8)+
           [(-.191,.081,.251)], .0095,m['black'],n=9)
    for y in [-.072,.087]:
        s.ball((-.19,y,.251),(.049,.022,.055),m['black'],n=14)
        y2 = y+(-.019 if y<0 else .019)
        s.rod((-.19,y,.251),(-.19,y2,.251),.039,m['edge'],n=15)
        s.torus((-.19,y2,.251),.029,.003,m['red'],rot=(_HALF,0,0),n=20,m=6)
    s.path(arc((-.184,.091,.203),(-.184,.119,.023),(-.146,.076,.003),12),
           .0025,m['cord'],n=6)


def _tower(s, m):
    # Narrow vertical case on an individual shelf.
    s.box((0, 0, .104), (.157, .394, .024), m['frame'], bevel=.005)
    s.box((0, .001, .305), (.136, .366, .378), m['black'], bevel=.006, hit=True)
    s.box((0, -.185, .317), (.127, .007, .343), m['edge'], bevel=.003)
    s.box((0, -.19, .45), (.108, .004, .029), _RUB, detail=1)
    s.rod((.031, -.186, .390), (.031, -.194, .390), .014, _AL, detail=1)
    for j in range(6):
        s.box((0, -.190, .190+j*.017), (.095, .003, .008), _RUB, detail=1)


def _stool(s, m, p, angle, mobile='', science=False):
    # Gray painted square tubing and a lacquered seat, matching the class photos.
    x, y, z = p
    with (s.actor('lab_stool'+mobile, 'prop', (x, y, z+.247), rz=angle,
                  label='方凳', mass=3.2, friction=.62, restitution=.07)
          if mobile else s.group((x, y, z+.245), angle)):
        s.box((0, 0, .17), (.316, .290, .029), 'maple' if science else m['blue'],
              bevel=.012, hit=bool(mobile))
        if not mobile:
            s.collider((0, 0, -.032), (.307, .28, .426))
        for a in (-1, 1):
            for b in (-1, 1):
                pt = (a*.119, b*.104, -.043)
                s.box(pt, (.024, .024, .398), m['frame'], bevel=.002, hit=bool(mobile))
                s.box((pt[0], pt[1], -.236), (.027, .027, .018), _RUB, detail=1)
            s.box((a*.119, 0, -.126), (.021, .210, .021), m['frame'])
            s.box((0, a*.104, -.096), (.234, .021, .021), m['frame'])
            s.box((0, a*.104, .136), (.234, .023, .035), m['frame'], detail=1)


def _computer_bank(s, m, rng, width, count, row, side):
    h = .714
    pitch = width/count
    s.box((0, 0, h-.018), (width, .507, .036), m['top'], bevel=.005, hit=True)
    s.box((0, -.251, h-.021), (width-.006, .010, .023), m['frame'], bevel=.003)
    s.box((0, .213, .458), (width-.014, .022, .425), m['frame'], bevel=.003, hit=True)
    s.box((0, .233, h-.104), (width, .044, .066), m['gray'], bevel=.004)
    for k in range(count+1):
        x = (k-count*.5)*(width-.024)/count
        s.box((x, .005, .359), (.023, .452, .638), m['frame'], bevel=.004, hit=True)
        for sign in [-1, 1]:
            s.box((x, sign*.177, .021), (.036, .064, .042), m['gray'], bevel=.008)
    states = ('lesson','sketch','desktop','violet','bloom','idle',
              'desktop','bloom','sketch','lesson','saving','violet',
              'saving','sketch','idle','desktop','lesson','bloom',
              'sketch','lesson','bloom','violet','desktop','saving',
              'desktop','idle','lesson','sketch','bloom','lesson',
              'saving','bloom','violet','desktop','lesson','sketch')
    for k in range(count):
        x = (k+.5-count*.5)*pitch
        number = row*count*2+side*count+k+1
        with s.group((x, 0, 0)):
            with s.group((-pitch*.5+.109, -.012, 0)):
                _tower(s, m)
            with s.group((0, 0, h)):
                with s.group((rng.uniform(-.006, .006), .108, 0), rng.uniform(-.024, .024)):
                    _monitor(s, m, 'lab_pc%02d'%number,
                             m[states[(number-1)%len(states)]],
                             rng.uniform(-.104, -.035), '%02d 号电脑'%number)
                    if number in (3, 8, 17, 24, 31):
                        _headphones(s, m)
                _controls(s, m, rng, pitch, number)
            # Keep the middle seats reachable. Most stools tuck between the tower and
            # the crossbar, with a few pulled out at the ends of the banks.
            mobile = row==0 and side==1 and k==0
            outer = (k==0 if side==0 else k==count-1)
            out = mobile or (outer and (row>0 or side)) or (row==0 and side==1 and k==2)
            sy = rng.uniform(-.445, -.374) if out else rng.uniform(-.077, -.018)
            _stool(s, m, (.079,sy,0), rng.uniform(-.12, .12), 'pc' if mobile else '')


def _console(s, m, rng):
    """Teacher faces the class, so the controls are rotated by pi in the caller."""
    h = .82
    width = 1.54
    s.box((0, 0, h-.022), (width, .714, .044), 'oak', bevel=.01, hit=True)
    s.box((0, .290, .449), (width-.09, .052, .654), m['frame'], bevel=.008, hit=True)
    for sign in [-1, 1]:
        s.box((sign*.705, 0, .402), (.045, .648, .761), m['enamel'], bevel=.008, hit=True)
        s.box((sign*.705, 0, .024), (.062, .655, .048), _RUB, bevel=.008)
    s.box((.485, 0, .408), (.419, .60, .735), m['frame'], bevel=.008, hit=True)
    s.box((.479, -.308, .402), (.393, .029, .69), m['enamel'], bevel=.006)
    _handle(s, .351, -.322, .549)
    for i in range(5):
        s.box((.480, -.323, .166+i*.026), (.236, .007, .012), m['gray'], detail=1)
    with s.actor('lab_drawer', 'slide', (-.198, -.324, .675),
                 delta=[0, -.244, 0], label='讲台抽屉'):
        s.box((0, 0, 0), (.912, .029, .168), m['enamel'], bevel=.004, hit=True)
        s.box((0, .238, -.07), (.876, .464, .016), m['frame'], hit=True)
        for sign in [-1, 1]:
            s.box((sign*.434, .237, -.005), (.014, .448, .13), m['frame'])
        s.box((0, .465, -.005), (.884, .014, .13), m['frame'])
        _handle(s, 0, -.013, 0, .171, False)
        s.box((-.19, .161, -.041), (.278, .21, .042), 'paper', rz=.092)
        s.box((-.19, .161, -.017), (.279, .21, .005), m['blue'], rz=.092)
    with s.group((-.21, .107, h)):
        _monitor(s, m, 'lab_pc00', m['lesson'], -.088, '教师电脑')
    with s.group((-.212, -.051, h)):
        _controls(s, m, rng, .78)
    # A small monochrome printer with its paper exit and tilted display.
    with s.group((.473, .048, h)):
        s.box((0, 0, .116), (.379, .363, .232), m['enamel'], bevel=.021, hit=True)
        s.box((0, -.17, .14), (.296, .063, .077), m['edge'], bevel=.005)
        s.box((0, -.193, .10), (.289, .147, .015), m['frame'], bevel=.005)
        s.box((-.011, -.203, .112), (.209, .140, .008), 'paper', rz=.012)
        s.box((0, .036, .234), (.36, .27, .017), m['frame'], bevel=.004)
        with s.group((.066, -.135, .227), rot=(.438, 0, 0)):
            s.box((0, 0, 0), (.18, .088, .031), m['edge'], bevel=.005)
            s.box((-.028, 0, .016), (.097, .056, .003), m['lens'])
            s.rod((.056, .006, .016), (.056, .006, .023), .014, m['led'])
    _stool(s, m, (-.201, -.536, 0), -.114)


def _layout(room, maxspan=2.355):
    """The edge next to the corridor doors and the centre lane stay clear."""
    w = room['w']
    left = .43
    right = 1.04
    aisle = .96
    width = min(maxspan, (w-left-right-aisle)*.5)
    left += max(0., (w-left-right-2*width-aisle)*.38)
    return (left+width*.5, w-right-width*.5), width


def computer(s, room):
    """Paired banks with individual display power and an open centre aisle."""
    m = _materials(s, False)
    rng = Random(str(room['id'])+'computers')
    _front(s, room, m, False)
    _rear_cabinets(s, room, m, False)
    d = room['d']
    columns, span = _layout(room, 2.68)
    count = 4 if span>=2.54 else 3 if span>=1.88 else 2
    rows = min(5, max(2, int((d-3.35)/1.13)+1))
    dy = (d-3.35)/(rows-1)
    for row in range(rows):
        for side, x in enumerate(columns):
            with s.group((x, 1.39+row*dy, 0), name='lab_station'):
                _computer_bank(s, m, rng, span, count, row, side)
    with s.group((columns[0], d-.987, 0), pi, name='lab_console'):
        _console(s, m, rng)


def _cell(s, m, x, sign, h):
    """One cylindrical cell. Positive button points along sign*Y."""
    s.rod((x, -.039*sign, h), (x, .029*sign, h), .0145, m['blue'], n=16)
    s.rod((x, .029*sign, h), (x, .040*sign, h), .0145, m['orange'], n=16)
    s.rod((x, .040*sign, h), (x, .043*sign, h), .0052, 'chrome')
    s.rod((x,-.039*sign, h), (x,-.040*sign, h), .0126, _AL)
    # Thin painted +/- marks following the top of the cell.
    for polarity in (-1, 1):
        y = polarity*sign*.024
        s.box((x,y,h+.0146),(.010,.002,.0006),'paper',detail=1)
        if polarity>0:
            s.box((x,y,h+.0146),(.002,.010,.0006),'paper',detail=1)


def _circuit(s, m, tag):
    """Physical series path from the right-hand positive contact to the lamp."""
    from .common import profile
    s.box((0, 0, .010), (.318, .181, .020), 'maple', bevel=.006, hit=True)
    s.box((-.10, 0, .026), (.086, .102, .012), m['black'], bevel=.003)
    for x in (-.141, -.10, -.059):
        s.box((x, 0, .038), (.004, .101, .022), m['edge'], bevel=.001)
    for side in (-1, 1):
        s.box((-.10, .049*side, .04), (.084, .004, .025), m['black'], bevel=.001)
        x = -.10+side*.018
        _cell(s, m, x, side, .046)
        # Nickel straps press against the raised cap and the flat negative end.
        for pos, y in [(1, .044), (-1, -.041)]:
            s.box((x, y*side, .046),(.018,.0024,.017),'chrome',bevel=.0006)
            if pos<0:
                s.rod((x, y*side, .046), (x,-.046*side,.046), .006, _AL, detail=1)
    # Front bridge joins the left positive button to the right cell's negative.
    s.path([(-.118,-.044,.046),(-.118,-.046,.046),(-.082,-.046,.046),
            (-.082,-.041,.046)],.0025,'brass',n=7)
    # Separate insulated connections from the two remaining cell terminals.
    pos, neg = (-.082,.065,.029), (-.119,-.066,.029)
    s.path([(-.082,.044,.046),(-.082,.055,.043),pos],.0028,m['red'],n=7)
    s.path([(-.118,.041,.046),(-.118,.054,.045),(-.141,.055,.036),
            (-.148,.045,.028),(-.148,-.051,.026),(-.139,-.063,.027),neg],.0028,_RUB,n=7)
    sw1,sw2 = (-.008,.053,.029), (.056,.053,.029)
    lamp1,lamp2 = (.104,.044,.029), (.104,-.044,.029)
    for x, y, z in (pos,neg,sw1,sw2,lamp1,lamp2):
        s.rod((x,y,.02), (x,y,.034),.0062,'brass',n=10)
        s.rod((x,y,.034),(x,y,.037),.0077,'brass',n=6)
        s.box((x,y,.0372),(.009,.0013,.0006),m['edge'],detail=1)
    # Each switch post has a separate lug, and each socket post its own contact.
    for k in (-1,1):
        s.box((.024+k*.025,.053,.028),(.016,.008,.003),'brass',bevel=.0008)
        s.box((.104,k*.039,.027),(.009,.023,.004),'brass',bevel=.0008)
    s.path(arc(pos,(-.051,.084,.056),sw1,9),.0032,m['red'],n=7)
    s.path(arc(sw2,(.089,.08,.051),lamp1,8),.0032,m['red'],n=7)
    s.path(arc(lamp2,(.071,-.082,.031),(.019,-.069,.025),7)+
           arc((.013,-.068,.025),(-.059,-.048,.029),neg,8),.0032,_RUB,n=7)
    profile(s,(.104,0,0),[(.035,.020),(.038,.022),(.038,.031),(.035,.034),
                           (.023,.034),(.020,.038),(.017,.054)],'ceramic',n=22)
    for j in range(3):
        s.rod((.104,0,.054+j*.004),(.104,0,.058+j*.004),.015+j%2*.002,'brass',n=16)
    with s.actor('lab_bulb'+tag,'toggle',(.024,.053,.044),
                 label='实验电路',mode='screen',on=tag not in ('01','20')):
        s.box((0,0,-.007),(.043,.041,.034),m['black'],bevel=.004)
        s.rod((0,0,.009),(0,0,.016),.016,m['edge'],n=16)
        s.rod((0,0,.015),(0,0,.022),.013,m['red'],r2=.012,n=16)
        s.rod((0,0,.022),(0,0,.0226),.0035,m['led'],n=10)
        # A gently rounded frosted envelope on a screw base.
        profile(s,(.080,-.053,.022),[(.012,0),(.012,.008),(.014,.013),(.02,.02),
                   (.024,.027),(.026,.036),(.025,.043),(.022,.050),(.017,.056),
                   (.011,.059),(.005,.061),(.001,.0615)],m['lamp'],n=22)
    s.collider((.104,0,.074),(.05,.05,.109))


def _microscope(s, m, tag):
    """Student microscope with a fixed head, three objectives and a rack-focus stage."""
    s.box((0, .01, .021), (.163, .222, .041), m['enamel'], bevel=.019, hit=True)
    s.box((0, .01, .005), (.157, .217, .010), _RUB, bevel=.004)
    s.rod((0, -.037, .041), (0, -.037, .055), .038, m['edge'], n=18)
    s.rod((0, -.037, .055), (0, -.037, .058), .029, m['lens'], n=18)
    # The broad cast bow is extruded through the sagittal plane, side faces meet at x=±23mm.
    outline = [(.045, .032), (.117, .032), (.112, .211), (.105, .238), (.086, .265),
               (.061, .281), (-.01, .281), (-.01, .24), (.04, .24), (.061, .226),
               (.068, .209), (.068, .139), (.046, .097)]
    n = len(outline)
    verts = [(x, y, z) for x in (-.023, .023) for y, z in outline]
    faces = [[j, (j+1)%n, (j+1)%n+n, j+n] for j in range(n)]
    strips = [(0,1,12), (12,1,11), (1,2,11), (2,10,11), (2,3,10), (3,9,10),
              (3,4,9), (4,8,9), (4,5,8), (5,6,8), (6,7,8)]
    faces += [list(reversed(t)) for t in strips]+[[j+n for j in t] for t in strips]
    s.mesh(verts, faces, m['enamel'])
    # Fixed dovetail, bow, objective housing and eyepiece. Leave the stage clear.
    s.box((0,.055,.152),(.048,.012,.124),m['gray'],bevel=.002)
    s.box((0,.046,.152),(.026,.009,.119),_AL,bevel=.001,detail=1)
    s.collider((0,.093,.146),(.046,.05,.208))
    s.collider((0,.033,.257),(.046,.078,.042))
    s.collider((0,-.032,.251),(.075,.076,.089))
    s.collider((0,-.084,.332),(.041,.042,.114),rot=(.75,0,0))
    with s.actor('lab_focus'+tag, 'slide', (0,-.037,.13),
                 label='显微镜调焦', delta=[0,0,-.016]):
        _stage(s,m)
        s.collider((0,.015,0),(.143,.154,.014))
        # Clicking either knurled wheel operates the same rack as the stage.
        for sign in (-1, 1):
            s.rod((sign*.012,.110,.05),(sign*.048,.110,.05),.028,m['black'],n=24)
            s.rod((sign*.048,.110,.05),(sign*.06,.110,.05),.017,m['gray'],n=20)
            s.collider((sign*.042,.11,.05),(.035,.053,.053))
            for j in range(15):
                a = 2*pi*j/15
                y,z = .11+.028*cos(a),.05+.028*sin(a)
                s.rod((sign*.031,y,z),(sign*.048,y,z),.0012,m['edge'],n=5,detail=1)
    with s.group((0,-.037,.261)):
        s.rod((0,0,-.036),(0,0,.037),.037,m['enamel'],r2=.033,n=24)
        # Offset nosepiece. The active objective, specimen, condenser and light
        # share x=0, y=-37 mm. The parked barrels face away from the optical axis.
        s.rod((0,.021,-.054),(0,.021,-.033),.043,m['edge'],r2=.034,n=24)
        s.torus((0,.021,-.05),.042,.002,m['gray'],n=24,m=5)
        for side,color in [(0,m['orange']),(-1,m['red']),(1,m['blue'])]:
            x0,y0 = .021*side,.034*abs(side)
            dx,dy = .019*side,.014*abs(side)
            dz = -.055 if not side else (-.034 if side<0 else -.046)
            def at(t):
                return (x0+t*dx,y0+t*dy,-.053+t*dz)
            s.rod(at(0),at(.20),.013,m['gray'],n=16)
            s.rod(at(.16),at(.88),.0113,_AL,n=16)
            s.rod(at(.63),at(.72),.0118,color,n=16)
            s.rod(at(.87),at(1.),.0096,m['black'],r2=.0068,n=14)
            s.rod(at(1.),at(1.01),.0048,m['lens'],n=12,detail=1)
        s.rod((0,0,.019),(0,-.051,.075),.024,m['enamel'],n=18)
        s.rod((0,-.047,.071),(0,-.077,.103),.018,m['black'],n=18)
        s.rod((0,-.073,.099),(0,-.084,.111),.023,_RUB,n=18)
        s.rod((0,-.084,.111),(0,-.085,.112),.012,m['lens'])


def _stage(s,m):
    """Perforated specimen stage, glass slide, spring clips and substage lens."""
    corners=[(-.0715,-.062),(.0715,-.062),(.0715,.092),(-.0715,.092)]
    outer=[]
    for j,(x,y) in enumerate(corners):
        u,v=corners[(j+1)%4]
        outer.extend((x+(u-x)*k/8,y+(v-y)*k/8) for k in range(8))
    inner=[(.013*x/(x*x+y*y)**.5,.013*y/(x*x+y*y)**.5) for x,y in outer]
    n=len(outer)
    verts=[(x,y,h) for h in (-.007,.007) for x,y in outer+inner]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i+n,j+n,j,i), (2*n+i,2*n+j,3*n+j,3*n+i),
                      (i,j,j+2*n,i+2*n),(n+j,n+i,3*n+i,3*n+j)])
    s.mesh(verts,faces,m['black'])
    s.box((0,.086,-.001),(.061,.022,.022),m['edge'],bevel=.002)
    # A glass slide, a thin specimen and a cover slip, all centred over the aperture.
    s.box((0,0,.0077),(.076,.026,.0014),m['pane'],bevel=.0004)
    s.box((-.029,0,.0085),(.016,.025,.0002),'paper')
    s.ball((0,0,.00854),(.005,.003,.00023),m['teal'],n=14)
    s.box((0,0,.0088),(.018,.018,.00022),m['pane'])
    for sign in (-1,1):
        x = sign*.042
        s.rod((x,.056,.007),(x,.056,.013),.006,'chrome',n=12)
        s.path([(x,.056,.011),(x,.032,.013),(sign*.032,.009,.010),
                (sign*.029,-.004,.010)],.002,'chrome',n=6)
    s.rod((0,0,-.036),(0,0,-.009),.022,m['edge'],r2=.017,n=18)
    s.rod((0,0,-.038),(0,0,-.035),.014,m['lens'],n=18)
    s.rod((0,0,-.009),(0,0,-.006),.012,m['lens'],n=18)
    s.torus((0,0,-.027),.021,.002,m['gray'],n=20,m=5)
    s.rod((.012,-.014,-.027),(.033,-.036,-.027),.0023,m['gray'])


def _magnifier(s, m):
    with s.actor('lab_magnifier', 'prop', (0, 0, .014), label='放大镜', mass=.12,
                 restitution=.09, friction=.56):
        s.torus((0, .033, 0), .052, .006, m['edge'], n=24, m=6)
        s.ball((0, .033, 0), (.048, .048, .006), m['pane'], n=18)
        s.rod((0, -.023, 0), (0, -.044, 0), .008, _AL)
        s.rod((0, -.037, 0), (0, -.142, 0), .011, m['blue'], r2=.013, n=12)
        s.collider((0, .033, 0), (.096, .096, .013))
        s.collider((0, -.079, 0), (.023, .124, .022))


def _rack(s, m):
    """Wooden rack and colour-stoppered sample tubes."""
    for h in [.007, .078]:
        s.box((0, 0, h), (.239, .067, .014), 'maple', bevel=.003)
    for k in (-1, 1):
        s.box((k*.111, 0, .044), (.012, .062, .069), 'maple', bevel=.002)
    for j in range(5):
        x = (j-2)*.039
        s.rod((x, 0, .022), (x, 0, .147), .0124, m['pane'], n=12)
        s.ball((x, 0, .023), (.012, .012, .012), m['pane'], n=10, detail=1)
        s.rod((x, 0, .022), (x, 0, .049+.009*((j+1)%3)), .0105, m['sky'], n=12)
        s.rod((x, 0, .139), (x, 0, .151), .014,
              [m['blue'], m['orange'], m['red'], m['blue'], m['teal']][j])
        s.torus((x, 0, .085), .0135, .002, 'oak', n=12, m=5, detail=1)
    s.collider((0, 0, .076), (.235, .065, .152))


def _notes(s, m, p, angle):
    with s.group(p, angle):
        s.box((0, 0, .002), (.168, .232, .004), 'paper', bevel=.001)
        s.box((.004, -.004, .001), (.172, .239, .002), m['frame'], rz=.056, bevel=.001)
        s.box((.003, .108, .005), (.056, .019, .005), _AL, bevel=.002)
        s.box((.001, .116, .0075), (.041, .008, .002), m['gray'], bevel=.001, detail=1)
        s.panel((0, 0, .0043), .164, .227, m['sheet'], rot=_UP)
        s.rod((.101, -.079, .004), (.103, .065, .004), .004, m['orange'], n=6)
        s.rod((.103, .065, .004), (.103, .078, .004), .004, 'maple', r2=.0004, n=6, detail=1)
        s.rod((.101, -.078, .004), (.101, -.089, .004), .0043, m['red'], n=8, detail=1)


def _bench(s, m, rng, span, tag):
    h = .743
    s.box((0, 0, h-.019), (span, .807, .038), m['slate'], bevel=.008, hit=True)
    s.box((0, 0, h-.091), (span-.16, .699, .106), m['enamel'], bevel=.006)
    for k in [-1, 1]:
        x = (span*.5-.108)*k
        s.box((x, 0, .338), (.093, .673, .535), m['teal'], bevel=.014, hit=True)
        s.box((x, 0, .061), (.141, .692, .066), m['frame'], bevel=.024)
        for sign in (-1, 1):
            s.rod((x, sign*.261, 0), (x, sign*.261, .03), .044, _RUB, n=10)
            s.box((x, sign*.337, .535), (.064, .006, .015), m['frame'], bevel=.002, detail=1)
        s.box((0, k*.215, .179), (span-.184, .041, .045), m['frame'], bevel=.005)
    s.box((0, 0, .438), (span-.18, .035, .337), m['frame'], bevel=.003)
    for sign in (-1, 1):
        for j in [-1, 0, 1]:
            x = j*span/3
            s.box((x, .352*sign, .648), (span/3-.124, .015, .086), m['frame'], bevel=.006)
            s.box((x, .362*sign, .656), (.115, .012, .021), m['gray'], bevel=.005)
            _stool(s, m, (x+rng.uniform(-.029, .029), sign*rng.uniform(.501, .553), 0),
                   rng.uniform(-.15, .15), 'sc' if tag=='01' and j==-1 and sign==-1 else '', True)
    with s.group((rng.uniform(-.05, .05), -.014, h), rng.uniform(-.179, .129)):
        _circuit(s, m, tag)
    if tag in ('00', '11', '20'):
        with s.group((span*.308, .06, h), rng.uniform(-.46, -.24)):
            _microscope(s, m, tag)
    if tag in ('01', '10', '21'):
        with s.group((-.306*span, .091, h), rng.uniform(-.13, .21)):
            _rack(s, m)
    _lab_supplies(s, m, span, tag, h)
    if tag=='01':
        with s.group((.325*span, -.159, h), -.4):
            _magnifier(s, m)
    for side in [-1, 1]:
        _notes(s, m, (side*.164*span, side*.211, h), rng.uniform(-.11, .11)+(pi if side>0 else 0))


def _wash(s, m, kind):
    """Sink surround, recessed ceramic bowl and swivelling stainless spout."""
    s.box((0, 0, -.156), (.415, .358, .026), 'ceramic', bevel=.011)
    for sign in (-1, 1):
        s.box((sign*.204, 0, -.074), (.024, .362, .166), 'ceramic', bevel=.009)
        s.box((0, sign*.177, -.074), (.428, .025, .166), 'ceramic', bevel=.009)
    s.rod((0, 0, -.143), (0, 0, -.137), .029, _AL, n=20)
    for j in range(6):
        x, y = .018*cos(j*pi/3), .018*sin(j*pi/3)
        s.rod((x, y, -.137), (x, y, -.136), .0035, _RUB, n=8, detail=1)
    s.rod((0, .234, 0), (0, .234, .016), .037, 'chrome', n=18)
    s.rod((0, .234, .015), (0, .234, .043), .023, 'chrome', n=18)
    s.collider((0,.234,.021),(.047,.047,.042))
    with s.actor('lab_faucet'+kind, 'hinge', (0, .234, .111), angle=.66, label='实验台水龙头', water='lab', outlet=[0,-.178,.055], bowl=[0,-.234,-.254], radius=.0065, lpm=8.6, temperature=18):
        s.rod((0,0,-.068),(0,0,.002),.023,'chrome',n=18)
        s.rod((0,0,-.043),(.049,0,-.043),.021,'chrome')
        s.rod((.048,0,-.043),(.048,0,.046),.008,m['blue'])
        s.collider((0,0,.031),(.031,.031,.196))
        s.collider((0,-.089,.195),(.026,.143,.034))
        s.collider((0,-.178,.097),(.029,.029,.082))
        pts = [(0, 0, 0), (0, 0, .123)]
        pts.extend((0, -.089*(1-cos(j*pi/14)), .123+.089*sin(j*pi/14)) for j in range(1, 15))
        pts.append((0, -.178, .077))
        s.path(pts, .013, 'chrome', n=12)
        s.rod((0, -.178, .056), (0, -.178, .091), .017, _AL, n=16)
        s.rod((0, -.178, .055), (0, -.178, .058), .011, _RUB, n=12)
        from waterworks import tap_detail
        tap_detail(s,(0,-.178,.055),.017)


def _demo(s, m):
    # Inset sink has a physical opening, so objects can fall into the bowl.
    h = .854
    s.box((0, 0, .352), (2.385, .654, .675), m['enamel'], bevel=.016, hit=True)
    s.box((0, 0, .05), (2.346, .617, .10), m['gray'], bevel=.004)
    s.box((-.35, .312, .737), (1.69, .023, .164), m['frame'], bevel=.006)
    s.collider((-.35, .2, .737), (1.69, .207, .164))
    for x in (-1.18, -.36, .458):
        s.box((x, 0, .737), (.019, .624, .164), m['frame'])
    for sign in (-1, 1):
        s.box((.844, .306*sign, .739), (.675, .034, .165), m['enamel'], bevel=.006)
    s.box((1.176, 0, .739), (.034, .612, .165), m['enamel'], bevel=.006)
    s.box((-.342, 0, h-.019), (1.783, .742, .038), m['slate'], bevel=.005, hit=True)
    s.box((1.108, 0, h-.019), (.25, .742, .038), m['slate'], bevel=.005, hit=True)
    for sign in [-1, 1]:
        s.box((.766, sign*.274, h-.019), (.434, .193, .038), m['slate'], bevel=.003, hit=True)
        s.collider((.766, sign*.177, h-.077), (.428, .025, .166))
        s.collider((.766+sign*.204, 0, h-.077), (.024, .362, .166))
    with s.group((.766, 0, h)):
        _wash(s, m, 'demo')
        s.camera('experiment',(.317,-.635,+.565),(.014,.039,+.04),39,ev=1.6,aperture=6.3)
        s.camera('jet',(-.227,-.276,+.309),(.004,.064,-.012),39,ev=1.57,aperture=5.6)
    # Cabinet fronts and inset handles.
    for j in range(4):
        x = -.886+j*.59
        s.box((x, -.327, .392), (.575, .03, .592), m['teal'], bevel=.008)
        _handle(s, x, -.342, .598, .147, False)
    for j in range(2):
        x = -.771+j*.82
        with s.actor('lab_bin'+str(j), 'slide', (x, -.34, .748),
                     delta=[0, -.242, 0], label='器材抽屉'):
            s.box((0, 0, 0), (.803, .033, .117), m['enamel'], bevel=.006, hit=True)
            _handle(s, 0, -.017, .006, .167, False)
            s.box((0, .211, -.046), (.772, .404, .013), m['frame'])
            for k in [-1, 1]:
                s.box((k*.38, .212, -.006), (.013, .401, .087), m['frame'])
            s.box((0, .412, -.006), (.771, .021, .087), m['frame'])
            for k in range(3):
                s.box((.13*(k-1), .145, -.017), (.116, .182, .044), m['blue'], bevel=.005)
    # The corner rack, an observation slide and a hands-on puzzle.
    with s.group((-.923, .063, h), -.247):
        _microscope(s, m, 'teacher')
    with s.group((-.522, .171, h), .081):
        _rack(s, m)
    with s.group((.187, -.139, h), .039):
        _circuit(s, m, 'teacher')
    tangram(s, (-.529, -.145, h), -.15, tag='lesson')
    for i in range(3):
        tangram(s, (-.180, .154, h+i*.018), .074*(i-1), active=False)


def science(s, room):
    """Six workgroups, demonstration area and storage. No shape depends on room order."""
    m = _materials(s, True)
    rng = Random(str(room['id'])+'science')
    _front(s, room, m, True)
    _rear_cabinets(s, room, m, True)
    d = room['d']
    columns, width = _layout(room)
    offset = d-9.48 if d>12 else 0.
    if offset:
        _collection(s, room, m, rng, columns, offset)
    span = min(width, 2.126)
    rows = min(3, max(1, 1+int((d-4.18)/1.685)))
    for row in range(rows):
        y = offset+1.676+(d-offset-4.267)*row/max(1, rows-1)
        for side, x in enumerate(columns):
            with s.group((x, y, 0), name='lab_bench'):
                _bench(s, m, rng, span, '%d%d'%(row, side))
    with s.group((room['w']*.5-.166, d-1.033, 0), name='lab_demo'):
        _demo(s, m)


def _rock(s, rng, radius, height, mat, crystal):
    n = 6 if crystal else 9
    levels = [(0, 1.), (.73, 1.), (.92, .39)] if crystal else [(0, .74), (.38, 1.), (.81, .69)]
    verts, faces = [], []
    for level, (z, r) in enumerate(levels):
        for i in range(n):
            a = i*2*pi/n + (.13*level if not crystal else 0)
            t = radius*r*(1 if crystal else rng.uniform(.77, 1.13))
            verts.append((t*cos(a)+.21*radius*z, t*sin(a), height*z*rng.uniform(.92, 1.08)))
            if level:
                j = (level-1)*n+i
                k = (level-1)*n+(i+1)%n
                faces.extend([(j, k, j+n), (j+n, k, k+n)])
    verts += [(0, 0, 0), (.29*radius, .07*radius, height)]
    for i in range(n):
        faces.extend([(3*n, (i+1)%n, i), (3*n+1, i+2*n, 2*n+(i+1)%n)])
    s.mesh(verts, faces, mat)


def _planets(s, m):
    s.rod((0, 0, 0), (0, 0, .047), .24, m['edge'], r2=.213, n=40)
    s.rod((0, 0, .04), (0, 0, .329), .024, 'brass', n=20)
    s.torus((0, 0, .047), .196, .004, 'brass', n=36)
    for i in range(24):
        a = pi*i/12
        s.rod((.172*cos(a), .172*sin(a), .048), (.201*cos(a), .201*sin(a), .048),
              .0017 if i%6 else .004, 'brass', n=6, detail=1)
    with s.actor('lab_sun', 'toggle', (0, 0, .332), label='太阳模型灯', mode='screen', on=True):
        sun = _mat(s, 'sun_diffuser', 'ff991f', .79, emit=.65)
        s.ball((0, 0, 0), .119, sun, n=32)
    with s.actor('lab_earth', 'fan', (0, 0, .103), speed=.39, on=True, label='日地月模型'):
        s.rod((0, 0, 0), (.304, 0, 0), .012, 'brass')
        s.rod((.304, 0, 0), (.304, 0, .185), .009, 'brass')
        s.rod((.304, 0, .092), (.379, -.063, .142), .005, 'brass')
        s.rod((.379, -.063, .142), (.379, -.063, .233), .005, 'brass')
        s.ball((.379, -.063, .233), .019, m['ivory'], n=16)
        s.ball((.304, 0, .217), .058, m['blue'], n=24)
        for j, c in enumerate([m['green'], m['teal'], m['green'], m['teal']]):
            a = j*pi/2+.16
            s.ball((.304+.047*cos(a), .047*sin(a), .217+.016*(-1)**j),
                   (.013, .024, .026), c, rot=(.16, -.17, a), n=10)
        s.rod((.277, 0, .155), (.335, 0, .289), .0027, _AL)
        s.torus((.304, 0, .217), .061, .0014, m['ivory'], rot=(0, .409, 0), n=28, m=5)


def _molecules(s, m):
    # Three stylised ball-and-stick kits, fixed to removable display stands.
    red, white, black = m['red'], m['enamel'], m['black']
    for i, (color, satellites) in enumerate([
        (red, [((-.115, 0, .089), white), ((.115, 0, .089), white)]),
        (black, [((.098*a, .098*b, .098*c), white)
                 for a, b, c in [(-1, -1, -1), (1, 1, -1), (-1, 1, 1), (1, -1, 1)]]),
        (black, [((-.153, 0, 0), red), ((.153, 0, 0), red)])]):
        with s.group(((i-1)*.524, .042, 0), (-.24 if i==1 else .093)):
            s.rod((0, 0, 0), (0, 0, .029), .129, m['edge'], r2=.12, n=20)
            s.rod((0, 0, .029), (0, 0, .219), .008, _AL)
            with s.group((0, 0, .219)):
                s.ball((0, 0, 0), .073, color, n=18)
                for point, shade in satellites:
                    s.ball(point, .043 if shade==white else .068, shade, n=16)
                    if i==2:
                        for sign in (-1, 1):
                            s.rod((0, 0, sign*.015), (point[0], 0, sign*.015), .008, _AL)
                    else:
                        s.rod((0, 0, 0), point, .012, _AL)
            s.collider((0, 0, .179), (.42, .298, .356))


def _collection(s, room, m, rng, columns, depth):
    """Optional practical-science corner for the deeper, double-size bay."""
    w = room['w']
    with s.group((w*.609, .035, 1.728), pi):
        s.box((0, 0, 0), (3.056, .049, 1.018), _AL, bevel=.011)
        s.panel((0, -.026, 0), 3.02, .981, _tex(s, 'planets'))
    for idx, name in enumerate(['stones', 'sun', 'minerals', 'models']):
        x = columns[idx%2]
        y = depth*(.323 if idx<2 else .76)
        with s.group((x, y, 0), name='lab_gallery'):
            s.box((0, 0, .051), (1.69, .807, .10), m['gray'], bevel=.007)
            s.box((0, 0, .426), (1.812, .882, .688), m['ivory'], bevel=.009, hit=True)
            for side in (-1, 1):
                with s.group((0, 0, 0), pi if side<0 else 0):
                    for j in range(3):
                        s.box((.59*(j-1), -.445, .428), (.58, .024, .631),
                              m['teal'], bevel=.007)
                        _handle(s, .59*(j-1), -.458, .654, .156, False)
            s.box((0, 0, .792), (1.867, .932, .048), 'oak', bevel=.01, hit=True)
            with s.group((0, 0, .816)):
                if name=='sun':
                    _planets(s, m)
                    s.collider((0, 0, .225), (.23, .23, .451))
                elif name=='models':
                    _molecules(s, m)
                else:
                    crystal = name=='minerals'
                    colors = (['9878bc','8cb19d','e7e7dc','b97657','dcb36b','577b8b']
                              if crystal else ['797771','a77652','cdac82','544749','6b6d67','d9cdc5'])
                    for j in range(6):
                        with s.group(((j%3-1)*.548, .197 if j>2 else -.147, 0)):
                            s.box((0, 0, .021), (.413, .276, .042), m['slate'], bevel=.012)
                            s.box((0, -.13, .044), (.13, .025, .003), 'paper', detail=1)
                            mat = _mat(s, 'crystal'+colors[j], colors[j], .18 if crystal else .77)
                            with s.group((0, 0, .042), rng.uniform(-pi, pi)):
                                _rock(s, rng, .053 if crystal else .102, rng.uniform(.109,.191), mat, crystal)
                                if crystal:
                                    for k in range(5):
                                        a = 2*pi*k/5
                                        with s.group((.062*cos(a), .062*sin(a), 0), a):
                                            _rock(s, rng, .036, rng.uniform(.05,.119), mat, True)
                    # Glass cover on the specimen cases.
                    for sign in [-1, 1]:
                        s.box((.896*sign, 0, .16), (.006, .838, .32), m['pane'])
                        s.box((0, .42*sign, .16), (1.796, .006, .32), m['pane'])
                    s.box((0, 0, .321), (1.801, .846, .007), m['pane'])
                    s.collider((0, 0, .16), (1.8, .843, .32))
            with s.group((.611, -.494, .74), rot=(-.14, 0, 0)):
                s.box((0, 0, 0), (.39, .024, .144), m['frame'], bevel=.004)
                s.panel((0, -.013, 0), .379, .135, _tex(s, name))

def _beaker(s, m, level, movable=False, probe=False):
    """Small graduated borosilicate beaker. Empty glass may be picked up."""
    from .common import profile
    scope = (s.actor('lab_cup', 'prop', (0,0,.063), mass=.15, label='烧杯',vessel=dict(radius=.0435,height=.115,base=-.056,rim=.059,thickness=.003),
                     friction=.52, restitution=.12) if movable else s.group((0,0,.061)))
    with scope:
        if movable:
            s.collider((0,0,-.002), (.086,.086,.118))
        elif probe:
            # Open centre for the moving thermometer, with a thin glass bottom.
            s.collider((0,0,-.057),(.084,.084,.006))
            for side in (-1,1):
                s.collider((side*.043,0,.003),(.006,.083,.114))
                s.collider((0,side*.043,.003),(.083,.006,.114))
        else:
            s.collider((0,0,-.002), (.089,.089,.118))
        profile(s, (0,0,-.061), [(.042,.002),(.046,.005),(.047,.117),(.048,.121),
                                  (.045,.121),(.044,.117),(.043,.007),(.041,.005)],
                m['pane'],n=20)
        s.torus((0,0,.059),.047,.0018,m['lens'],n=20,m=5)
        if level:
            s.rod((0,0,-.055),(0,0,-.055+level),.043,m['water'],n=20)
        for j in range(7):
            z=-.036+j*.013
            s.box((0,-.0465,z),(.016 if j%2 else .027,.001,.0016),
                  'paper',detail=1)


def _stand(s, m, tag):
    """Cast base, vertical post, opposing jaws, a suspended thermometer and a glass."""
    s.box((0,0,.014),(.211,.154,.028),m['edge'],bevel=.013,hit=True)
    s.rod((-.073,0,.023),(-.073,0,.445),.007,'chrome',n=12)
    s.rod((-.073,0,.024),(-.073,0,.051),.017,m['gray'])
    s.rod((-.073,0,.293),(-.073,0,.34),.022,m['blue'],n=12)
    s.rod((-.104,0,.317),(.006,0,.317),.006,'chrome')
    s.rod((-.073,-.041,.32),(-.073,.045,.32),.005,'chrome')
    s.rod((-.073,-.042,.32),(-.073,-.027,.32),.014,m['black'])
    for sign in (-1,1):
        s.path([(.001,0,.317),(.029,sign*.024,.317),(.058,sign*.009,.317),
                (.067,sign*.01,.317)],.004,m['gray'],n=6)
        s.rod((.046,sign*.014,.317),(.063,sign*.011,.317),.005,m['red'])
    with s.group((.053,0,.028)):
        _beaker(s, m, .068, probe=True)
    with s.actor('lab_gauge'+tag,'slide',(.053,0,.217),delta=[0,0,.101],
                 label='提起温度计'):
        s.rod((0,0,-.143),(0,0,.183),.006,m['enamel'])
        s.rod((0,0,.178),(0,0,.201),.011,m['blue'],n=14)
        s.torus((0,0,.196),.0105,.0016,m['ivory'],n=14,m=5)
        s.collider((0,0,.023),(.012,.012,.354))
        s.rod((0,-.005,-.136),(0,-.005,.018),.0016,m['red'],n=7)
        s.ball((0,0,-.143),(.006,.006,.011),m['red'],n=10)
        for j in range(16):
            s.box((.0035,-.005,.009*j-.035),(.004 if j%5 else .007,.001,.0015),
                  m['black'],detail=1)
    s.collider((-.073,0,.239),(.022,.021,.425))


def _battery_box(s, m):
    """Open parts tray with small cells and a pair of colour-coded jump leads."""
    s.box((0,0,.008),(.215,.159,.015),m['frame'],bevel=.004)
    for sign in (-1,1):
        s.box((sign*.104,0,.029),(.008,.158,.052),m['frame'],bevel=.003)
        s.box((0,sign*.076,.029),(.201,.008,.052),m['frame'],bevel=.003)
    for j in range(3):
        _cell(s, m, -.078+j*.031, 1, .0295)
    for j in range(2):
        y=.024-.041*j
        s.torus((.052,y,.022+j*.006),.036,.003,[m['red'],m['black']][j],n=16,m=5)
        s.rod((.065,y,.024),(.091,y+.017,.029),.006,m['red'] if j==0 else m['black'])
    s.collider((0,0,.026),(.212,.154,.052))


def _lab_supplies(s, m, span, tag, height):
    e = span*.369
    x = -e if tag in ('00','11','20') else e
    with s.group((x,.118,height),.17 if x<0 else -.23):
        if tag in ('00','21','11'):
            _stand(s, m, tag)
        else:
            _battery_box(s, m)
    with s.group((-.38*span,-.207,height),.117):
        _book(s, m, .156,.211,'notebook',int(tag))
    if tag in ('00','20'):
        with s.group((.378*span,-.231,height)):
            _beaker(s, m, .05 if tag=='20' else 0, movable=tag=='00')
    elif tag!='01':
        with s.group((.374*span,-.21,height),-.09):
            _battery_box(s,m)
    if tag in ('00','10','11','21'):
        with s.group((-.09,.256,height), .068*int(tag[-1])):
            s.box((0,0,.013),(.18,.068,.026),m['blue'] if tag!='10' else m['orange'],
                  bevel=.012)
            s.box((0,0,.026),(.168,.005,.002),_AL,detail=1)
            s.box((.068,0,.027),(.017,.009,.002),m['ivory'],detail=1)
    for sign in (-1,1):
        with s.group((sign*(span*.5-.095),.37*sign,.647),rz=pi if sign>0 else 0):
            _number_tag(s, m, 2*int(tag[0])+int(tag[1])+1,.057)
