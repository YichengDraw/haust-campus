"""Outdoor sports at the Xiyuan school. Metres, +Z up, local origin at the gate.

The JPGs in assets/sport are original synthetic materials. They are bundled so
building the school does not regenerate textures. To rebuild them, run
    python -m src.sports --textures
from work/.
"""
from __future__ import annotations
from itertools import combinations
from math import ceil, cos, sin, sqrt, pi, atan2, hypot, asin
from pathlib import Path

import numpy as np
if __package__:
    from .scene import ASSETS, align, unit, minus, plus, times
else:
    from scene import ASSETS, align, unit, minus, plus, times

T = 2 * pi
Z = .018
TEX = ASSETS / 'sport'
FG = (-25.5, 17.7)
BB = (18., 18.)
TABLE_X = 33.25
TABLE_YS = (6.5, 13.15, 19.8, 26.45)
BALL_R = dict(basketball=.120, football=.105, pingpong=.020)
# Panel vertices and mapped UVs share the same angular offsets.
PANEL_R = .442


def _textures():
    """Seamless albedo/normal pairs. All random variation is seeded."""
    from PIL import Image, ImageDraw
    TEX.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(19)
    def save(key, rgb, q=89):
        im = Image.fromarray(np.clip(rgb, 0, 255).astype('uint8'))
        im.save(TEX / (key + '.jpg'), quality=q, subsampling=0)

    def normal(key, h, amount):
        dx = np.roll(h, 1, 1) - np.roll(h, -1, 1)
        dy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
        grad = np.stack((dx * amount, dy * amount, np.ones_like(h)), axis=2)
        grad /= np.sqrt((grad**2).sum(axis=2, keepdims=True))
        save(key + '_n', 127.5 * (1 + grad), 91)

    def noise(n, x, y=None):
        y = y or x
        a = rng.standard_normal((y, x), dtype=np.float32)
        if x == n and y == n:
            return a
        # Interpolate across the wrap boundary, including both outer pixels.
        im = Image.fromarray(np.pad(a, 2, mode='wrap'))
        return np.asarray(im.resize((n, n), Image.Resampling.BICUBIC,
                                    box=(2, 2, x+2, y+2)))

    def pigment(h, color):
        return h[..., None] * np.array(color, dtype=np.float32)

    def turf():
        n = 1024
        x = np.arange(n, dtype=np.float32)[None, :] / n
        fleece = noise(n, n)
        nap = noise(n, 770, 310)
        stem = noise(n, 365, 155)
        dye = noise(n, 19) * .019 + noise(n, 6) * .021 + noise(n, 92) * .018
        grain = np.clip(1 + .093*fleece + .094*nap + .058*stem + dye, .37, 1.51)
        # The two yarn directions meet at a narrow, uneven seam.
        light = np.clip(.5 + 105*np.sin(T*x + .022*stem + .024*fleece), 0, 1)
        alb = pigment(grain * (1 - light), [66, 105, 67]) + pigment(grain * light, [103, 141, 83])
        alb += pigment(noise(n, 530, 240), [7., 3., -3.])
        # Occasional dark infill and clipped tan fibres.
        q = rng.uniform(size=(n, n))
        alb[q < .009] *= .48
        alb[q > .9988] += [34, 20, 3]
        save('turf', alb, 93)
        normal('turf', nap + .63*fleece + .52*stem, .27)
        save('chalk', pigment(.983 + .064*nap + .06*fleece + .033*stem, [244, 242, 223]), 84)

    def rubber():
        n = 768
        # Recycled EPDM particles in bound rubber with gentle changes in binder.
        granules = noise(n, 465)
        sand = noise(n, n)
        ag = noise(n, 73) * .018 + noise(n, 12) * .024 + noise(n, 5) * .016
        f = .92 + .056*granules + .04*sand + ag
        f[granules < -1.85] *= .72
        f[granules > 1.65] *= 1.22
        save('aggregate', pigment(f, [246, 246, 246]))
        normal('aggregate', .72 * np.tanh(1.3*granules) + .31*sand, .33)
        n = 512
        # Enamel chipped down to a zinc undercoat, small patches of oxidation.
        ground = noise(n, 140, 40) * .34 + noise(n, 470) * .21
        seam = noise(n, 31, 11) * .68 + ground + .3*noise(n, 14)
        exposed = np.clip((seam-1.52)*6., 0., 1.)
        rust = np.clip((seam-1.96)*8., 0., 1.)
        paint = pigment(1+.063*ground+.038*noise(n, 14, 6), [49, 115, 159])
        paint += pigment(exposed, [112, 53, 6]) + pigment(rust, [-35, -88, -118])
        save('enamel', paint, 93)
        normal('enamel', ground*.35 - exposed, .27)

    def basketball():
        n = 1024
        v, u = np.mgrid[0:n//2, 0:n].astype('f4')
        a = T*(u+.5)/n
        b = pi/2 - T*(v+.5)/n
        z = np.sin(b)
        x = np.cos(b)*np.cos(a)
        # Two intersecting great circles and two arched return grooves.
        curved = np.abs(np.abs(x)-.51-.49*z*z)
        groove = np.minimum(np.minimum(np.abs(x), np.abs(z)), curved)
        channel = np.clip(1.45 - groove*62, 0, 1)
        edge = np.exp(-(groove/.037)**2)
        # Staggered rows of small rubber bumps. Each parallel has an integral
        # number to keep the longitudinal texture seam closed.
        row = (v+.5)/4.8
        num = np.maximum(1, np.round(n/5.45*np.sin((np.floor(row)+.5)*4.8*T/n)))
        dr = row % 1 - .5
        dc = ((u+.5)*num/n + .5*(np.floor(row)%2)) % 1 - .5
        bead = np.sqrt(np.maximum(0, 1-(dr**2+dc**2)*4.3))
        dye = rng.standard_normal(x.shape, dtype=np.float32)
        orange = pigment((.91+.101*bead+.028*dye-.18*edge)*(1-channel), [203, 85, 34])
        black = pigment((1+.1*dye)*channel, [29, 23, 20])
        save('ball_leather', black+orange, 96)
        normal('ball_leather', bead*.52*(1-channel) - .88*edge-.36*channel, .77)

    def football():
        # UV atlas for sewn white hexagons and navy pentagons. Surface seams
        # are also modelled in the mesh, so grazing light reads the panel lips.
        n = 512
        grain = noise(n, n)
        y, x = np.mgrid[:n, :n].astype('f4')+.5
        y = n-y
        atlas, height = [], []
        for sides, c in [(5, (28, 42, 56)), (6, (232, 231, 216))]:
            dots = []
            for i in range(sides):
                a = (i+.5)*T/sides
                dots.append((x-n/2)*cos(a)+(y-n/2)*sin(a))
            inside = PANEL_R*n*cos(pi/sides) - np.max(dots, axis=0)
            trim = np.clip(inside*.18, 0, 1)
            rgb = pigment((.988+.038*grain)*(.28+.72*trim), c)
            lev = .08*grain+.88*trim
            if sides == 5:
                accent = np.clip(1-abs(inside-21)/4, 0, 1)
                rgb += pigment(accent, (19, 40, 52))
            for i in range(sides):
                a, b = T*i/sides, T*(i+1)/sides
                for j in range(12):
                    t = (j+.5)/12
                    x0 = n/2 + (PANEL_R*n-10)*(cos(a)*(1-t)+cos(b)*t)
                    y0 = n/2 + (PANEL_R*n-10)*(sin(a)*(1-t)+sin(b)*t)
                    ix, iy = round(x0), round(n-y0)
                    sl = np.s_[iy-3:iy+4, ix-3:ix+4]
                    pit = np.exp(-((x[sl]-x0)**2+(y[sl]-y0)**2)*.31)
                    rgb[sl] *= (1-.56*pit)[..., None]
                    lev[sl] -= .75*pit
            atlas.append(rgb)
            height.append(lev)
        save('panels', np.hstack(atlas), 93)
        normal('panels', np.hstack(height), .86)

    def practice():
        # Small stamped three-star mark and an original curved line motif.
        im = Image.new('RGB', (1024, 512), (248, 243, 225))
        ctx = ImageDraw.Draw(im)
        for i in range(3):
            cx, cy = 512+(i-1)*33, 248+abs(i-1)*6
            pts = []
            for j in range(10):
                theta = -pi/2+j*pi/5
                r = 14 if j%2 == 0 else 6
                pts.append((cx+r*cos(theta), cy+r*sin(theta)))
            ctx.polygon(pts, fill=(176, 52, 36))
        for i in range(2):
            ctx.arc((458, 248+7*i, 566, 280+7*i), 14, 166, fill=(155, 48, 35), width=3)
        save('practice', np.asarray(im), 97)
    def furniture():
        # Fine powder-coated table grain with sparse scuffs, kept subtle
        # enough not to compete with the table markings or white ball.
        n = 640
        coarse, grain = noise(n, 11), noise(n, n)
        scratch = Image.new('L', (n, n))
        draw = ImageDraw.Draw(scratch)
        for j in range(170):
            x,y = rng.integers(15,n-15,2)
            a = rng.uniform(0,T)
            length = rng.uniform(2,16)
            draw.line((x,y,x+length*cos(a),y+length*sin(a)), fill=int(rng.integers(14,85)))
        mark = np.asarray(scratch,dtype='f4')/255
        rain = np.maximum(0,noise(n,180)-1.35)
        sheen = 1 + .019*coarse + .029*grain + .016*noise(n,45)
        save('table',pigment(sheen,[42,111,151])+pigment(mark+.05*rain,[137,108,65]),93)
        normal('table',.046*grain-.34*mark,.67)
        grain = noise(320,200,14)*.5+noise(320,84,4)*.68+noise(320,320)*.32
        save('handle',pigment(1+.074*grain,[168,111,65]),93)

    turf()
    rubber()
    basketball()
    football()
    practice()
    furniture()


def _materials(s):
    def m(key, color, rough=.65, metal=0, tex='', bump='', **kw):
        return s.mat('sp_'+key, color, rough, metal,
                     tex=(TEX / (tex+'.jpg')) if tex else None,
                     normal=(TEX / (bump+'_n.jpg')) if bump else None, **kw)

    m('turf', '#ffffff', .93, tex='turf', bump='turf')
    m('inlay', '#ffffff', .88, tex='chalk', bump='turf')
    m('blade', '#efefdd', .9, tex='turf', twoside=True)
    for ident, tint in [('acrylic', '#54897b'), ('key', '#e3ba93'), ('tile', '#ba7871'),
                        ('boundary', '#cd8e83'), ('border', '#768fa6'), ('line', '#fffdf4')]:
        m(ident, tint, .76, tex='aggregate', bump='aggregate')
    m('turf_edge', '#355039', .89)
    m('rubber_edge', '#475c56', .86)
    m('steel', '#a1aaad', .44, .72)
    m('anchor', '#515958', .5, .62)
    m('zinc', '#c7c9c5', .52, .49)
    m('wire', '#acb6b8', .49, .58)
    m('bolt', '#c6cbcf', .24, .87)
    m('cobalt', '#ffffff', .47, .32, 'enamel', 'enamel', scale=.76)
    m('blue_edge', '#32618a', .46, .38)
    m('cap', '#283538', .71)
    m('glass', '#c4d7d7', .16, .05, alpha=.32, twoside=True)
    m('target', '#fffefa', .48, .16)
    m('post', '#e6e8e3', .55, .19)
    m('cord', '#e6e6d5', .86, twoside=True)
    m('net', '#f1eee1', .8, twoside=True)
    m('rim', '#ee5127', .47, .26)
    m('table', '#ffffff', .58, .1, 'table', 'table', world=True, scale=1.89)
    m('table_edge', '#153b5d', .49, .32)
    m('table_net', '#21303c', .78, twoside=True)
    m('red', '#b4332e', .68)
    m('wood', '#dbaa73', .64)
    m('ply', '#ffffff', .6, tex='handle', scale=.13)
    m('ball_core', '#1f1b1a', .81)
    m('basketball', '#ffffff', .62, tex='ball_leather', bump='ball_leather')
    m('football', '#ffffff', .51, tex='panels', bump='panels')
    m('pingpong', '#ffffff', .45, tex='practice')


class _Paint:
    """Aggregate planar markings with continuous metre-based UVs."""
    def __init__(self, s, mat, z, period=1.75, origin=(0, 0)):
        self.s, self.mat, self.z = s, mat, z
        self.period, self.origin = period, origin
        self.v, self.f = [], []

    def patch(self, *points):
        i = len(self.v)
        self.v.extend((x, y, self.z) for x, y in points)
        self.f.append(tuple(range(i, i+len(points))))

    def rect(self, x, y, w, h):
        a, b = .5*w, .5*h
        self.patch((x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b))

    def arc(self, x, y, r, width, start=0., end=T):
        n = max(10, ceil((end-start)*max(1., sqrt(r))*11))
        i = len(self.v)
        for j in range(n+1):
            a = start+(end-start)*j/n
            for rad in (r-.5*width, r+.5*width):
                self.v.append((x+rad*cos(a), y+rad*sin(a), self.z))
            if j:
                self.f.append((i, i+1, i+3, i+2))
                i += 2

    def circle(self, x, y, r, n=60):
        for j in range(n):
            a, b = j*T/n, (j+1)*T/n
            self.patch((x,y), (x+r*cos(a),y+r*sin(a)), (x+r*cos(b),y+r*sin(b)))

    def frame(self, x, y, w, h, t):
        for sign in (-1, 1):
            self.rect(x+sign*.5*w, y, t, h+t)
            self.rect(x, y+sign*.5*h, w-t, t)

    def flush(self):
        if self.f:
            ox, oy = self.origin
            u = [((x-ox)/self.period, (y-oy)/self.period) for x,y,_ in self.v]
            self.s.mesh(self.v, self.f, self.mat, uv=u)


def _surface(s, p, w, h, material, surface, period, origin=(0,0)):
    # Ground slab and raised edge. A dedicated mesh fixes the axes of the grain.
    x, y = p
    # Only side faces are needed. A second opaque top a millimetre below
    # the court would shimmer through it from a distant classroom window.
    corners = [(x-w/2, y-h/2), (x+w/2, y-h/2), (x+w/2, y+h/2), (x-w/2, y+h/2)]
    edges = [(u,v,z) for z in (Z-.052,Z) for u,v in corners]
    s.mesh(edges,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],
           'sp_turf_edge' if material == 'sp_turf' else 'sp_rubber_edge')
    s.collider((x,y,Z-.026), (w,h,.052), surface=surface)
    s.extras.setdefault('sportFloors', []).append(dict(p=(x,y,Z), width=w, length=h))
    skin = _Paint(s, material, Z, period, origin)
    skin.rect(x,y,w,h)
    skin.flush()


