"""Build and validate editable Blender cameras and a cut timeline.
Use Blender 5.3.1 in background. See 工程指南.md for the input folder layout."""
import bpy,sys,os,json,math,collections
from mathutils import Vector,Quaternion
from pathlib import Path
mode,*argv=sys.argv[sys.argv.index('--')+1:]
folder=Path(argv[0]).resolve()
location=folder/'镜头与剪辑.blend'
src=Path(__file__).resolve().parents[1]
def load(f):return json.loads((src/f).read_text())
def roster():
 main=load('farm/main.json');opening=load('farm/long.json')
 sources={'main':main,'coda':main,'rise':opening,'cross':opening,'water':load('cinema/water/timeline.json'),'weather':load('cinema/weather/film.json')}
 specs=[]
 for n,u in enumerate(load('cut/edit.json')):
  a={'weather':24,'water':0}.get(u['src'],-1)+u['start']
  seq=sources[u['src']][a:a+u['frames']]
  assert len(seq)==u['frames']
  specs.append((f"{n+1:02}  "+u['title'],u['offset']+1,seq))
 return specs
def orientation(info):
 v=Vector(info['look'])-Vector(info['p'])
 rot=v.to_track_quat('-Z','Y')
 if info.get('roll'):rot=rot@Quaternion((0,0,1),info['roll'])
 return rot,v
def base(sc):
 sc.render.fps=24;sc.render.fps_base=1
 sc.render.resolution_x=3840;sc.render.resolution_y=1920
 sc.render.resolution_percentage=100
 sc.frame_start=1;sc.frame_end=4092;sc.frame_step=1
 sc.render.image_settings.file_format='PNG'
 sc.render.filepath='//输出/'+sc.name+'/'
def curves(x):
 if not x.animation_data:return
 for layer in x.animation_data.action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for f in bag.fcurves:
     for k in f.keyframe_points:k.interpolation='LINEAR'
