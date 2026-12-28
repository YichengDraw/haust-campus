"""Cycles pass for a changing liquid surface and a moving rigid cup."""
import argparse,sys,json,time,runpy,os,tempfile
from pathlib import Path
from mathutils import Quaternion,Vector
import bpy,numpy as np
p=argparse.ArgumentParser()
p.add_argument('--campus',type=Path,default=Path('../whole10'))
p.add_argument('--root',type=Path,default=Path('cycles'))
p.add_argument('--src',type=Path,default=Path('../../src/render.py'))
p.add_argument('--out',type=Path,default=Path('cycles/proof'))
p.add_argument('--shots',default='fine34:168:fill,fine34:180:fill,pour34:64:pour,pour34:72:pour,art34:52:sink')
p.add_argument('--width',type=int,default=1152);p.add_argument('--samples',type=int,default=24)
p.add_argument('--shutter',type=float,default=0.)
p.add_argument('--png',action='store_true')
p.add_argument('--cpu',action='store_true',help='Use an idle CPU for comparison crops')
p.add_argument('--crop',help='Left,top,width,height in full-frame pixels')
p.add_argument('--noise',type=float,default=.026)
p.add_argument('--film',type=Path)
p.add_argument('--scene',default='')
p.add_argument('--full',action='store_true')
p.add_argument('--cup',type=Path,help='Optional close-up enamel shell and rim')
p.add_argument('--sinks',type=Path,help='Optional close-up fixture and surface pass')
p.add_argument('--save',type=Path)
p.add_argument('--archive',type=Path,help='Save one packed editable blend per shot here')
p.add_argument('--archive-set',default='',help='Comma-separated frame ids to archive when rendering a sequence')
p.add_argument('--worker',default='',help='Unique worker name for concurrent film renders')
p.add_argument('--key',type=float,default=.21)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
if not args.full:
 # Keep the adjacent rooms, their shells and the complete hall on each
 # side of a cut. Distant residential blocks and vegetation are out of shot.
 temp=tempfile.TemporaryDirectory()
 m=json.loads((args.campus/'scene.json').read_text())
 active={'hall_east','hall_west','hall_main','shell_structure','shell_accents',
         'room_107','room_112','room_209','room_210'}
 m['objects']=[o for o in m['objects'] if o['zone'] in active or o['zone'].startswith('shell_')]
 m['plants']=[];m['library']={}
 m['lights']=[o for o in m['lights'] if o.get('zone') in active]
 for rec in m['objects']:rec['file']=str((args.campus/rec['file']).resolve())
 args.campus=Path(temp.name)
 (args.campus/'scene.json').write_text(json.dumps(m))
