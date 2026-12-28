"""Submillimetre optical detail at the measured vessel radii.
The rigid trajectory still comes directly from the captured solver transform.
"""
import bpy,numpy as np
from math import sin,cos,tau,pi

def glaze(source,rim):
 m=source.copy()
 m.name='搪瓷 · 钴蓝包边' if rim else '搪瓷 · 乳白釉'
 nodes=m.node_tree.nodes;link=m.node_tree.links.new
 bs=nodes.get('Principled BSDF')
 tex=nodes.new('ShaderNodeTexCoord');tex.location=(-1060,-450)
 noise=nodes.new('ShaderNodeTexNoise');noise.location=(-805,-480)
 noise.inputs['Scale'].default_value=1220 if rim else 760
 noise.inputs['Detail'].default_value=2.5;noise.inputs['Roughness'].default_value=.64
 link(tex.outputs['Object'],noise.inputs['Vector'])
 rough=nodes.new('ShaderNodeMapRange');rough.location=(-423,-450)
 rough.inputs['To Min'].default_value=.162 if rim else .184
 rough.inputs['To Max'].default_value=.288 if rim else .331
 link(noise.outputs['Fac'],rough.inputs[0]);link(rough.outputs[0],bs.inputs['Roughness'])
 bump=nodes.new('ShaderNodeBump');bump.location=(-147,-500)
 bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.0000039
 link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
 bs.inputs['Metallic'].default_value=.041 if rim else .019
 bs.inputs['Coat Weight'].default_value=.51 if rim else .37
 bs.inputs['Coat Roughness'].default_value=.103 if rim else .111
 if rim:
  bs.inputs['Base Color'].default_value=(.024,.164,.331,1)
 return m

def build(ob):
 material=[glaze(s.material,i==1) for i,s in enumerate(ob.material_slots)]
 points=[];faces=[];tags=[]
 def tube(rings,tag=0,close=False,caps=False):
  start=len(points);n=len(rings[0]);nr=len(rings)
  for ring in rings:points.extend(ring)
  for k in range(nr if close else nr-1):
   a=start+k*n;b=start+(k+1)%nr*n
   for i in range(n):
    j=(i+1)%n
    faces.append((a+i,a+j,b+j,b+i));tags.append(tag)
  if caps:
   for k in (0,nr-1):
    a=start+k*n
    center=len(points)
    points.append(tuple(np.mean(np.asarray(points[a:a+n]),axis=0)))
    for i in range(n):
     j=(i+1)%n
     faces.append((center,a+j,a+i) if k==0 else (center,a+i,a+j));tags.append(tag)
 def profile(path,tag=0,seal=False,n=224):
  tube([[(rad*cos(j*tau/n),rad*sin(j*tau/n),z) for j in range(n)] for rad,z in path],
       tag,close=seal,caps=not seal)
 # Flat interior floor at -43 mm, smoothly rounded into a 37 mm wall.
 profile([(.002,-.04766),(.0279,-.04766),(.029,-.04772),(.0296,-.04798),
  (.0311,-.04799),(.0328,-.04794),(.0346,-.04752),(.0362,-.04673),
  (.03741,-.04559),(.03832,-.04403),(.03886,-.04213),(.039,-.040),
  (.039,.04237),(.03918,.04327),(.03942,.04407),(.03942,.04518),
  (.03895,.04588),(.03795,.0459),(.03724,.04542),(.037,.04432),
  (.037,-.039),(.03688,-.04029),(.03649,-.04146),(.03577,-.04235),
  (.03492,-.04284),(.03352,-.043),(.002,-.043)])
 def rolled(r,z,w,h,N):
  profile([(r+w*cos(j*tau/N),z+h*sin(j*tau/N)) for j in range(N)],1,True)
 rolled(.039,.045,.002,.00199,36)
 for z in (-.031,.029):rolled(.038966,z,.000299,.000587,16)
 # A swept semicircular handle; cross sections stay normal to the ellipse.
 rings=[]
 for i in range(89):
  a=pi*i/88-pi/2
  cx=.036+.031*cos(a);cz=.002+.028*sin(a)
  ux=.028*cos(a);uz=.031*sin(a)
  d=(ux*ux+uz*uz)**.5;ux/=d;uz/=d
  ring=[]
  for j in range(40):
   angle=j*tau/40
   ring.append((cx+.00492*cos(angle)*ux,.00472*sin(angle),cz+.00492*cos(angle)*uz))
  rings.append(ring)
 tube(rings,caps=True)
 for z in (-.026,.030):
  tube([[(x,r*cos(j*tau/64),z+r*sin(j*tau/64)) for j in range(64)]
        for x,r in [(.0372,.00588),(.0385,.00645),(.0391,.00654),(.0402,.00641),
                    (.0414,.00567),(.0422,.00496),(.04225,.00441)]],1,caps=True)
 mesh=bpy.data.meshes.new('搪瓷杯 · 卷边与杯把')
 mesh.from_pydata(points,[],faces);mesh.update()
 for m in material:mesh.materials.append(m)
 mesh.polygons.foreach_set('material_index',np.asarray(tags,dtype='i'))
 mesh.polygons.foreach_set('use_smooth',np.ones(len(tags),bool));mesh.update()
 old=ob.data;ob.data=mesh
 for i,s in enumerate(ob.material_slots):
  s.link='DATA';s.material=material[i]
 if not old.users:bpy.data.meshes.remove(old)
 print('REFINED CUP',len(mesh.vertices),len(mesh.polygons),flush=True)

def negative_fill():
 # Small black flags control reflection contrast against the bright
 # backplate. They can shadow the set and reflect in the water.
 m=bpy.data.materials.new('黑绒');m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(.009,.014,.022,1.)
 bs.inputs['Roughness'].default_value=.95
 for pos,size,rx in [((18.02,55.712,1.335),(.23,.008,.136),-.29),
                     ((17.912,55.78,1.228),(.006,.243,.213),0.)]:
  bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
  ob=bpy.context.object;ob.name='遮光板 · 黑绒'
  ob.scale=size;ob.rotation_euler[0]=rx
  ob.data.materials.append(m);ob.visible_camera=False
  ob.display_type='WIRE';ob.select_set(False);ob.hide_set(True)
