"""Blender background Cycles weather studies, +Z, metres. No edits to the scene authoring scripts."""
import argparse, json, math, sys, time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--case',default='willow')
parser.add_argument('--weather',choices=['rain','snow','fog','drizzle'],default='rain')
parser.add_argument('--width',type=int,default=960)
parser.add_argument('--height',type=int,default=0)
parser.add_argument('--samples',type=int,default=16)
parser.add_argument('--frames',type=int,default=1)
parser.add_argument('--offset',type=int,default=0)
parser.add_argument('--jpeg',action='store_true')
parser.add_argument('--ev',type=float,default=0.)
parser.add_argument('--density',type=float)
parser.add_argument('--plain',action='store_true')
parser.add_argument('--timeline',action='store_true')
parser.add_argument('--checks',action='store_true')
parser.add_argument('--select',default='')
parser.add_argument('--worker',default='')
A=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
A.out.mkdir(exist_ok=True,parents=True)
args=[str(A.folder),'--output',str(A.out),'--width',str(A.width),'--height',str(A.height or int(A.width*9/16)),
      '--samples',str(A.samples),'--exposure',str(A.ev)]
if A.jpeg:args.append('--jpeg')
sys.argv=[sys.argv[0],'--',*args]
# Load the frozen renderer against the original project root and stop before
# its shot dispatch, leaving the shared object library intact.
source=(HERE/'render_snapshot.py').read_text().split('infos=meta[\'cameras\']')[0]
if A.weather=='snow':
    # Winter: preserve woody shoots, remove seasonal leaves and blossoms.
    source=source.replace(" mesh=bpy.data.meshes.new(label)", """ if label.startswith(('willow','plane','far_willow','far_plane','peony','rose')):
  hide=[i for i,k in enumerate(rec['slot']) if k.endswith(('_spray','_sprays')) or '_blade' in k]
  keep=~np.isin(m,hide)
  f,m=f[keep],m[keep]
 mesh=bpy.data.meshes.new(label)""")