sys.argv=[str(args.src),'--',str(args.campus),'--output',str(args.out),'--cinema',
          '--gpu-denoise','--width',str(args.width),'--height',str(args.width//2),
          '--samples',str(args.samples),'--max-noise',str(args.noise)]
if not args.png:sys.argv+=['--jpeg']
if args.cpu:sys.argv+=['--cpu']
if args.scene:sys.argv+=['--single',args.scene]
r=runpy.run_path(str(args.src))
sc=r['sc']
if args.crop:
 x,y,w,h=map(int,args.crop.split(','))
 sc.render.use_border=True
 sc.render.use_crop_to_border=True
 sc.render.border_min_x=x/args.width;sc.render.border_max_x=(x+w)/args.width
 sc.render.border_min_y=1-2*(y+h)/args.width;sc.render.border_max_y=1-2*y/args.width
sc.cycles.max_bounces=14
sc.cycles.glossy_bounces=5
sc.cycles.diffuse_bounces=3
sc.cycles.transmission_bounces=10
if args.cup:
 sc.cycles.caustics_refractive=True
 sc.cycles.max_bounces=20;sc.cycles.transmission_bounces=17
 sc.cycles.glossy_bounces=9;sc.cycles.diffuse_bounces=4
sc.cycles.blur_glossy=.19
sc.cycles.sample_clamp_indirect=9.
sc.cycles.filter_width=1.13
sc.render.use_motion_blur=args.shutter>0
sc.render.motion_blur_shutter=args.shutter
sc.render.fps=24
cup=bpy.data.objects.get('hall/drinking_cup_1')
# A cool ceramic bounce
# approximation limited to paths arriving through the water interface.
if cup:
 for slot in cup.material_slots:
  if slot.material and slot.material.name=='enamel':
   slot.link='OBJECT';m=slot.material.copy();slot.material=m
   bs=m.node_tree.nodes.get('Principled BSDF')
   if bs:
    bs.inputs['Metallic'].default_value=.028
    bs.inputs['Roughness'].default_value=.266
    bs.inputs['Base Color'].default_value=(.924,.954,.991,1)
    bs.inputs['Emission Color'].default_value=(.49,.76,1.,1.)
    lp=m.node_tree.nodes.new('ShaderNodeLightPath')
    gain=m.node_tree.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=.0 if args.cup else .061
    m.node_tree.links.new(lp.outputs['Is Transmission Ray'],gain.inputs[0])
    m.node_tree.links.new(gain.outputs[0],bs.inputs['Emission Strength'])
if args.cup and cup:
 cup_finish=runpy.run_path(str(args.cup))
 cup_finish['build'](cup)
 cup_finish['negative_fill']()
start_pose=next(e for e in r['meta']['entities'] if e['id']=='hall/drinking_cup_1')
def liquid_material():
 m=bpy.data.materials.new('清水 · 可见光折射率 1.333')
 m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links;nodes.clear()
 glass=nodes.new('ShaderNodeBsdfGlass')
 glass.inputs['Color'].default_value=(.996,.999,1.,1.)
 glass.inputs['Roughness'].default_value=.018
 glass.inputs['IOR'].default_value=1.333
 transmission=nodes.new('ShaderNodeBsdfTransparent')
 transmission.inputs['Color'].default_value=(.973,.989,1.,1.)
 if args.cup:
  # For a shadow connection use the directional Fresnel transmittance.
  # All other paths are traced with the actual refracting Glass BSDF.
  fresnel=nodes.new('ShaderNodeFresnel');fresnel.inputs['IOR'].default_value=1.333
  forward=nodes.new('ShaderNodeMath');forward.operation='SUBTRACT';forward.inputs[0].default_value=1.
  links.new(fresnel.outputs[0],forward.inputs[1]);links.new(forward.outputs[0],transmission.inputs['Color'])
 mix=nodes.new('ShaderNodeMixShader')
 path=nodes.new('ShaderNodeLightPath')
 links.new(path.outputs['Is Shadow Ray'],mix.inputs[0]);links.new(glass.outputs[0],mix.inputs[1]);links.new(transmission.outputs[0],mix.inputs[2])
 # Apply Beer-Lambert attenuation once per segment exiting a closed
 # water mesh. No volumetric sampling is needed for this clear liquid.
 facing=nodes.new('ShaderNodeNewGeometry')
 length=nodes.new('ShaderNodeMath');length.operation='MULTIPLY'
 links.new(path.outputs['Ray Length'],length.inputs[0]);links.new(facing.outputs['Backfacing'],length.inputs[1])
 atten=nodes.new('ShaderNodeVectorMath');atten.operation='POWER'
 atten.inputs[0].default_value=(.26,.78,.97)
 links.new(length.outputs[0],atten.inputs[1]);links.new(atten.outputs[0],glass.inputs['Color'])
 output=nodes.new('ShaderNodeOutputMaterial')
 links.new(mix.outputs[0],output.inputs['Surface'])

 return m
watermat=liquid_material()
camera=r['make_cam'](dict(id='水面微距'))
def softbox(name,co,target,w,h,power,temperature):
 # Energy, size and offset are specified for the macro lighting setup.
 obj=r['addlight'](name,'AREA',power,co,temperature,w,target,'RECTANGLE',h)
 obj.visible_glossy=True
 return obj
def lights(p,room=False):
 x,y,z=p
 # A broad white key, a narrower cool strip and a warm grazing reflection.
 def thing(name,offset,a,b,energy,color):
  u,v,w=offset
  if room:u,v=-v,u
  return softbox(name,(x+u,y+v,z+w),p,a,b,energy,color)
 return [
  thing('高窗',(-.36,.24,.31),.27,.39,1.3,(.86,.94,1.)),
  thing('侧光',(.37,.045,.146),.063,.33,.52,(.84,.94,1.)),
  thing('边缘光',(-.29,-.069,.18),.047,.24,.25,(1.,.86,.7))]
hall=lights((18.147,55.777,1.16))
if args.key:
 hall.append(softbox('窗光补偿',(18.084,55.819,1.366),(18.052,55.761,1.128),.134,.107,args.key,(.94,.974,1.)))
art=lights((37.367,64.824,4.829),True)
lab=lights((-36.69,52.155,4.779),True)
finish=None
if args.sinks:
 sys.path.insert(0,str(args.sinks.resolve().parent))
 finish=runpy.run_path(str(args.sinks))
 finish['install'](r,art,lab)
def testshot(k):
 if k=='fill':
  return dict(p=[18.238,56.153,1.359],look=[18.052,55.761,1.181],lens=59.,ev=1.03,aperture=9.4)
 if k=='filltop':
  return dict(p=[18.207,56.012,1.421],look=[18.052,55.761,1.165],lens=71.,ev=1.03,aperture=8.2)
 if k=='pour':
  return dict(p=[18.397,56.163,1.249],look=[18.254,55.77,1.134],lens=64.,ev=1.03,aperture=9.4)
 if k=='rim':
  return dict(p=[18.53,56.039,1.231],look=[18.246,55.768,1.151],lens=77.,ev=1.03,aperture=10.8)
 if k=='sink':
  return dict(p=[36.969,64.557,5.041],look=[37.366,64.805,4.835],lens=53.,ev=1.5,aperture=10.)
 if k=='spray':
  return dict(p=[37.013,64.734,4.961],look=[37.373,64.822,4.814],lens=58.,ev=1.5,aperture=8.5)
 raise KeyError(k)
def add_water(d,entry):
 p=d['p'];f=d['f']
 if not len(p):return
 wet_volume=None
 if finish and entry.get('kind') in ('lab','art'):
  p,wet_volume=finish['contact'](p,f,entry['kind'],d['target'],d['dense'])
  print('WET',entry['kind'],entry['frame'],'relative %',round(100*(wet_volume/d['target']-1),4),flush=True)
 if cup and 'hall/' in entry['id'] and not args.cup:
  # Remove submillimetre dry gaps at the wet ceramic interface. This avoids
  # an extra water/air pair where the solver uses finite wall standoff.
  
  q=np.array(cup.rotation_quaternion.to_matrix(),dtype='f')
  center=np.array(cup.location,dtype='f')
  local=(p-center)@q
  z=local[:,2];rho=np.linalg.norm(local[:,:2],axis=1)
  inner=(rho>.0353)&(rho<.0375)&(z>-.042)&(z<.0417)
  local[inner,:2]*=(.03723/rho[inner])[:,None]
  floor=(rho<.035)&(z<-.041)&(z>-.044)
  local[floor,2]=-.04327
  p=local@q.T+center
 m=bpy.data.meshes.new('自由液面')
 m.vertices.add(len(p));m.vertices.foreach_set('co',p.ravel())
 m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel())
 m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
 m.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 m.materials.append(watermat);m.update()
 ob=bpy.data.objects.new('流动的水',m);sc.collection.objects.link(ob)
 ob['solver_frame']=entry['frame']
 if wet_volume is not None:ob['contact_volume_mL']=float(wet_volume)*1e6
 ob['particle_count']=entry['count']
 ob['particle_radius_m']=entry['radius']
 ob['inlet_m3_s']=entry['rate']
 ob['sample_temperature_C']=entry['temperature']
 ob['solver_mL']=float(d['target'])*1e6
 ob['mesh_before_contact_mL']=float(d['volume'])*1e6
 if args.shutter>0 and len(d['v']):
  v=d['v']
  ob.shape_key_add(name='基准')
  for sign in [-1,1]:
   key=ob.shape_key_add(name='快门')
   key.data.foreach_set('co',np.ascontiguousarray(p+v*(sign/24.),dtype='f').ravel())
   for dt in [-1,0,1]:
    key.value=float(dt==sign)
    key.keyframe_insert(data_path='value',frame=1+dt)
  action=m.shape_keys.animation_data.action
  if hasattr(action,'fcurves'):curves=action.fcurves
  else:curves=action.layers[0].strips[0].channelbags[0].fcurves
  for fc in curves:
   for point in fc.keyframe_points:point.interpolation='LINEAR'
  ob.cycles.use_deform_motion=True
 return ob
