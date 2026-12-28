"""Read the common campus geometry into a fully editable Cycles scene.
blender -b -t 12 --python-exit-code 1 -P src/render.py -- build/cycles --shots school,gate --width 1440 --samples 64
"""
import bpy,sys,math,json,time,os,argparse,collections
from mathutils import Vector,Quaternion,Matrix
from pathlib import Path
import numpy as np
from math import pi
P=argparse.ArgumentParser()
P.add_argument('folder',type=Path);P.add_argument('--output',type=Path,default=Path('render'))
P.add_argument('--shots',default='');P.add_argument('--samples',type=int,default=32);P.add_argument('--width',type=int,default=1280)
P.add_argument('--height',type=int,default=0);P.add_argument('--sky',default='');P.add_argument('--save',default='');P.add_argument('--name',default='')
P.add_argument('--pack',action='store_true');P.add_argument('--cpu',action='store_true');P.add_argument('--noground',action='store_true')
P.add_argument('--exposure',type=float,default=0);P.add_argument('--film',default='');P.add_argument('--preset',default='preview')
P.add_argument('--jpeg',action='store_true');P.add_argument('--dof',type=float,default=0)
P.add_argument('--camera-json',default='');P.add_argument('--transform',default='AgX');P.add_argument('--look',default='AgX - Medium High Contrast')
P.add_argument('--extra-light',type=float,default=1.);P.add_argument('--single',default='')
P.add_argument('--no-skip',action='store_true')
P.add_argument('--cinema',action='store_true')
P.add_argument('--gpu-denoise',action='store_true')
P.add_argument('--max-noise',type=float,default=0.)
P.add_argument('--format',default='')
P.add_argument('--worker',default='')
P.add_argument('--shutter',type=float,default=0.)
P.add_argument('--seed',type=int,default=1704)
P.add_argument('--atelier',action='store_true',help='use photographic materials and lighting')
P.add_argument('--thin-pane',action='store_true',help='use angle-dependent transmission on both faces of unsplit glass')
P.add_argument('--timeline',default='',help='full frame list for motion-blur interpolation')
P.add_argument('--first-camera',default='')
A=P.parse_args(sys.argv[sys.argv.index('--')+1:])
A.output=A.output.resolve();A.output.mkdir(parents=True,exist_ok=True)
root=A.folder.resolve()
meta=json.loads((root/'scene.json').read_text())
base=Path(__file__).resolve().parent.parent
HDR=base/'cc'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
if not A.cpu:
 cp=bpy.context.preferences.addons['cycles'].preferences
 for driver in ['OPTIX','CUDA']:
  try:
   cp.compute_device_type=driver
   cp.refresh_devices()
   for d in cp.devices:d.use=d.type==driver
   if any(d.use for d in cp.devices):
    sc.cycles.device='GPU';print('Using',driver,[(d.type,d.name) for d in cp.devices if d.use],flush=True);break
  except Exception as e:print(e)
 if sc.cycles.device!='GPU':raise RuntimeError('No Cycles GPU. Specify --cpu for CPU runs.')
sc.unit_settings.system='METRIC'
sc.render.resolution_percentage=100
sc.render.fps=24
sc.render.film_transparent=False
sc.render.use_file_extension=True
sc.render.use_persistent_data=True
sc.cycles.samples=A.samples;sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
sc.cycles.denoising_use_gpu=A.gpu_denoise and not A.cpu
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.015 if A.samples>=80 else (.026 if A.samples>=32 else .055)
if A.max_noise:sc.cycles.adaptive_threshold=A.max_noise
sc.cycles.max_bounces=8 if A.samples>=48 else 6;sc.cycles.diffuse_bounces=5 if A.samples>=48 else 3
sc.cycles.glossy_bounces=4;sc.cycles.transmission_bounces=6;sc.cycles.transparent_max_bounces=20
sc.cycles.sample_clamp_indirect=6.;sc.cycles.blur_glossy=.6
sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False
sc.cycles.filter_width=1.17;sc.cycles.seed=A.seed
sc.cycles.use_auto_tile=False
sc.view_settings.view_transform=A.transform
try:sc.view_settings.look=A.look
except TypeError:pass
sc.render.image_settings.file_format='JPEG' if A.jpeg else 'PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.quality=96;sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=20
sc.render.image_settings.color_management='FOLLOW_SCENE'
sc.render.dither_intensity=1.0
if A.cinema:
 sc.render.image_settings.quality=99
 sc.cycles.transparent_max_bounces=18
 sc.cycles.adaptive_min_samples=12
 sc.cycles.blur_glossy=.39