def _pitch(s):
    x, y = FG
    _surface(s, FG, 41.8, 33.8, 'sp_turf', 'grass', 4., FG)
    lines = _Paint(s, 'sp_inlay', Z+.002, 4., FG)
    t = .094
    lines.frame(x,y,38.4,30.4,t)
    lines.rect(x,y,t,30.4)
    lines.arc(x,y,3.90,t)
    lines.circle(x,y,.108,28)
    # Ratios measured on the aerial crop: 25/63.5 of the half length,
    # 56/96 of the pitch width. The box and penalty arc are school-specific.
    box_depth, half_box, spot, arc_r = 7.56, 8.87, 5.30, 3.90
    for side in (-1,1):
        baseline = x + side*19.2
        for sy in (-1,1):
            a = atan2(-sy,-side)
            lines.arc(baseline,y+sy*15.2,.55,t,a-pi/4,a+pi/4)
            lines.rect(baseline-side*box_depth/2,y+sy*half_box,box_depth,t)
        lines.rect(baseline-side*box_depth,y,t,2*half_box+t)
        lines.circle(baseline-side*spot,y,.09,24)
        a = pi if side == 1 else 0
        # Short arc outside the rectangular box.
        angle = pi/2-asin((box_depth-spot)/arc_r)
        lines.arc(baseline-side*spot, y, arc_r, t, a-angle, a+angle)
    lines.flush()
    _fibre(s)


