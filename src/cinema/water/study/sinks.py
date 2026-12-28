"""Local close-up materials, microgeometry and lighting for two basins."""
import bpy,numpy as np
from math import sin,cos,tau
from mathutils import Vector
centres={'art':(37.303,64.724,4.789),'lab':(-36.647,52.15,4.721)}

def finish(name,centre,ceramic=False,disc=False):
 m=bpy.data.materials.new(name);m.use_nodes=True
 nodes=m.node_tree.nodes;link=m.node_tree.links.new
 bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
 def node(t,x,y):
  n=nodes.new(t);n.location=(x,y)
  return n
 pos=node('ShaderNodeNewGeometry',-1370,120)
 local=node('ShaderNodeVectorMath',-1160,130)
 local.operation='SUBTRACT';local.inputs[1].default_value=centre
 link(pos.outputs['Position'],local.inputs[0])
 def noise(size,y):
  a=node('ShaderNodeVectorMath',-940,y)
  a.operation='MULTIPLY';a.inputs[1].default_value=size
  link(local.outputs[0],a.inputs[0])
  tex=node('ShaderNodeTexNoise',-720,y)
  tex.inputs['Scale'].default_value=1.
  tex.inputs['Detail'].default_value=2.5;tex.inputs['Roughness'].default_value=.58
  link(a.outputs[0],tex.inputs[0])
  return tex.outputs['Fac']
 grain=noise((1650,1110,960) if ceramic else (3100,28,77),330)
 if disc:
  waves=node('ShaderNodeTexWave',-880,620);waves.wave_type='RINGS';waves.rings_direction='Z'
  waves.inputs['Scale'].default_value=910.;waves.inputs['Distortion'].default_value=.015
  link(local.outputs[0],waves.inputs[0]);grain=waves.outputs['Fac']
 fine=noise((64,49,39) if ceramic else (78,19,51),-130)
 blend=node('ShaderNodeMixRGB',-440,110)
 blend.inputs[0].default_value=.46 if ceramic else .28
 link(grain,blend.inputs[1]);link(fine,blend.inputs[2])
 rough=node('ShaderNodeMapRange',-220,-140)
 rough.inputs['To Min'].default_value=.105 if ceramic else (.295 if disc else .219)
 rough.inputs['To Max'].default_value=.261 if ceramic else (.414 if disc else .496)
 link(blend.outputs[0],rough.inputs[0])
 link(rough.outputs['Result'],bs.inputs['Roughness'])
 bump=node('ShaderNodeBump',-179,-365)
 bump.inputs['Strength'].default_value=.25 if ceramic else .47
 bump.inputs['Distance'].default_value=.000005 if ceramic else (.000003 if disc else .000009)
 link(grain,bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
 col=(.802,.841,.81,1.) if ceramic else ((.336,.337,.325,1.) if disc else (.463,.436,.397,1.))
 m.diffuse_color=col;bs.inputs['Base Color'].default_value=col
 bs.inputs['Metallic'].default_value=0 if ceramic else .894
 bs.inputs['IOR'].default_value=1.516
 if ceramic:
  # Approximate the missing refracted diffuse return of the white
  # glaze while the low-noise caustic setting is active.
  path=node('ShaderNodeLightPath',-615,630)
  gain=node('ShaderNodeMath',-341,650);gain.operation='MULTIPLY'
  gain.inputs[1].default_value=.075
  link(path.outputs['Is Transmission Ray'],gain.inputs[0])
  bs.inputs['Emission Color'].default_value=(.79,.922,1.,1.)
  link(gain.outputs[0],bs.inputs['Emission Strength'])
  bs.inputs['Coat Weight'].default_value=.4
  bs.inputs['Coat Roughness'].default_value=.084
 else:
  bs.inputs['Anisotropic'].default_value=.215 if disc else .38
 return m

def object_mesh(name,p,f,mat):
 m=bpy.data.meshes.new(name);m.from_pydata(p,[],f);m.update()
 ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
 ob.data.materials.append(mat);return ob

def cylinders(name,points,height,rad,n,mat):
 p=[];f=[]
 for x,y,z in points:
  base=len(p)
  for dz in [0,height]:
   p.extend((x+rad*cos(i*tau/n),y+rad*sin(i*tau/n),z+dz) for i in range(n))
  for i in range(n):
   j=(i+1)%n;f.append((base+i,base+j,base+j+n,base+i+n))
  f.extend([tuple(base+i for i in range(n-1,-1,-1)),tuple(base+n+i for i in range(n))])
 return object_mesh(name,p,f,mat)

def turned(name,section,n,mat):
 p=[];f=[]
 for rad,z in section:p.extend((rad*cos(i*tau/n),rad*sin(i*tau/n),z) for i in range(n))
 for k in range(len(section)):
  j=(k+1)%len(section)
  for i in range(n):
   t=(i+1)%n;f.append((k*n+i,k*n+t,j*n+t,j*n+i))
 return object_mesh(name,p,f,mat)

def perforate(kind):
 lab=kind=='lab';centre=centres[kind]
 steel=finish('排水盘 · 旋纹 '+kind,centre,disc=True)
 seal=bpy.data.materials.new('密封衬圈 '+kind);seal.use_nodes=True
 seal.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.012,.016,.021,1)
 z=.00068 if lab else .00056
 R=.028 if lab else .034
 plate=cylinders('滤水盖 '+kind,[(0,0,z-.00145)],.00145,R,128,steel)
 centres_holes=[]
 for n in ([6] if lab else [12,7,1]):
  r=.018 if lab else (.0021*n if n>1 else 0)
  for i in range(n):
   a=tau*i/n;centres_holes.append((r*cos(a),r*sin(a),z-.004))
 cutter=cylinders('钻孔定位',centres_holes,.007,.00345 if lab else .003,40,steel)
 m=plate.modifiers.new('排水孔','BOOLEAN');m.operation='DIFFERENCE';m.object=cutter;m.solver='EXACT'
 bpy.context.view_layer.objects.active=plate
 bpy.ops.object.modifier_apply(modifier=m.name)
 old=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(old)
 m=plate.modifiers.new('圆角','BEVEL');m.width=.000225;m.segments=4;m.harden_normals=True
 edge=turned('卷边 '+kind,[(R+.00015,-.0004),(R+.00255,-.0004),
  (R+.00255,.00012),(R+.00165,z-.00025),(R+.00125,z+.00011),
  (R+.0008,z+.00027),(R+.00015,z+.00017)],128,steel)
 for poly in edge.data.polygons:poly.use_smooth=True
 gasket=turned('橡胶垫 '+kind,[(R+.0024,-.0003),(R+.00345,-.0003),
  (R+.00337,.00015),(R+.00287,.00032),(R+.0024,.0002)],128,seal)
 back=cylinders('排水孔内衬 '+kind,[(0,0,.000025)],.00008,R+.0003,96,seal)
 for item in [plate,edge,gasket,back]:item.location=centre