if A.format=='png16':sc.render.image_settings.color_depth='16'
storage={};images={};material_cache={};collections_={}
def coll(name,parent=None):
 if name in collections_:return collections_[name]
 c=bpy.data.collections.new(name);(parent or sc.collection).children.link(c)
 collections_[name]=c;return c
def bucket(zone):
 if zone.startswith('room_'):return coll('教室 · '+zone[5:],coll('05  室内空间'))
 if zone.startswith('shell') or zone.startswith('wing') or zone.startswith('hall'):return coll(zone,coll('02  教学楼'))
 if zone.startswith('housing') or zone=='distant':return coll(zone,coll('06  家属区背景'))
 if zone.startswith('plant') or zone.startswith('green'):return coll(zone,coll('04  植栽'))
 if zone in ('sports','play','court'):return coll(zone,coll('03  运动场'))
 return coll(zone,coll('01  庭院与入口'))
def rgb(h):
 if isinstance(h,str):
  c=[int(h.lstrip('#')[i:i+2],16)/255 for i in (0,2,4)]
  return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c)
 return tuple(h[:3])
def quat(q):return Quaternion((q[3],q[0],q[1],q[2]))
def set_pose(ob,a):
 ob.location=a['p'];ob.rotation_mode='QUATERNION';ob.rotation_quaternion=quat(a['q'])
 if 'scale' in a:ob.scale=a['scale']
def mat_image(file,linear=False):
 k=file,linear
 if k not in images:
  path=meta['assets'].get(str(file),str(file))
  if not Path(path).is_absolute():path=str(base/path)
  if not Path(path).exists() and '/' in str(file):
   family,name=str(file).split('/',1)
   path=str(base/{'cc':'cc','in':'interiors','fx':'assets'}.get(family,family)/name)
  im=bpy.data.images.load(path,check_existing=False)
  if linear:im.colorspace_settings.name='Non-Color'
  if not str(file).startswith('/'):im.name=str(file).replace('/',' · ')
  images[k]=im
 return images[k]