def _fibre(s):
    """A sparse, offline-only layer of raised yarn ends."""
    n = 56000
    rng = np.random.default_rng(300)
    cx, cy = FG
    x, y = rng.uniform(-20.89,20.89,n), rng.uniform(-16.89,16.89,n)
    angle = rng.uniform(0,T,n)
    a, b = .0028*np.sin(angle), .0028*np.cos(angle)
    z = np.full(n, Z-.0008)
    v = np.empty((n,3,3), dtype='f4')
    v[:,0] = np.column_stack((x-a,y-b,z))
    v[:,1] = np.column_stack((x+a,y+b,z))
    v[:,2] = np.column_stack((x+b,y-a+.004*np.sign(np.sin(pi*x/2)),z+rng.uniform(.008,.019,n)))
    v = v.reshape(-1,3)
    uv = v[:,:2]/4.
    v[:,:2] += (cx,cy)
    s.mesh(v,np.arange(n*3).reshape(-1,3),'sp_blade',uv=uv,detail=2)


def _basket_floor(s):
    _surface(s,(18.75,18.),22.5,34.,'sp_acrylic','rubber',1.75)
    key = _Paint(s,'sp_key',Z+.00072)
    white = _Paint(s,'sp_line',Z+.00140)
    x,y = BB
    t = .055
    white.frame(x,y,15.,28.,t)
    white.rect(x,y,15.32,t)
    key.circle(x,y,1.8)
    white.arc(x,y,1.8,t)
    for sign in (1,-1):
        end = y - sign*14
        ring = end + sign*1.575
        key.rect(x,end+2.9*sign,4.9,5.8)
        # The three-point line meets the two short corner runs.
        beyond = sqrt(6.75**2-6.60**2)
        for side in (-1,1):
            length = 1.575+beyond
            white.rect(x+side*6.6,end+sign*length/2,t,length)
            white.rect(x+side*2.45,end+sign*2.9,t,5.8)
            for dist, spacing in [(1.75,.055),(2.6,.055),(2.975,.38),(3.95,.055),(4.8,.055)]:
                white.rect(x+side*2.50,end+sign*dist,.105,spacing)
            white.rect(x+side*1.25,ring-.19*sign,t,.38)
        a = asin(beyond/6.75)
        offset = 0 if sign == 1 else pi
        white.arc(x,ring,6.75,t,offset+a,offset+pi-a)
        white.arc(x,ring,1.25,t,offset,offset+pi)
        foul = end+sign*5.8
        white.rect(x,foul,4.9+t,t)
        white.arc(x,foul,1.8,t,offset,offset+pi)
        for j in range(12):
            a = offset+pi+j*pi/12
            white.arc(x,foul,1.8,t,a,a+pi/24)
    key.flush()
    white.flush()