def sloped(kind,mat):
 # Same radial bed as fluid/jet.cpp. The visible deck is a smooth shell
 # whose boundary enters the vertical ceramic or stainless wall.
 lab=kind=='lab';hx,hy=(.1657,.193) if lab else (.2035,.345)
 slope=.011 if lab else .008
 nx,ny=156,216
 x=np.linspace(-hx,hx,nx+1);y=np.linspace(-hy,hy,ny+1)
 x,y=np.meshgrid(x,y)
 z=slope*np.maximum(0.,np.sqrt(x*x+y*y)-.024)
 p=np.stack([x,y,z],axis=-1).reshape(-1,3)
 i,j=np.meshgrid(np.arange(nx),np.arange(ny))
 a=i+j*(nx+1)
 f=np.stack([a,a+1,a+nx+2,a+nx+1],axis=-1).reshape(-1,4)
 bed=object_mesh('径向排水坡 '+kind,p.tolist(),f.tolist(),mat)
 bed.location=centres[kind]
 bed.data.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 bed.data.update()

def prepare(kind,meta):
 lab=kind=='lab';name='room_210' if lab else 'room_209'
 ob=bpy.data.objects.get(name);mesh=ob.data
 p=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',p.ravel())
 ix=np.empty((len(mesh.polygons),3),'i');mesh.loops.foreach_get('vertex_index',ix.ravel())
 ids=np.empty(len(ix),'i');mesh.polygons.foreach_get('material_index',ids)
 names=np.array(next(o['slot'] for o in meta['objects'] if o['zone']==name and o['actor']==-1));slots=names[ids]
 centre=centres[kind]
 xyz=p-centre; c=xyz[ix].mean(1)
 inside=np.all(np.abs(c)<([.21,.235,.19] if lab else [.209,.351,.02]),axis=1)
 bath=inside&(slots==('ceramic' if lab else 'in_r_smoke'))
 holes=inside&np.isin(slots,['alum','rubber'] if lab else ['in_r_bracket','charcoal','chrome'])&(np.linalg.norm(c[:,:2],axis=1)<.04)&(np.abs(c[:,2])<.01)
 assert bath.any() and holes.any(),kind
 used=np.unique(ix[holes]);p[used,2]-=.014

 glaze=finish('台盆釉层' if lab else '拉丝不锈钢',centre,ceramic=lab)
 ids[bath]=len(mesh.materials)
 mesh.materials.append(glaze);mesh.polygons.foreach_set('material_index',ids)
 mesh.vertices.foreach_set('co',p.ravel());mesh.update()
 sloped(kind,glaze)
 perforate(kind)
 print('RECESS',kind,bath.sum(),holes.sum(),flush=True)

def install(r,art,lab):
 for kind in ('art','lab'):prepare(kind,r['meta'])
 for kind,bank,offset in [('art',art,(.365,.134,.226)),('lab',lab,(-.231,-.333,.334))]:
  c=centres[kind];co=tuple(x+y for x,y in zip(c,offset))
  bank.append(r['addlight']('高窗反射线','AREA',.48 if kind=='art' else .265,co,(.89,.952,1),.084,c,'RECTANGLE',.425))

from wet import contact