def make_material(name,off=False):
 k=(name,off)
 if k in material_cache:return material_cache[k]
 d=meta['materials'][name]
 mat=bpy.data.materials.new(name+(' · 熄' if off else ''))
 mat.use_nodes=True
 nodes=mat.node_tree.nodes;links=mat.node_tree.links;nodes.clear()
 def new(typ,x,y):
  o=nodes.new(typ);o.location=(x,y);return o
 def plug(a,b):links.new(a,b)
 bs=new('ShaderNodeBsdfPrincipled',100,150)
 sink=new('ShaderNodeOutputMaterial',740,180)
 col=(*rgb(d['color']),1)
 mat.diffuse_color=(*col[:3],float(d.get('alpha',1)))
 mat.roughness=float(d['rough']);mat.metallic=float(d['metal'])
 bs.inputs['Base Color'].default_value=col
 bs.inputs['Roughness'].default_value=float(d['rough'])
 bs.inputs['Metallic'].default_value=float(d['metal'])
 bs.inputs['IOR'].default_value=d.get('ior',1.46)
 bs.inputs['Specular IOR Level'].default_value=d.get('spec',.45)
 if d.get('clearcoat'):bs.inputs['Coat Weight'].default_value=d['clearcoat']
 def tex(key,x,y,linear):
  t=new('ShaderNodeTexImage',x,y);t.image=mat_image(d[key],linear);t.interpolation='Linear'
  return t
 def factor(c,white,x,y):
  m=new('ShaderNodeMixRGB',x,y);m.blend_type='MULTIPLY';m.inputs[0].default_value=1.;plug(c,m.inputs[1]);m.inputs[2].default_value=white
  return m.outputs[0]
 colorout=alpha=None
 if d.get('tex'):
  t=tex('tex',-940,420,False)
  colorout=t.outputs['Color']
  gain=float(d.get('gain',1))
  if min(col[:3])<.999 or gain!=1:
   colorout=factor(colorout,tuple(gain*c for c in col[:3])+(1,),-400,460)
  plug(colorout,bs.inputs['Base Color'])
  if d.get('cutoff') is not None or d.get('leaf') or d.get('rgba') or d.get('useAlpha') or d['tex'].lower().endswith(('.png','.webp')):
   alpha=t.outputs['Alpha']
 if d.get('roughMap'):
  c=tex('roughMap',-940,-30,True).outputs['Color']
  mix=new('ShaderNodeMath',-385,-20);mix.operation='MULTIPLY';mix.inputs[1].default_value=d.get('roughGain',1)
  plug(c,mix.inputs[0]);plug(mix.outputs[0],bs.inputs['Roughness'])
 if d.get('normal'):
  t=tex('normal',-940,-480,True)
  norm=new('ShaderNodeNormalMap',-321,-327);norm.inputs['Strength'].default_value=d.get('nStrength',.78)
  plug(t.outputs['Color'],norm.inputs['Color']);plug(norm.outputs['Normal'],bs.inputs['Normal'])
 if d.get('alphaMap'):alpha=tex('alphaMap',-940,830,True).outputs[0]
 if alpha is not None:
  if d.get('cutoff',0)>0:
   mathnode=new('ShaderNodeMath',-367,769);mathnode.operation='GREATER_THAN'
   plug(alpha,mathnode.inputs[0]);mathnode.inputs[1].default_value=d['cutoff'];alpha=mathnode.outputs[0]
  plug(alpha,bs.inputs['Alpha'])
 if d['emit']>0:
  if colorout is not None:plug(colorout,bs.inputs['Emission Color'])
  else:bs.inputs['Emission Color'].default_value=col
  bs.inputs['Emission Strength'].default_value=0. if off else d['emit']
  if off:bs.inputs['Base Color'].default_value=(.1,.11,.105,1.)
 result=bs.outputs[0]
 if d.get('glass') or d.get('transmission'):
  # Thin panes keep daylight, with reflection governed by Fresnel. No double refraction on flat boundary panes.
  fr=new('ShaderNodeFresnel',-140,680);fr.inputs['IOR'].default_value=d.get('ior',1.49)
  if A.thin_pane and d.get('glass'):
   # Straight shadow rays, including the second slab boundary, use the external
   # incident angle. Reverse Cycles' reciprocal IOR on back-facing geometry.
   eta=d.get('ior',1.49)
   back=new('ShaderNodeNewGeometry',-631,859)
   select=new('ShaderNodeMath',-386,676);select.operation='MULTIPLY_ADD'
   select.inputs[1].default_value=1./eta-eta;select.inputs[2].default_value=eta
   plug(back.outputs['Backfacing'],select.inputs[0]);plug(select.outputs[0],fr.inputs['IOR'])
  mult=new('ShaderNodeMath',85,690);mult.operation='MULTIPLY_ADD';mult.inputs[1].default_value=.86;mult.inputs[2].default_value=d.get('haze',.006)
  plug(fr.outputs[0],mult.inputs[0])
  tr=new('ShaderNodeBsdfTransparent',100,455)
  tr.inputs[0].default_value=tuple(.957+.037*c for c in col[:3])+(1,)
  bs.inputs['Metallic'].default_value=1.;bs.inputs['Base Color'].default_value=(.92,.965,1,1)
  mix=new('ShaderNodeMixShader',480,380);plug(mult.outputs[0],mix.inputs[0]);plug(tr.outputs[0],mix.inputs[1]);plug(result,mix.inputs[2]);result=mix.outputs[0]
 elif d.get('leaf'):
  # Light crossing a leaf uses the same cutout as its front surface.
  trans=new('ShaderNodeBsdfTranslucent',90,550)
  if colorout is not None:plug(colorout,trans.inputs['Color'])
  else:trans.inputs['Color'].default_value=col
  leafout=trans.outputs[0]
  if alpha is not None:
   transparent=new('ShaderNodeBsdfTransparent',80,840)
   cover=new('ShaderNodeMixShader',330,738);plug(alpha,cover.inputs[0]);plug(transparent.outputs[0],cover.inputs[1]);plug(leafout,cover.inputs[2]);leafout=cover.outputs[0]
  mix=new('ShaderNodeMixShader',525,410);mix.inputs[0].default_value=d.get('translucent',.27)
  plug(result,mix.inputs[1]);plug(leafout,mix.inputs[2]);result=mix.outputs[0]
 elif d.get('alpha',1)<1:
  tr=new('ShaderNodeBsdfTransparent',110,436)
  mix=new('ShaderNodeMixShader',455,400);mix.inputs[0].default_value=d['alpha']
  plug(tr.outputs[0],mix.inputs[1]);plug(result,mix.inputs[2]);result=mix.outputs[0]
 plug(result,sink.inputs['Surface'])
 material_cache[k]=mat
 return mat