def _table_floor(s):
    _surface(s,(TABLE_X,16.5),6.5,27.,'sp_border','rubber',1.75)
    pads = _Paint(s, 'sp_tile', Z+.0015)
    border = _Paint(s, 'sp_boundary', Z+.0025)
    for y in TABLE_YS:
        pads.rect(TABLE_X, y, 4.02, 5.88)
        border.frame(TABLE_X, y, 3.84, 5.70, .035)
    pads.flush()
    border.flush()


def _beam(s, a, b, wh, mat='sp_cobalt', hit=False):
    d = minus(b,a)
    size = (wh,wh) if isinstance(wh,(int,float)) else wh
    s.box(times(plus(a,b),.5), (*size,sqrt(sum(x*x for x in d))),mat,
          bevel=min(.0035,min(size)*.085),rot=align(d),hit=hit)


class _Cords:
    """Batch many thin open tubes into one mesh, without internal end caps."""
    def __init__(self):
        self.lines = []

    def join(self, a, b):
        self.lines.append((a,b))

    def curve(self, pts):
        self.lines.extend(zip(pts,pts[1:]))

    def draw(self, s, r, mat, n=4, detail=0):
        if not self.lines:
            return
        pairs = np.asarray(self.lines, dtype='f4')
        axis = pairs[:,1]-pairs[:,0]
        length = np.linalg.norm(axis, axis=1)
        ok = length > 1e-6
        axis, pairs = axis[ok]/length[ok,None], pairs[ok]
        normal = np.zeros_like(axis)
        normal[:,2] = 1
        normal[np.abs(axis[:,2])>.97] = (1,0,0)
        a = np.cross(axis,normal)
        a /= np.linalg.norm(a,axis=1)[:,None]
        b = np.cross(axis,a)
        angle = np.arange(n,dtype='f4')*T/n
        circle = r*(a[:,None,:]*np.cos(angle)[None,:,None]+b[:,None,:]*np.sin(angle)[None,:,None])
        v = pairs[:,:,None,:] + circle[:,None,:,:]
        ix = np.arange(len(axis)*n*2).reshape(-1,2,n)
        u,vv = ix[:,0],ix[:,1]
        faces = np.stack((u,np.roll(u,-1,axis=1),np.roll(vv,-1,axis=1),vv),axis=-1)
        s.mesh(v.reshape(-1,3),faces.reshape(-1,4),mat,smooth=True,detail=detail)