if args.film:
 shots=json.loads(args.film.read_text())
else:
 shots=[]
 for t in args.shots.split(','):
  folder,frame,key=t.split(':')
  shots.append(dict(folder=folder,frame=int(frame),key=key,id=f'{folder}_{frame}_{key}',**testshot(key)))
cache={}
ob=None
if args.worker:
 sys.path.insert(0,str(args.src.resolve().parent))
 from filmfx import distribute
 for sh in shots:sh['shot']=sh['folder']
 shots=distribute(shots,args.out,args.worker,not args.png,batch=1)
for shot in shots:
 file=args.out/(shot['id']+('.png' if args.png else '.jpg'))
 if file.exists():continue
 folder=args.root/shot['folder']
 if folder not in cache:cache[folder]={e['frame']:e for e in json.loads((folder/'frames.json').read_text())}
 entry=cache[folder][shot['frame']]
 if ob:
  m=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(m)
 if cup:r['set_pose'](cup,entry.get('vessel',start_pose))
 for item in hall:item.hide_render=shot['p'][2]>3.
 for item in art:item.hide_render=shot['p'][0]<30.
 for item in lab:item.hide_render=shot['p'][0]>-30.
 with np.load(folder/('%05d.npz'%entry['frame'])) as d:ob=add_water(d,entry)
 sc.frame_set(1)
 r['aim'](camera,shot)
 if args.save or args.archive and (not args.archive_set or shot['id'] in args.archive_set.split(',')):
  r['image_settings'](shot)
  name=shot['folder']+'_'+shot['id']
  sc.render.filepath='//'+name+'.jpg'
  sc.frame_start=sc.frame_end=1
  sc['solver_file']=shot['folder']
  sc['solver_frame']=shot['frame']
  sc['film_frame']=shot['id']
  r['A'].save=str(args.save or args.archive/(name+'.blend'))
  r['A'].pack=True;r['save_scene']()
  args.save=None
 r['render'](shot)
 print('WATER OK',shot['id'],flush=True)
print('MACRO COMPLETE',flush=True)