def load_mesh(rec,label='建筑',off=False):
 with np.load(root/rec['file']) as data:
  p,n,uv,f,m=[data[k] for k in ['p','n','uv','f','m']]
 mesh=bpy.data.meshes.new(label)
 mesh.vertices.add(len(p));mesh.vertices.foreach_set('co',p.ravel())
 mesh.loops.add(f.size);mesh.loops.foreach_set('vertex_index',f.ravel())
 mesh.polygons.add(len(f));mesh.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype=np.int32))
 for matname in rec['slot']:mesh.materials.append(make_material(matname,off and meta['materials'][matname]['emit']>0))
 mesh.polygons.foreach_set('material_index',m)
 mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 mesh.update(calc_edges=True)
 tex=mesh.uv_layers.new(name='Surface',do_init=False)
 tex.uv.foreach_set('vector',uv[f.ravel()].ravel())
 bad=np.where(np.sum(n*n,axis=1)<.25)[0]
 if len(bad):n[bad]=[0,0,1]
 mesh.normals_split_custom_set_from_vertices(n.tolist())
 mesh.update()
 return mesh
def addmesh(rec,target):
 actor=None if rec['actor']<0 else meta['entities'][rec['actor']]
 label=rec['zone'] if not actor else actor['id']
 off=actor and actor.get('kind')=='toggle' and not actor.get('on',True)
 mesh=load_mesh(rec,label,off)
 ob=bpy.data.objects.new(label,mesh);target.objects.link(ob)
 if actor:
  set_pose(ob,actor);ob['交互']=actor.get('label',actor['kind'])
  if actor.get('open',False):
   if actor['kind']=='hinge':ob.rotation_quaternion=ob.rotation_quaternion@Quaternion(actor.get('axis',(0,0,1)),actor['angle'])
   elif actor['kind']=='slide':ob.location=ob.location+ob.rotation_quaternion@Vector(actor['delta'])
   elif actor['kind']=='screenRoll':ob.scale.z=.025
  if actor['kind']=='foldgate':
   data=np.empty(len(mesh.vertices)*3,dtype='f4')
   mesh.vertices.foreach_get('co',data)
   step=actor['span']/actor['steps']
   x=data[::3]
   driver=np.where(x>actor['span']-.232,actor['span'],np.clip(np.round(x/step)*step,0,actor['span']))
   x+=driver*(actor.get('value',1)-1)
   mesh.vertices.foreach_set('co',data);mesh.update()
 return ob
def addlight(name,kind,energy,co,color=(1,1,1),r=.2,target=None,shape='DISK',size_y=None):
 la=bpy.data.lights.new(name,kind);la.energy=energy;la.color=color
 ob=bpy.data.objects.new(name,la);coll('07  采光').objects.link(ob)
 ob.location=co
 if target is not None:ob.rotation_euler=(Vector(target)-Vector(co)).to_track_quat('-Z','Y').to_euler()
 if kind=='SUN':la.angle=r
 elif kind=='AREA':
  la.shape=shape;la.size=r;ob.visible_glossy=False
  if size_y:la.size_y=size_y
 else:la.shadow_soft_size=r
 return ob
settings={
 'day':('kloofendal_38d_partly_cloudy_puresky',-1.05,.67,1.54,4.54,(1,.898,.752),.016,.05),
 'clear':('kloofendal_43d_clear_puresky',-2.24,.78,1.61,5.21,(1,.92,.84),.012,.06),
 'morning':('kloofendal_43d_clear_puresky',-.55,.45,1.64,4.78,(1,.84,.70),.017,.12),
 'gold':('qwantani_late_afternoon_puresky',-2.51,.325,1.25,5.36,(1,.68,.37),.016,.30),
 'sunset':('qwantani_late_afternoon_puresky',-2.20,.262,1.11,5.10,(1,.57,.29),.016,.50),
 'evening':('qwantani_dusk_2_puresky',-2.63,.16,.204,0.,(1,.59,.29),.015,.8),
 'overcast':('kloofendal_overcast_puresky',-1.28,.69,1.29,0.,(1,.96,.93),.33,.2),
 'rain':('kloofendal_overcast_puresky',-1.28,.54,.54,0.,(1,.96,.93),.33,.45)}