def _fence(s):
    """North touchline. Each run ends cleanly on the opening's jamb."""
    grid = _Cords()
    y, low, high = 34.70, Z+.055, Z+2.62
    for xmin,xmax in [(-46.4,-9.8),(-7.2,-4.6)]:
        count = max(1,round((xmax-xmin)/2.85))
        width = (xmax-xmin)/count
        for i in range(count+1):
            x = xmin+i*width
            jamb = i in (0,count)
            radius = .047 if jamb else .037
            s.rod((x,y,0.),(x,y,high+.075),radius,'sp_zinc',n=12)
            s.rod((x,y,high+.06),(x,y,high+.086),radius+.006,'sp_steel',n=12)
            s.ball((x,y,high+.086),(radius+.006,radius+.006,.017),'sp_zinc',n=12)
            s.box((x,y,.043),(.187,.174,.071),'sp_anchor',bevel=.006)
            for z in (low+.06, high-.055):
                s.rod((x,y,z-.018),(x,y,z+.018),radius+.008,'sp_steel',n=12)
            if i == count:
                continue
            for z,r in [(low,.021),(high,.026)]:
                s.rod((x,y,z),(x+width,y,z),r,'sp_zinc',n=10)
            if i in (0,count-1):
                k = i==0
                s.rod((x+(.02 if k else width-.02),y+.013,high-.09),
                      (x+(width-.09 if k else .09),y+.013,low+.07),.013,'sp_steel',n=8)
        s.collider(((xmin+xmax)/2,y,high/2),(xmax-xmin+.09,.074,high),surface='metal')
        # Interleaved strands, clipped analytically at the two ends and rails.
        w = xmax-xmin
        h = high-low
        for sign in (-1,1):
            for offset in np.arange(-h+.008,w,.087):
                a,b = max(0,-offset),min(h,w-offset)
                if b-a < .004:
                    continue
                def point(t):
                    x = xmin+offset+t if sign == 1 else xmax-offset-t
                    return (x,y+.0022*sign,low+t)
                grid.join(point(a),point(b))
    grid.draw(s,.00225,'sp_wire')


def _goal(s, west):
    """Mini-football goals with a full clear 3 x 2 m opening."""
    sign = 1 if west else -1
    name = 'goal_w' if west else 'goal_e'
    p = (FG[0]-sign*19.2,FG[1],Z)
    s.extras['sports'].append(dict(id=name,kind='goal',sport='football',p=p,
                                  normal=(sign,0,0), width=3.,height=2.,depth=1.25))
    with s.group(p,0. if west else pi,name=name):
        for side in (-1,1):
            y = side*1.54
            s.rod((0,y,0),(0,y,2.04),.04,'sp_post',hit='metal',n=18)
            s.ball((0,y,2.04),.04,'sp_post',n=16)
            s.rod((0,y,.027),(-1.25,y,.027),.026,'sp_post',hit='metal')
            s.rod((0,y,2.04),(-.74,y,2.04),.02,'sp_post',hit='metal')
            s.rod((-.74,y,2.04),(-1.25,y,.027),.021,'sp_post',hit='metal')
            s.rod((-.21,y,2.04),(0,y,1.8),.014,'sp_zinc')
            s.rod((-.93,y,.027),(-1.18,y,.30),.014,'sp_zinc')
            s.box((-.99,y,.011),(.22,.104,.02),'sp_steel',bevel=.005)
            for dx in (-1.08,-.9):
                s.rod((dx,y,.016),(dx,y,.034),.018,'sp_bolt',n=6)
            for z in (.075,1.96):
                s.rod((0,y,z-.012),(0,y,z+.012),.041,'sp_zinc')
            # Short strips sit behind the posts, away from the scoring plane.
            for j in range(4):
                depth = 1.25-.51*(j+.5)/4
                s.collider((-.5*depth,y,.255+j*.51),(depth,.018,.51),surface='net')
        s.rod((0,-1.54,2.04),(0,1.54,2.04),.04,'sp_post',hit='metal',n=18)
        for dx,z in [(-1.25,.027),(-.74,2.04)]:
            s.rod((dx,-1.54,z),(dx,1.54,z),.022,'sp_post',hit='metal')
        s.collider((-1.007,0,1.03),(.022,3.08,hypot(2.02,.51)),
                   rot=(0,atan2(.51,2.02),0),surface='net')
        s.collider((-.37,0,2.04),(.74,3.07,.018),surface='net')
        # Back and flanks: shared grid points include sag from gravity and tension.
        net = _Cords()
        def weave(nx,ny,f):
            dots = [[f(i/nx,j/ny) for i in range(nx+1)] for j in range(ny+1)]
            for row in dots:
                net.curve(row)
            for col in zip(*dots):
                net.curve(col)
        def back(u,v):
            bow = sin(pi*u)*sin(pi*v)
            return (-1.25+.51*v-.084*bow, 3.08*u-1.54, .027+2.013*v-.05*bow)
        def roof(u,v):
            return (-.74*v,3.08*u-1.54,2.04-.046*sin(pi*u)*sin(pi*v))
        weave(30,19,back)
        weave(30,7,roof)
        for side in (-1,1):
            def flank(u,v):
                bow = sin(pi*u)*sin(pi*v)
                return ((-1.25+.51*v)*u,side*(1.54+.038*bow),.027+2.013*v-.031*bow)
            weave(10,19,flank)

        # White binding around the frame; individual knots are offline details.
        for i in range(16):
            y = -1.50+.2*i
            s.torus((0,y,2.04),.041,.0034,'sp_net',rot=(pi/2,0,0),n=12,m=4)
    # Keep net vertices in world space. The frame and all proxy colliders
    # above are static, even when the web player deforms the ropes.
    with s.actor('net_'+name,'net',(0.,0.,0.),target=name):
        with s.group(p,0. if west else pi):
            net.draw(s,.0031,'sp_cord',n=4)
            for i in range(2,30,2):
                for j in range(2,19,2):
                    s.ball(back(i/30,j/19),(.005,.006,.006),'sp_cord',n=6,detail=2)