def make():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;sc.name='01　摄影机轨迹'
 base(sc)
 sc.render.engine='CYCLES';sc.cycles.samples=96;sc.cycles.use_denoising=True
 sc.render.use_sequencer=False;sc.render.resolution_percentage=50
 sc.view_settings.view_transform='AgX'
 path=str(folder/'Campus.blend')
 with bpy.data.libraries.load(path,link=True) as (a,b):
  b.collections=sorted([f for f in a.collections if f[:2] in ('01','02','03','04','05','06','07') and f[2:4]=='  '])
  b.worlds=['洛阳天空']
 assert len(b.collections)==7,repr(b.collections)
 for sub in b.collections:sc.collection.children.link(sub)
 sc.world=b.worlds[0]
 cg=bpy.data.collections.new('09  影片机位');sc.collection.children.link(cg)
 sc['关于画面']='33 段镜头共用同一校园底模。此处用于编辑镜位。灯光以主场景为准，流体和天气特效见剪辑时间线及水流特写。'
 for n,(title,start,seq) in enumerate(roster()):
  cam=bpy.data.cameras.new(title);cam.type='PERSP';cam.sensor_width=36
  cam.clip_start=.025;cam.clip_end=1250;cam.display_size=.24
  cam.dof.aperture_blades=8
  ob=bpy.data.objects.new(title,cam);cg.objects.link(ob)
  ob.rotation_mode='QUATERNION'
  mark=sc.timeline_markers.new(title,frame=start);mark.camera=ob
  ob['入点']=start;ob['末帧']=start+len(seq)-1
  last=None
  for m,t in enumerate(seq):
   frame=start+m
   rot,v=orientation(t)
   if last and last.dot(rot)<0:rot.negate()
   ob.location=t['p'];ob.rotation_quaternion=rot
   last=rot.copy()
   ob.keyframe_insert('location',frame=frame);ob.keyframe_insert('rotation_quaternion',frame=frame)
   cam.lens=t['lens'];cam.shift_y=t.get('shift',0.)
   ap=t.get('aperture',0.)
   cam.dof.use_dof=ap>0
   cam.dof.aperture_fstop=ap or 8.
   cam.dof.focus_distance=t.get('focus',v.length)
   for field in ['lens','shift_y','dof.use_dof','dof.aperture_fstop','dof.focus_distance']:cam.keyframe_insert(field,frame=frame)
  curves(ob);curves(cam)
 sc.camera=cg.objects[0]
 sc.frame_set(50)
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   a=area.spaces.active
   a.overlay.show_overlays=False;a.clip_end=1400;a.clip_start=.02
   a.region_3d.view_perspective='CAMERA';a.region_3d.view_camera_zoom=7
   a.shading.type='SOLID';a.shading.color_type='MATERIAL';a.shading.light='STUDIO'
   a.shading.show_cavity=True
   a.camera=sc.camera
 sc['路径']='在时间轴拖动播放头，按时间标记切换机位。每个镜头都有逐帧的位置、四元数、焦距、移轴、光圈和焦距目标。'
 sc2=bpy.data.scenes.new('02　影片剪辑');base(sc2)
 sc2.view_settings.view_transform='Standard';sc2.render.use_sequencer=True
 edit=sc2.sequence_editor_create()
 film=folder.parent/'河南科技大学附属小学·4K.mp4'
 snd=folder/'原声/电影混音.wav'
 assert film.is_file() and snd.is_file()
 for n,(title,start,seq) in enumerate(roster()):
  strip=edit.strips.new_movie(title,str(film),2,start,fit_method='FIT')
  assert strip.frame_duration==4092,strip.frame_duration
  strip.frame_start=1;strip.frame_offset_start=start-1;strip.frame_final_duration=len(seq)
  strip.color_tag=['COLOR_04','COLOR_05','COLOR_06','COLOR_03'][n%4]
  strip.filepath='//../'+film.name
  sc2.timeline_markers.new(title,frame=start)
  assert strip.frame_final_start==start and strip.frame_final_end==start+len(seq),(title,strip.frame_final_start,strip.frame_final_end)
  strip.select=False
 track=edit.strips.new_sound('电影混音 · 48 kHz',str(snd),1,1)
 track.sound.filepath='//原声/电影混音.wav'
 track.frame_final_duration=4092;track.select=False
 sc2.frame_set(1)
 sc2['使用方法']='切换到视频序列编辑器可调整剪辑。第 2 轨为同一部 4K 影片分切出的 33 段，第 1 轨为独立混音。'
 for d in bpy.data.libraries:d.filepath='//Campus.blend'
 t=bpy.data.texts.new('先读我')
 t.write('河南科技大学附属小学  /  24 帧每秒  /  4092 帧\n\n场景 01 可沿时间标记逐镜修改摄影机。校园本体链接同级 Campus.blend，请在原文件中改建筑和家具。此处保留基础光线。开门、幕布和水面等动态效果见场景 02 的影片。场景 02 在视频序列编辑器内提供 33 段可重排的画面与电影混音。请保留相对路径。\n')
 bpy.ops.wm.save_as_mainfile(filepath=str(location),relative_remap=False,compress=True)
 print('saved',len(sc.objects),len(sc.timeline_markers),len(edit.strips))
def audit():
 sc,sc2=sorted(bpy.data.scenes,key=lambda s:s.name)
 assert len(sc.objects)==1769,len(sc.objects)
 assert len(sc.timeline_markers)==33 and len(sc2.sequence_editor.strips)==34
 maxdist=maxangle=maxlens=0
 missing=set()
 for f in bpy.utils.blend_paths(absolute=True,packed=False):
  if f and not Path(f).exists():missing.add(f)
 assert not missing,list(missing)[:6]
 errors=[]
 movie=sorted([s for s in sc2.sequence_editor.strips if s.type=='MOVIE'],key=lambda s:s.frame_final_start)
 for (title,start,seq),strip in zip(roster(),movie):
  assert strip.frame_final_start==start and strip.frame_final_end==start+len(seq)
  assert strip.frame_offset_start==start-1
  for offset in sorted(set((0,len(seq)//2,len(seq)-1))):
   sc.frame_set(start+offset)
   obj=sc.camera
   if obj.name!=title:errors.append([title,obj.name,start+offset]);continue
   t=seq[offset]
   maxdist=max(maxdist,(Vector(t['p'])-obj.location).length)
   maxlens=max(maxlens,abs(t['lens']-obj.data.lens))
   maxangle=max(maxangle,1-abs(orientation(t)[0].normalized().dot(obj.rotation_quaternion.normalized())))
 print('test',errors[:3],maxdist,maxangle,maxlens,'lib',str(bpy.data.libraries[0].filepath),'strips',len(movie))
 assert not errors and maxdist<1e-4 and maxlens<1e-3 and maxangle<1e-5
 print('validated',len(movie),'shots',len(sc.objects),'objects',len(missing),'missing references')
if mode=='create':make()
else:audit()