suns=[];ext_lights=[]
def skin(key):
 if key==skin.prev:return settings[key][-1]
 skin.prev=key
 hd,az,el,strength,energy,color,radius,ev=settings[key]
 world=sc.world
 if world is None:world=bpy.data.worlds.new('洛阳天空');sc.world=world
 world.use_nodes=True;nodes=world.node_tree.nodes;links=world.node_tree.links;nodes.clear()
 def new(t,x,y):
  a=nodes.new(t);a.location=(x,y);return a
 env=new('ShaderNodeTexEnvironment',-520,100);file=HDR/(hd+'.hdr')
 env.image=mat_image(str(file))
 co=new('ShaderNodeTexCoord',-1050,100);rot=new('ShaderNodeVectorRotate',-805,100)
 rot.inputs['Axis'].default_value=(0,0,1);rot.inputs['Angle'].default_value=-.6283-az
 links.new(co.outputs['Generated'],rot.inputs['Vector']);links.new(rot.outputs[0],env.inputs[0])
 # A separate solar disk provides lower noise in branch and window shadows.
 cap=new('ShaderNodeVectorMath',-226,100);cap.operation='MINIMUM';cap.inputs[1].default_value=(8.,8.,8.)
 links.new(env.outputs[0],cap.inputs[0])
 bg=new('ShaderNodeBackground',10,99);bg.inputs['Strength'].default_value=strength
 links.new(cap.outputs[0],bg.inputs[0]);sink=new('ShaderNodeOutputWorld',232,100);links.new(bg.outputs[0],sink.inputs[0])
 pos=(100*math.cos(az)*math.cos(el),100*math.sin(az)*math.cos(el),100*math.sin(el))
 if not suns:suns.append(addlight('日照','SUN',energy,pos,color,radius,(0,0,0)))
 ob=suns[0];ob.location=pos;ob.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 ob.data.color=color;ob.data.energy=energy;ob.data.angle=radius
 for obj,pow in ext_lights:obj.data.energy=pow if key=='evening' else 0
 return ev
skin.prev=''
def light_sources():
 for k,d in enumerate(meta['lights']):
  kind=d['kind'].upper()
  ob=addlight(d.get('name',f"灯 · {k}"),kind,d.get('power',10.)*A.extra_light,d['p'],d.get('color',(1,.968,.929)),d.get('size',.3),d.get('target'),d.get('shape','DISK'),d.get('size_y'))
  if 'target' not in d:ob.rotation_euler=quat(d['q']).to_euler()
  if d.get('night'):ext_lights.append((ob,ob.data.energy))
def home():
 if A.single:
  active=set(A.single.split(','))
 else:active=None
 start=time.time()
 for i,rec in enumerate(meta['objects']):
  if active and rec['zone'] not in active:continue
  if A.noground and rec['zone']=='ground':continue
  addmesh(rec,bucket(rec['zone']))
 meshes={}
 for id,recs in meta['library'].items():
  meshes[id]=[load_mesh(rec,id) for rec in recs]
 for i,plant in enumerate(meta['plants']):
  if plant['id'] not in meshes:continue
  for mesh in meshes[plant['id']]:
   ob=bpy.data.objects.new(f"{plant['id']} · {i:03}",mesh);coll('04  植栽').objects.link(ob);set_pose(ob,plant)
 print(f"Campus assembled: {len(sc.objects)} objects, {len(material_cache)} materials in {time.time()-start:.2f}s",flush=True)
home()
light_sources()
art=None
if A.atelier:
 sys.path.insert(0,str(base/'src'))
 from atelier import PhotoSet
 art=PhotoSet(globals())
def make_cam(info,save=False):
 c=bpy.data.cameras.new(info['id'])
 o=bpy.data.objects.new(info['id'],c);coll('08  机位').objects.link(o)
 return o
def aim(o,info):
 c=o.data;o.location=info['p'];vec=Vector(info['look'])-Vector(info['p'])
 o.rotation_mode='QUATERNION';o.rotation_quaternion=vec.to_track_quat('-Z','Y')
 if info.get('roll'):o.rotation_quaternion=o.rotation_quaternion@Quaternion((0,0,1),info['roll'])
 c.lens=info['lens'];c.sensor_width=36;c.clip_start=.025;c.clip_end=1250.
 c.shift_y=info.get('shift',0.)
 ap=A.dof or info.get('aperture',0.)
 c.dof.use_dof=ap>0
 if ap>0:
  c.dof.aperture_fstop=ap;c.dof.aperture_blades=8;c.dof.focus_distance=info.get('focus',vec.length)
 sc.camera=o