def _hoop(s, south):
    # Local y points toward centre court. Board face is 375 mm behind the hoop.
    sign = 1 if south else -1
    name = 'hoop_s' if south else 'hoop_n'
    origin = (18.,18.-sign*12.425,Z)
    ring_r, tube, z = .234,.009,3.05
    s.extras['sports'].append(dict(id=name,kind='hoop',sport='basketball',
                                  p=plus(origin,(0,0,z)),normal=(0,0,1),
                                  facing=(0,sign,0),radius=ring_r-tube,tube=tube,
                                  backboard=plus(origin,(0,-sign*.375,3.425))))
    with s.group(origin,0. if south else pi,name=name):
        # The twin blue steel truss is based on the school's older outdoor stand.
        s.box((0,-3.37,.072),(1.13,1.64,.095),'sp_blue_edge',bevel=.014)
        s.box((0,-3.61,.215),(1.03,1.06,.225),'sp_steel',bevel=.018)
        s.collider((0,-3.37,.167),(1.13,1.64,.33),surface='metal')
        for dx in (-.46,0,.46):
            s.box((dx,-3.61,.332),(.035,1.07,.018),'sp_anchor',bevel=.004)
        for yy in (-4.08,-2.61):
            _beam(s,(-.54,yy,.144),(.54,yy,.144),.061)
        for i in (-1,1):
            x = i*.417
            for y in (-4.115,-2.638):
                s.box((x,y,.033),(.18,.115,.05),'sp_zinc',bevel=.005)
                for xx in (-.065,.065):
                    s.rod((x+xx,y,.057),(x+xx,y,.08),.015,'sp_bolt',n=6)
            s.box((x,-3.36,.163),(.076,1.645,.095),'sp_cobalt',bevel=.004)
            low = (x,-2.68,.18)
            top = (x,-2.68,2.055)
            tail = (x,-4.09,.195)
            _beam(s,low,top,.071,hit='metal')
            _beam(s,tail,top,.070,hit='metal')
            _beam(s,(x,-3.67,.325),(x,-2.68,.72),.034)
            _beam(s,top,(x,-.475,3.46),.076,hit='metal')
            _beam(s,(x,-2.68,1.35),(x,-.485,3.065),.056,hit='metal')
            _beam(s,(x,-2.68,2.03),(x,-.48,3.82),.042)
            _beam(s,(x,-1.37,2.37),(x,-1.37,3.11),.036)
            _beam(s,(x,-.48,3.),(x,-.48,3.85),.065)
            for yy, zz in [(-2.68,2.015),(-2.68,1.405),(-1.37,2.38),(-1.37,2.86)]:
                s.rod((x,yy,zz),(x+.05*i,yy,zz),.018,'sp_bolt',n=6)
        for y,z0 in [(-2.68,2.045),(-2.68,.8),(-1.37,2.86),(-.48,3.065),(-.48,3.8)]:
            _beam(s,(-.45,y,z0),(.45,y,z0),.052)
        # Frame and glazing; the single collider has a flush, continuous face.
        s.box((0,-.398,3.425),(1.8,.046,1.05),'sp_glass',hit='glass')
        for x in (-.879,.879):
            s.box((x,-.398,3.425),(.042,.061,1.05),'sp_post',bevel=.003)
        for zz in (2.922,3.928):
            s.box((0,-.398,zz),(1.744,.061,.044),'sp_post',bevel=.003)
        for x in (-.27,.27):
            s.box((x,-.372,3.275),(.05,.005,.45),'sp_target')
        for zz in (3.075,3.475):
            s.box((0,-.372,zz),(.495,.005,.05),'sp_target')
        for x in (-.417,.417):
            for zz in (3.066,3.80):
                s.rod((x,-.383,zz),(x,-.36,zz),.018,'sp_zinc',n=8)
                s.rod((x,-.362,zz),(x,-.357,zz),.01,'sp_bolt',n=6)
        # Clamp and gussets sit outside the net. A ball passing through the
        # clear radius never touches the mount's collision box.
        s.box((0,-.352,2.999),(.185,.046,.139),'sp_rim',bevel=.006)
        s.box((0,-.287,3.034),(.139,.112,.022),'sp_rim',bevel=.004)
        s.collider((0,-.314,3.014),(.156,.128,.08),surface='metal')
        for x in (-.057,.057):
            _beam(s,(x,-.335,2.959),(x,-.236,3.026),.016,'sp_rim')
            for zz in (2.957,3.044):
                s.rod((x,-.344,zz),(x,-.324,zz),.01,'sp_bolt',n=6)
        s.torus((0,0,z),ring_r,tube,'sp_rim',n=64,m=10)
        for j in range(20):
            a = T*j/20
            s.collider((ring_r*cos(a),ring_r*sin(a),z),
                       (2*tube,2*ring_r*sin(pi/20)/cos(pi/20)+.002,2*tube),a,surface='rim')
        # Braided net with 12 hooks, five rings of decreasing diamonds and
        # slack edge loops. It has no solid collision surface through the hoop.
        lace = _Cords()
        radii = (.230,.202,.158,.115,.090,.096,.111)
        heights = (.017,.075,.158,.241,.316,.383,.427)
        def knot(i,j):
            angle = T*(i+.5*(j%2))/12
            r = radii[j] * (1+.012*sin(angle*3+j))
            return (r*cos(angle),r*sin(angle),z-heights[j]+.003*sin(3*angle+j*.85))
        for i in range(12):
            a = T*i/12
            s.torus((.233*cos(a),.233*sin(a),z-.011),.008,.0024,'sp_rim',
                    rot=(pi/2,0,a),n=10,m=4)
            for j in range(6):
                k = knot(i,j)
                lace.join(k,knot(i,j+1))
                lace.join(k,knot(i+(-1 if j%2==0 else 1),j+1))
    with s.actor('net_'+name,'net',(0.,0.,0.),target=name):
        with s.group(origin,0. if south else pi):
            lace.draw(s,.00355,'sp_net',n=5)
            for i in range(12):
                for j in range(1,7):
                    s.ball(knot(i,j),.0057,'sp_net',n=6,detail=2)