view={'__file__':str(Path.cwd()/'src'/'render.py'),'__name__':'campus_weather'}
exec(compile(source,'render_snapshot.py','exec'),view)
sc=view['sc'];meta=view['meta']
presets={
    # Exposure, extinction, wind, rain rate in mm/h or snow water equivalent
    'rain':(.58,.0063,(1.17,.78),32.),
    'drizzle':(.68,.010,(.4,.28),3.5),
    'snow':(.284,.0059,(.79,.27),4.8),
    'fog':(.35,.027,(.08,.10),0.)
}
ev,density,wind,rate=presets[A.weather]
if A.density is not None:density=A.density
snow=A.weather=='snow';rain=A.weather in ('rain','drizzle')
shots={
 'shoulder': ((-1.502,10.86,.44),(-1.24,17.9,.49),47.,.17),
 'bench': ((24.,34.26,1.26),(24.69,37.49,.71),46.,.16),
 'powder': ((-.57,8.24,.48),(.26,36.,1.66),32.,.31),
 'aerial': ((-13.,5.,23.),(.44,43.,4.1),19.,.05),
 'willow': ((-.72,8.04,.697),(.2,44.85,2.46),31.,.46),
 'gate': ((.075,-7.56,1.391),(.018,18.91,1.89),29.,.61),
 'front': ((-.46,26.2,1.38),(-.33,54.64,5.84),25.,.11),
 'corridor': ((-8.66,56.35,1.65),(7.72,55.36,1.81),23.,.63),
 'impact': ((19.87,22.43,.153),(18.12,28.47,.40),39.,.36),
 'rim': ((20.02,24.94,.281),(18.14,30.42,1.47),27.,.34),
 'court': ((22.15,13.96,.48),(17.56,39.23,2.66),31.,.33),
 'ball': ((-26.42,16.16,.276),(-25.14,17.97,.309),31.,.25),
 'roof': ((19.,-5.8,31.),(-2.,42.,2.4),23.,.05),
 'balcony': ((4.51,56.03,5.623),(-.32,32.,2.94),26.,.23),
 'path': ((-.23,20.77,1.32),(.18,55.12,4.43),34.,.35),
 'flag': ((-3.8,38.24,1.08),(.28,53.91,3.04),26.,.05),
 'wall': ((-6.34,52.34,.93),(-12.64,51.42,1.93),29.,.16),
 'glass': ((26.57,48.76,5.53),(24.67,32.59,1.85),34.,.47),
 'rack': ((26.69,48.78,5.56),(24.72,32.59,1.97),37.,.47),
 'book': ((26.71,49.26,5.56),(25.3,32.59,1.59),33.,.41)
}
timeline=[]
if A.timeline or A.checks:
    sys.path.insert(0,str(HERE))
    from story import frames,reel
    line=frames()
    selected=set(map(int,A.select.split(','))) if A.select else set()
    if A.checks:
        for s in reel():
            group=[k['frame'] for k in line if k['case']==s.key]
            selected.update([group[0],group[len(group)//2],group[-1]])
    timeline=[v for v in line if v['weather']==A.weather and (not selected or v['frame'] in selected)]
    cases=list(dict.fromkeys(v['case'] for v in timeline))
else:cases=A.case.split(',')
p0,target,lens,comp=shots[cases[0]]
camera=view['make_cam']({'id':'气象 · '+A.case})
shot=dict(id=A.case,p=p0,look=target,sky='overcast',ev=ev+comp,lens=lens)
view['aim'](camera,shot)
view['image_settings'](shot)
sc.cycles.denoising_use_gpu=True
sc.render.image_settings.quality=98
sc.cycles.blur_glossy=.12
sc.cycles.sample_clamp_indirect=4.5
sc.render.use_persistent_data=True
sc.cycles.max_bounces=max(6,sc.cycles.max_bounces)
sc.cycles.volume_bounces=0
sc.cycles.transparent_max_bounces=24
sc.cycles.filter_width=1.28
# Annual rain and snow leave under-canopy gaps, particularly beneath the avenue.
SIZE=1536
H=np.full((SIZE,SIZE),-.02,np.float32)
C=np.zeros_like(H)
X0,Y0=-64.,-24.
S=SIZE/128.
def pad(x0,x1,y0,y1,z):
    u,v=slice(round((y0-Y0)*S),round((y1-Y0)*S)),slice(round((x0-X0)*S),round((x1-X0)*S))
    H[u,v]=np.maximum(H[u,v],z)
pad(-38.03,38.03,55.18,66.08,7.66)
for sign in [-1,1]:
    pad(*sorted((sign*12.43,sign*38.0)),47.49,55.45,7.66)
    pad(sign*14.7-2.18,sign*14.7+2.18,47.55,55.58,8.83)
pad(3.21,7.44,-.22,4.77,3.25);pad(-45.29,-41.99,36.66,42.18,2.756)
for a,b,start in ((-4.28,-2.125,1.76),(2.122,6.78,4.92)):
    for c,d in ((start,9.41),(11.82,22.53),(25.108,34.64)):pad(a,b,c,d,.124)
for a in [-7.64,2.68]:pad(a,a+4.96,48.45,50.043,.208)
for x in [11.7,16.28,21.72,27.54,32.008,35.406]:pad(x-.87,x+.87,36.43,38.44,.165)
for plant in meta['plants']:
    k=plant['family']
    if k not in ('willow','plane','cypress'):continue
    x,y,_=plant['p'];sx,sy,_=plant['scale']
    R={'willow':3.35,'plane':4.47,'cypress':.87}[k]
    u,v=(x-X0)*S,(y-Y0)*S
    i,j=max(0,round(u-S*R*sx)),min(SIZE,round(u+S*R*sx))
    m,n=max(0,round(v-S*R*sy)),min(SIZE,round(v+S*R*sy))
    if i>=j or m>=n:continue
    yy,xx=np.mgrid[m:n,i:j]
    d=np.hypot((xx-u)/(R*sx),(yy-v)/(R*sy))+.115*np.sin(xx*.26)*np.cos(yy*.25)
    C[m:n,i:j]=np.maximum(C[m:n,i:j],np.clip((1.-d)*2.4,0.,.94))
mask=bpy.data.images.new('屋面与冠荫',width=SIZE,height=SIZE,float_buffer=True)
mask.colorspace_settings.name='Non-Color'
rgba=np.ones((SIZE,SIZE,4),np.float32)
rgba[:,:,0]=H/32;rgba[:,:,1]=C;rgba[:,:,2]=0.
if snow:
    # Near drains and the kerb over flowing snowmelt, wet aggregate is
    # visible through a thinner, coarser granular deposit.
    Y,X=np.mgrid[:SIZE,:SIZE].astype(np.float32)/S
    Y+=Y0;X+=X0
    thin=np.exp(-((abs(X)-1.93)/.54)**2)*np.clip(Y*.5,0.,1.)*np.clip(36-Y,0.,1.)*.124
    for y in (3.5,18.,32.3):
        thin+=np.exp(-((abs(X)-1.9)/.29)**2-((Y-y)/.56)**2)*.22
    rgba[:,:,2]=thin
    del Y,X,thin
mask.pixels.foreach_set(rgba.ravel());mask.update()
del rgba

GROUND={'street','patio','entryRoad','boulevard','paverJoint','tileTrim','blacktop','roadMark','paver','whiteLine','stepGray','sp_border','sp_acrylic','sp_key','sp_line','sp_tile','sp_rubber_edge','sp_boundary','sp_turf_edge'}
GRASS={'sp_turf','sp_inlay','sp_blade','walk_lawn','garden','dirt','flora_litter','flora_blades'}
VERTICAL={'facade','creamTile','ivoryTile','guardTile','blackStone','home_cement','home_wall','sill','clayPot','statue','flagStone','avenue_wood','arch_wood'}
TOP={'home_low','home_felt','home_rosetile','home_crown','home_slate','home_offwhite','home_drip','sp_table','powder','coping','stone','sp_cobalt','tileRoof','woodEnd','steel','galv','railSatin','lead','sp_steel','sp_post','maroon','oak','sash','windowsill','stepGray','home_roof','sp_blue_edge'}
animated=[]
ripple=None
if rain and 'impact' in cases:
    ripple=bpy.data.images.new('操场 · 水波',width=1536,height=1536,float_buffer=True)
    ripple.colorspace_settings.name='Non-Color'
    ripple.pixels.foreach_set(np.zeros(len(ripple.pixels),dtype=np.float32))
    ripple.update()
def weather_material(k,mat):
    d=meta['materials'].get(k,{})
    leaf=d.get('leaf') or k in ('avenue_leaf','arch_leaf')
    plant=leaf or '_bark' in k or k.endswith('_knots')
    ground=k in GROUND;grass=k in GRASS
    if not (ground or grass or plant or k in VERTICAL or k in TOP):return
    nt=mat.node_tree;nodes,links=nt.nodes,nt.links
    bs=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:return
    count=0
    def n(code):
        nonlocal count
        o=nodes.new('ShaderNode'+code);o.location=(-1690+165*(count%9),-1400-220*(count//9));count+=1
        return o
    def setv(socket,value):
        if hasattr(value,'node'):links.new(value,socket)
        elif socket.type=='RGBA' and isinstance(value,(int,float)):socket.default_value=(value,value,value,1.)
        else:socket.default_value=value
    def val(socket):
        if socket.is_linked:return socket.links[0].from_socket
        x=socket.default_value
        return tuple(x) if hasattr(x,'__len__') else x
    def op(code,a,b):
        v=n('Math');v.operation=code;setv(v.inputs[0],a);setv(v.inputs[1],b);return v.outputs[0]
    def mix(f,a,b,mode='MIX'):
        x=n('MixRGB');x.blend_type=mode
        for j,v in enumerate((f,a,b)):setv(x.inputs[j],v)
        return x.outputs[0]
    def ramp(a,lo,hi,out0=0.,out1=1.):
        v=n('MapRange');v.clamp=True
        for j,x in enumerate((a,lo,hi,out0,out1)):setv(v.inputs[j],x)
        return v.outputs[0]
    def noise(p,scale,detail=4.,rough=.62):
        v=n('TexNoise');setv(v.inputs[0],p);setv(v.inputs['Scale'],scale)
        setv(v.inputs['Detail'],detail);setv(v.inputs['Roughness'],rough)
        return v.outputs[0]
    geo=n('NewGeometry');xyz=geo.outputs['Position'];norm=geo.outputs['Normal']
    def zpart(vec):
        v=n('SeparateXYZ');setv(v.inputs[0],vec);return v.outputs[2]
    uv=n('VectorMath');uv.operation='MULTIPLY_ADD';setv(uv.inputs[0],xyz)
    uv.inputs[1].default_value=(1/128,1/128,0);uv.inputs[2].default_value=(.5,.1875,0)
    im=n('TexImage');im.image=mask;im.extension='CLIP';setv(im.inputs[0],uv.outputs[0])
    sep=n('SeparateXYZ');setv(sep.inputs[0],im.outputs[0])
    exposed=op('GREATER_THAN',op('ADD',zpart(xyz),.093),op('MULTIPLY',sep.outputs[0],32.))
    shade=sep.outputs[1];up=zpart(norm)
    body=bs.inputs;original=val(body['Base Color'])
    if snow:
        if plant or grass:
            desat=n('HueSaturation')
            setv(desat.inputs['Color'],original)
            setv(desat.inputs['Saturation'],.55)
            original=desat.outputs[0]
        horizontal=ramp(up,.14,.68)
        cover=op('MULTIPLY',horizontal,exposed)
        grain=noise(xyz,4.8,4.3)
        layer=noise(xyz,.92,5.)
        snowfield=op('ADD',op('MULTIPLY',grain,.33),op('MULTIPLY',layer,.67))
        shelter=.137 if not plant else .033
        snowfield=op('SUBTRACT',snowfield,op('MULTIPLY',shade,shelter))
        if ground:
            snowfield=op('SUBTRACT',snowfield,sep.outputs[2])
            snowfield=op('ADD',snowfield,ramp(noise(xyz,77.,2.),.31,.69,-.044,.038))
            original=mix(.48,original,(.32,.38,.41,1.),'MULTIPLY')
        depth=(.302 if ground else (.232 if grass else (.355 if leaf else .293)))
        laid=ramp(snowfield,depth-.10,depth+.10)
        white=mix(grain,(.56,.65,.76,1.),(.94,.966,1.,1.))
        tint=op('MULTIPLY',cover,laid)
        winter_tint=mix(tint,original,white)
        setv(body['Base Color'],winter_tint)
        for translucent in [a for a in nodes if a.type=='BSDF_TRANSLUCENT']:
            setv(translucent.inputs['Color'],winter_tint)
        setv(body['Roughness'],mix(tint,val(body['Roughness']),(.79,)*4))
        if ground:
            bump=n('Bump');setv(bump.inputs['Height'],op('ADD',grain,op('MULTIPLY',laid,.22)))
            setv(bump.inputs['Distance'],.026);setv(bump.inputs['Strength'],.42)
            setv(body['Normal'],bump.outputs[0])
        return
    # Dry under the overhang, diffuse darkening on porous surfaces, and
    # a second specular lobe from the continuous film on wet pavement.
    wet=.98 if rain else .39
    if k in VERTICAL:wet*=.53
    if grass:wet*=.73
    amount=op('MULTIPLY',exposed,wet)
    dark=(.36,.41,.46,1.) if ground else ((.63,.72,.71,1.) if plant else (.62,.65,.70,1.))
    setv(body['Base Color'],mix(amount,original,dark,'MULTIPLY'))
    rough=val(body['Roughness'])
    setv(body['Roughness'],mix(amount,rough,(.29 if ground else .43,)*4))
    if ground and rain:
        standing=noise(xyz,.77,6.,.664)
        pool=ramp(standing,.453 if A.weather=='rain' else .52,.54 if A.weather=='rain' else .61)
        h=op('MULTIPLY',amount,ramp(up,.2,.93))
        gloss=op('MULTIPLY',h,ramp(pool,0.,1.,.61,1.))
        setv(body['Coat Weight'],gloss)
        setv(body['Coat Roughness'],ramp(pool,0.,1.,.225,.033))
        setv(body['Coat IOR'],1.333)
        vor=n('TexVoronoi');vor.voronoi_dimensions='2D';vor.feature='F1'
        setv(vor.inputs['Vector'],xyz);setv(vor.inputs['Scale'],3.34)
        dist=vor.outputs['Distance']
        phase=op('ADD',op('MULTIPLY',dist,47.),op('MULTIPLY',vor.outputs['Color'],18.))
        clock=n('Value');clock.outputs[0].default_value=0.;animated.append(clock)
        angle=op('SUBTRACT',phase,clock.outputs[0])
        oscillation=op('SINE',angle,0.)
        envelope=op('MULTIPLY',ramp(dist,.045,.17),ramp(dist,.22,.52,1.,0.))
        rings=op('MULTIPLY',oscillation,op('MULTIPLY',pool,envelope))
        if ripple and k.startswith('sp_'):
            local=n('VectorMath');local.operation='MULTIPLY_ADD';setv(local.inputs[0],xyz)
            local.inputs[1].default_value=(1/6,1/6,0);local.inputs[2].default_value=(-16./6,-22./6,0)
            wetmap=n('TexImage');wetmap.image=ripple;wetmap.extension='CLIP'
            setv(wetmap.inputs[0],local.outputs[0])
            rings=op('ADD',rings,op('MULTIPLY',wetmap.outputs[0],ramp(pool,0.,1.,.31,.83)))
        bump=n('Bump');setv(bump.inputs['Height'],rings)
        setv(bump.inputs['Distance'],.00047 if A.weather=='rain' else .00014)
        setv(bump.inputs['Strength'],.44)
        setv(body['Coat Normal'],bump.outputs[0])
    elif rain:
        setv(body['Coat Weight'],op('MULTIPLY',amount,.43 if plant else .19))
        setv(body['Coat IOR'],1.333);setv(body['Coat Roughness'],.145 if plant else .24)
for (k,off),mat in view['material_cache'].items():weather_material(k,mat)

def atmosphere():
    if density<=0:return
    bpy.ops.mesh.primitive_cube_add(size=2.,location=(0,35,30))
    air=bpy.context.object;air.name='低层水汽';air.scale=(125,125,36.)
    air.visible_shadow=False;air.visible_diffuse=False;air.visible_glossy=False
    m=bpy.data.materials.new('空气 · 水雾');m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    scatter=nt.nodes.new('ShaderNodeVolumeScatter')
    scatter.inputs['Density'].default_value=density
    scatter.inputs['Color'].default_value=(.76,.85,.94,1.)
    scatter.inputs['Anisotropy'].default_value=.26
    sink=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(scatter.outputs[0],sink.inputs['Volume'])
    air.data.materials.append(m)
atmosphere()
sys.path.insert(0,str(HERE))
from drops import Drift
from gust import Wind
from window import Beads
beads=Beads(sc) if rain and set(cases).intersection({'glass','rack','book'}) else None
if snow:
    from powder import deposit
    deposit(sc)
breeze=Wind(meta,A.folder,math.hypot(*wind))
particles=Drift(sc,A.weather,rate,wind,H,C,X0,Y0,S) if rate>0 and not A.plain else None
if particles:particles.ripple=ripple
if timeline:
    from wind_snapshot import distribute
    for info in distribute(timeline,A.out,A.worker,A.jpeg,batch=8):
        t=info['local']
        shot=dict(info)
        shot['ev']+=ev
        view['aim'](camera,shot)
        breeze.apply(info['secs'])
        if beads and info['indoor']:beads.advance(t)
        if particles:particles.advance(shot,t,info['origin'])
        for clock in animated:clock.outputs[0].default_value=t*35.
        view['render'](shot)
    cases=[]
for label in cases:
    p0,target,lens,comp=shots[label]
    direction=(Vector(target)-Vector(p0)).normalized()
    speed={'glass':.04,'ball':.045,'balcony':.033,'roof':.46,'corridor':.17,'gate':.18}.get(label,.27)
    for frame in range(A.offset,A.offset+A.frames):
        t=frame/24.
        pos=Vector(p0)+direction*(speed*t)
        shot=dict(id=f'{label}_{A.weather}_{frame:04d}',p=list(pos),look=target,sky='overcast',ev=ev+comp,lens=lens)
        if label in ('glass','ball'):
            shot.update(aperture=5.6,focus=2.11 if label=='ball' else 6.8)
        elif label!='roof':
            shot.update(aperture=7.1,focus=8.0)
        if label=='rack':shot.update(aperture=4.2,focus=1.108)
        if label=='shoulder':shot.update(aperture=5.6,focus=2.3)
        if label=='bench':shot.update(aperture=4.2,focus=3.46)
        if label=='impact':shot.update(aperture=5.8,focus=1.4)
        if beads and label in ('glass','rack','book'):beads.advance(t)
        view['aim'](camera,shot)
        breeze.apply(t)
        if particles:particles.advance(shot,t,p0)
        for clock in animated:clock.outputs[0].default_value=t*35.
        view['render'](shot)
print('ALL DONE',flush=True)