def image_settings(info):
 ev=skin(A.sky or info.get('sky','day'))
 if art:ev+=art.grade(info)
 sc.view_settings.exposure=ev+info.get('ev',0.)+A.exposure
 sc.render.resolution_x=A.width
 sc.render.resolution_y=A.height or round(A.width/info.get('aspect',16/9)/2)*2
def render(info,suffix=''):
 filename=A.name or info['id']+suffix
 dest=A.output/(filename+('.jpg' if A.jpeg else '.png'))
 if not A.no_skip and dest.exists() and dest.stat().st_size>128:
  print('Previous frame exists',dest,flush=True);return
 start=time.time()
 image_settings(info)
 sc.render.filepath=str(dest.with_name(dest.stem+'.partial'+dest.suffix))
 bpy.ops.render.render(write_still=True)
 os.replace(sc.render.filepath,dest)
 print(f'FINISH {filename} {time.time()-start:.2f}s',flush=True)
def save_scene():
 path=Path(A.save).resolve()
 path.parent.mkdir(exist_ok=True,parents=True)
 bpy.context.preferences.filepaths.save_version=0
 if A.pack:bpy.ops.file.pack_all()
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    view=area.spaces.active
    view.region_3d.view_perspective='CAMERA';view.clip_end=1500
    view.overlay.show_overlays=False
    view.shading.type='SOLID';view.shading.color_type='TEXTURE'
 bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
 print('SAVED',path,flush=True)
infos=meta['cameras'][:]
if A.camera_json:infos+=json.loads(Path(A.camera_json).read_text())
lookup={}
for info in infos:
 o=make_cam(info);aim(o,info);lookup[info['id']]=(o,info)
if A.shots:
 ids=list(lookup) if A.shots=='all' else A.shots.split(',')
 for key in ids:
  o,info=lookup[key];aim(o,info);render(info)
if A.film:
 film=json.loads(Path(A.film).read_text())
 o=make_cam(dict(id='漫游'))
 fx=None
 if A.cinema:
  sys.path.insert(0,str(base/'src'))
  from filmfx import FilmDynamics
  fx=FilmDynamics(meta,root,base)
 sys.path.insert(0,str(base/'src'))
 from filmfx import distribute,shutter
 if A.shutter:
  timeline=Path(A.timeline) if A.timeline else base/'cluster/film.json'
  catalog={d['frame']:d for d in (json.loads(timeline.read_text()) if timeline.is_file() else film)}
 for frame in distribute(film,A.output,A.worker,A.jpeg,batch=3):
  if time.time()>=float(os.environ.get('LAST_START','1e12')):
   print('Scheduled final frame reached',flush=True)
   break
  if (A.output/(frame['id']+('.jpg' if A.jpeg else '.png'))).is_file() and not A.no_skip:continue
  tic=time.time()
  if fx:fx.apply(frame)
  aim(o,frame)
  if A.shutter:shutter(sc,o,aim,frame,catalog,fx,A.shutter)
  print(f"Dynamics {frame['id']} {time.time()-tic:.3f}s",flush=True)
  render(frame)
if A.save:
 o,info=lookup[A.first_camera] if A.first_camera else next(iter(lookup.values()));aim(o,info);image_settings(info)
 if meta.get('timeline'):
  from mathutils import Euler
  o=make_cam(dict(id='行走镜头'));sc.camera=o;prev=None
  for shot in meta['timeline']:
   aim(o,shot)
   if prev is not None and prev.dot(o.rotation_quaternion)<0:o.rotation_quaternion.negate()
   prev=o.rotation_quaternion.copy()
   for key in ('location','rotation_quaternion'):o.keyframe_insert(data_path=key,frame=shot['frame'])
   o.data.keyframe_insert(data_path='lens',frame=shot['frame'])
  sc.frame_start=meta['timeline'][0]['frame'];sc.frame_end=meta['timeline'][-1]['frame'];sc.frame_set(sc.frame_start)
 save_scene()
print('ALL DONE',flush=True)