def _bat(s, p, angle, red):
    with s.group(p,angle):
        s.ball((0,0,.0068),(.074,.079,.0065),'sp_wood',n=24)
        for i in (-1,1):
            rubber = 'sp_red' if (i==1)==red else 'sp_cap'
            s.rod((0,0,.0068+i*.0048),(0,0,.0068+i*.0067),.073,rubber,n=28)
        for z in (.004,.011):
            s.box((0,-.106,z),(.031,.114,.006),'sp_ply',bevel=.003)
        s.box((0,-.106,.0074),(.032,.115,.0028),'sp_wood',bevel=.001)
        # Rounded grip, two blond wood inlays and a chamfered dark toe.
        for sign in (-1,1):
            s.rod((sign*.012,-.159,.008),(sign*.012,-.059,.008),.0074,'sp_ply',n=12)
            s.box((.0075*sign,-.112,.014),(.0025,.091,.001),'sp_wood')
        s.box((0,-.162,.0073),(.036,.01,.014),'sp_cap',bevel=.003)
        s.collider((0,0,.0068),(.121,.133,.0136),surface='rubber')


def _table(s, i):
    p = (TABLE_X,TABLE_YS[i],Z)
    h, w, length, net_h = .76,1.525,2.74,.1525
    name = 'table_'+str(i+1)
    s.extras['sports'].append(dict(id=name,kind='table',sport='pingpong',
                                  p=plus(p,(0,0,h)),normal=(0,0,1),
                                  width=w,length=length,netHeight=net_h))
    with s.group(p,name=name):
        # Two outdoor resin slabs, narrow steel fascia and a single level bounce plane.
        for k in (-1,1):
            s.box((0,k*.686,h-.016),(w,1.368,.032),'sp_table',bevel=.002)
            s.box((0,k*1.36,h+.0006),(w,.02,.0012),'sp_target')
            s.box((k*(w/2-.01),0,h+.0006),(.02,length-.04,.0012),'sp_target')
            s.box((k*.745,0,h-.05),(.028,2.736,.045),'sp_table_edge',bevel=.003)
            s.box((0,k*1.35,h-.05),(1.46,.024,.045),'sp_table_edge',bevel=.003)
        s.box((0,0,h+.0005),(.003,length-.04,.001),'sp_target')
        s.collider((0,0,h-.033),(w,length,.066),surface='table')
        for side in (-1,1):
            y = side*.86
            for x in (-.48,.48):
                s.rod((x,y,.015),(x,y,.69),.044,'sp_cobalt',n=14)
                s.rod((x,y,.01),(x,y,.032),.078,'sp_anchor')
                s.rod((x,y,.56),(x,y,.595),.047,'sp_steel')
                s.box((x,y,.7),(.11,.27,.042),'sp_blue_edge',bevel=.008)
                for d in (-1,1):
                    _beam(s,(x,y,.43),(x,y+.31*d,.68),.034,'sp_blue_edge')
            _beam(s,(-.47,y,.255),(.47,y,.255),.041)
            _beam(s,(-.64,y,.69),(.64,y,.69),.058)
            _beam(s,(side*.48,-1.18,.669),(side*.48,1.18,.669),.046)
            s.collider((0,y,.36),(1.04,.09,.69),surface='metal')
        # Net, tension posts, white binding and thumb screws.
        span = w/2+.1525
        for side in (-1,1):
            x = side*span
            s.box((side*.83,0,.714),(.195,.043,.032),'sp_table_edge',bevel=.003)
            s.box((side*.751,0,.73),(.05,.062,.076),'sp_blue_edge',bevel=.003)
            for near in (-1.,1.):
                s.rod((side*.740,near*.019,.74),(side*.783,near*.019,.74),
                      .005,'sp_bolt',n=6)
            s.rod((x,0,.71),(x,0,h+net_h+.003),.01,'sp_zinc',n=10)
            s.rod((x,0,h+net_h),(x,0,h+net_h+.009),.012,'sp_cap',n=8)
            s.rod((side*.79,0,.669),(side*.79,0,.722),.006,'sp_bolt',n=8)
            s.box((side*.79,0,.67),(.024,.012,.008),'sp_anchor',bevel=.002)
        s.box((0,0,h+net_h-.005),(2*span,.006,.01),'sp_target',bevel=.001)
        s.box((0,0,h+.0025),(2*span,.003,.005),'sp_table_net')
        mesh = _Cords()
        for j in range(1,131):
            x = span*(2*j/131-1)
            mesh.join((x,0,h),(x,0,h+net_h-.007))
        for j in range(1,11):
            z = h+.0136*j
            mesh.join((-span,0,z),(span,0,z))
        mesh.draw(s,.00092,'sp_table_net',n=3)
        s.collider((0,0,h+.5*net_h),(2*span,.007,net_h),surface='net')
        if i in (0,2):
            _bat(s,(-.465,-1.034,h+.0012),-.7+i*.28,True)
            _bat(s,(.49,.964,h+.0012),2.73-i*.31,False)


def _football_shell(s, radius):
    """Truncate an icosahedron, inflate each panel and recess its sewn edge."""
    phi = (1+sqrt(5))/2
    verts = np.array([np.roll([0.,a,b*phi],k)
                      for a in (-1,1) for b in (-1,1) for k in range(3)])
    neighbours = np.linalg.norm(verts[None]-verts[:,None],axis=2)<2.001
    np.fill_diagonal(neighbours,False)
    panels = [[2*v+verts[j] for j in np.flatnonzero(neighbours[i])]
              for i,v in enumerate(verts)]
    for i,j,k in combinations(range(12),3):
        if neighbours[i,j] and neighbours[j,k] and neighbours[k,i]:
            panels.append([2*verts[a]+verts[b] for a,b in
                           [(i,j),(j,i),(j,k),(k,j),(k,i),(i,k)]])
    pts,faces,uv = [],[],[]
    for points in panels:
        n = len(points)
        p = np.array(points)
        p /= np.linalg.norm(p,axis=1,keepdims=True)
        center = np.asarray(unit(p.mean(axis=0)))
        ux = np.asarray(unit(np.cross(center,p[0])))
        uy = np.cross(center,ux)
        p = p[np.argsort(np.arctan2(p@uy,p@ux))]
        # Coordinates on a single atlas. Adjacent panel edges follow the same
        # chord samples, leaving only the narrow dark sewn reveal.
        a = T*np.arange(n)/n
        outline = np.column_stack((np.cos(a),np.sin(a))) * PANEL_R
        u0 = .25 if n==5 else .75
        f0 = len(pts)
        pts.append(center*(radius+.001))
        uv.append((u0,.5))
        div = 5
        steps = n*div
        for j in range(1,div+1):
            t = j/div
            for k in range(steps):
                i = k//div
                w = (k%div)/div
                edge = p[i]*(1-w) + p[(i+1)%n]*w
                d = .984*t
                direction = unit((1-d)*center+d*edge)
                pts.append(times(direction,radius+.001-.00089*t**9))
                u,v = t*(outline[i]*(1-w)+outline[(i+1)%n]*w)
                uv.append((u0+u*.5,.5+v))
                cur = f0+1+(j-1)*steps+k
                nxt = f0+1+(j-1)*steps+(k+1)%steps
                if j==1:
                    faces.append((f0,cur,nxt))
                else:
                    faces.append((cur-steps,cur,nxt,nxt-steps))
    with s.group(rot=(.21,-.32,.1)):
        s.mesh(pts,faces,'sp_football',uv=uv,smooth=True)


def _ball(s, number, sport, surface_point, rotation):
    radius = BALL_R[sport]
    label,mass,friction,bounce = {
        'basketball':('篮球',.62,.62,.80),
        'football':('足球',.39,.57,.66),
        'pingpong':('乒乓球',.0027,.32,.89)
    }[sport]
    p = plus(surface_point,(0,0,radius+.002))
    obj = 'ball%02d'%number
    with s.actor(obj,'prop',p,mass=mass,friction=friction,restitution=bounce,
                 sport=sport,label=label,rot=rotation,radius=radius):
        if sport=='football':
            s.ball((0,0,0),radius,'sp_ball_core',hit=True,n=32)
            _football_shell(s,radius)
        else:
            s.ball((0,0,0),radius,'sp_'+sport,hit=True,n=52 if sport=='basketball' else 24)
    s.extras['sports'].append(dict(id=obj,kind='ball',sport=sport,p=p,
                                  normal=(0,0,1),radius=radius,mass=mass))


def build_sports(s):
    """Populate the three outdoor courts. Invoke once, in world coordinates."""
    _materials(s)
    s.extras['sports'] = []
    with s.section(s.zone,namespace=''):
        with s.group(name='football_pitch'):
            _pitch(s)
            _fence(s)
            _goal(s, True)
            _goal(s, False)
        with s.group(name='basketball_court'):
            _basket_floor(s)
            _hoop(s, True)
            _hoop(s, False)
        with s.group(name='table_tennis'):
            _table_floor(s)
            for j in range(4):
                _table(s,j)
        _ball(s,1,'basketball',(17.65,10.03,Z+.002),(.28,.24,-.22))
        _ball(s,2,'basketball',(12.42,23.6,Z),(-.25,.53,.88))
        _ball(s,3,'football',(-25.5,17.7,Z+.002),(.44,.29,.37))
        _ball(s,4,'football',(-11.87,12.94,Z),(-.82,.53,.38))
        _ball(s,5,'pingpong',(33.53,TABLE_YS[0]-.99,Z+.76),(.52,.23,-.5))
        _ball(s,6,'pingpong',(33.03,TABLE_YS[2]+.78,Z+.76),(-.91,.34,.2))


if __name__ == '__main__':
    import sys
    if '--textures' in sys.argv:
        _textures()
