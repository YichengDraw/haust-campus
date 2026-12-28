"""Material response, daylight and practical luminaires for the feature and still set."""
import bpy,math
from mathutils import Vector
from math import pi
import numpy as np
def principled(mat):
 return next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def prior(tree,port,fallback,x,y):
 if port.is_linked:return port.links[0].from_socket
 node=tree.nodes.new('ShaderNodeRGB');node.location=x,y
 node.outputs[0].default_value=fallback
 return node.outputs[0]
def variation(material,scale,contrast,amount,radius=0,rough=.0):
 tree=material.node_tree;nodes=tree.nodes;links=tree.links
 shader=principled(material)
 if shader is None:return
 def node(name,x,y):
  item=nodes.new('ShaderNode'+name);item.location=(x,y);return item
 geom=node('NewGeometry',-1610,-210)
 color=shader.inputs['Base Color']
 if contrast:
  noise=node('TexNoise',-1360,-46)
  noise.inputs['Scale'].default_value=scale
  noise.inputs['Detail'].default_value=4.1;noise.inputs['Roughness'].default_value=.69
  noise.inputs['Distortion'].default_value=.29
  links.new(geom.outputs['Position'],noise.inputs['Vector'])
  mod=node('Math',-904,-22);mod.operation='MULTIPLY_ADD'
  mod.inputs[1].default_value=contrast;mod.inputs[2].default_value=1.-contrast*.523
  links.new(noise.outputs[0],mod.inputs[0])
  mul=node('MixRGB',-131,493);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1
  links.new(prior(tree,color,color.default_value,-564,483),mul.inputs[1])
  links.new(mod.outputs[0],mul.inputs[2]);links.new(mul.outputs[0],color)
  if rough:
   dst=shader.inputs['Roughness'];rn=node('Math',-426,-101);rn.operation='MULTIPLY_ADD'
   rn.inputs[1].default_value=rough;rn.inputs[2].default_value=1.-.51*rough
   links.new(noise.outputs[0],rn.inputs[0])
   cm=node('Math',-175,-72);cm.operation='MULTIPLY'
   if dst.is_linked:links.new(dst.links[0].from_socket,cm.inputs[0])
   else:cm.inputs[0].default_value=dst.default_value
   links.new(rn.outputs[0],cm.inputs[1]);links.new(cm.outputs[0],dst)
 if amount:
  dots=node('TexNoise',-1152,-991);dots.inputs['Scale'].default_value=197.
  dots.inputs['Detail'].default_value=2.72;dots.inputs['Roughness'].default_value=.58
  links.new(geom.outputs['Position'],dots.inputs['Vector'])
  fine=node('Bump',-510,-728)
  fine.inputs['Strength'].default_value=amount
  fine.inputs['Distance'].default_value=.00062
  links.new(dots.outputs['Fac'],fine.inputs['Height'])
  dst=shader.inputs['Normal']
  if dst.is_linked:links.new(dst.links[0].from_socket,fine.inputs['Normal'])
  links.new(fine.outputs[0],dst)
 if radius:
  bevel=node('Bevel',-176,-524);bevel.inputs['Radius'].default_value=radius;bevel.samples=3
  dst=shader.inputs['Normal']
  if dst.is_linked:links.new(dst.links[0].from_socket,bevel.inputs['Normal'])
  links.new(bevel.outputs[0],dst)
def warmth(mat,lum,color=None):
 bs=principled(mat)
 if not bs:return
 bs.inputs['Emission Strength'].default_value=lum
 if color:bs.inputs['Emission Color'].default_value=tuple(color)+(1.,)
def mistbox():
 mat=bpy.data.materials.new('空气 · 距离散射');mat.use_nodes=True
 nodes=mat.node_tree.nodes;links=mat.node_tree.links;nodes.clear()
 out=nodes.new('ShaderNodeOutputMaterial')
 scatter=nodes.new('ShaderNodeVolumeScatter');scatter.location=(-230,0)
 scatter.inputs['Anisotropy'].default_value=.42
 scatter.inputs['Color'].default_value=(.89,.929,.987,1.)
 links.new(scatter.outputs[0],out.inputs['Volume'])
 bpy.ops.mesh.primitive_cube_add(size=1.,location=(0,17.5,43.))
 box=bpy.context.object;box.name='高空薄霭';box.dimensions=(695.,684.,118.)
 box.display_type='WIRE';box.data.materials.append(mat)
 return box,scatter.inputs['Density']
def extinction(sc):
 # Linear, multisampled camera distance from the Cycles mist pass. The
 # compositor applies homogeneous Beer-Lambert extinction in scene-linear RGB.
 sc.world.mist_settings.start=0.;sc.world.mist_settings.depth=280.
 sc.world.mist_settings.falloff='LINEAR';sc.view_layers[0].use_pass_mist=True
 tree=bpy.data.node_groups.new('空气透视','CompositorNodeTree')
 sc.compositing_node_group=tree
 tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 def node(s,x,y):
  n=tree.nodes.new(s);n.location=(x,y);return n
 im=node('CompositorNodeRLayers',-740,55);im.scene=sc
 depth=node('ShaderNodeMath',-515,-155);depth.operation='MULTIPLY'
 tree.links.new(im.outputs['Mist'],depth.inputs[0])
 trans=node('ShaderNodeMath',-307,-155);trans.operation='EXPONENT'
 tree.links.new(depth.outputs[0],trans.inputs[0])
 mix=node('ShaderNodeMix',-56,54);mix.data_type='RGBA'
 tree.links.new(trans.outputs[0],mix.inputs[0]);tree.links.new(im.outputs['Image'],mix.inputs[7])
 out=node('NodeGroupOutput',208,0);tree.links.new(mix.outputs[2],out.inputs[0])
 return depth.inputs[1],mix.inputs[6]
class PhotoSet:
 def __init__(self,env):
  self.env=env;self.sc=env['sc'];self.meta=env['meta']
  self.layer=None;self.last=None;self.air=None;self.airlight=None
  s=env['settings']
  cloud='kloofendal_38d_partly_cloudy_puresky';gold='qwantani_late_afternoon_puresky'
  blue='qwantani_dusk_2_puresky';clear='kloofendal_43d_clear_puresky'
  s.update({
   # The axis is 18.25 degrees clockwise of geographical north.
   'early':(cloud,.514,.237,1.14,5.62,(1.,.673,.381),.013,.5),
   'earlysoft':(cloud,.475,.196,1.24,3.22,(1.,.711,.464),.027,.51),
   'flight':(gold,-.159,.361,1.34,5.84,(1.,.792,.557),.013,.35),
   'lateral':(clear,-.942,.493,1.62,5.95,(1.,.884,.716),.011,.03),
   'sunbeam':(gold,-3.336,.282,1.01,6.34,(1.,.621,.307),.012,.46),
   'lime':(cloud,-1.82,.405,1.55,5.82,(1.,.852,.67),.013,.17),
   'mist':(gold,-2.664,.197,.74,4.75,(1.,.471,.226),.019,.56),
   'last':(blue,-3.04,.063,.30,1.24,(1.,.43,.193),.021,1.18),
   'blue':(blue,-2.68,.095,.119,0.,(1.,.56,.261),.012,1.26),
   'night':(blue,.914,.36,.021,.038,(.418,.612,1.),.015,1.73)
  })
  self.order=[bpy.data.objects.get(x.get('name',f'灯 · {i}')) for i,x in enumerate(self.meta['lights'])]
  self.street=env['addlight']('校外街灯的反光','AREA',0.,(.14,-6.93,6.2),(1.,.712,.403),1.21,(2.44,0,.84),'RECTANGLE',.55)
  self.street.visible_glossy=False
  self.light_mats=[];self.display=[];self.variants={}
  mats=env['material_cache']
  for k in ('alum','door','doorWhite','sash','frame','railSatin','galv','deskSteel','white','sill','graypaint','rubber','guardTile','waxOld','waxLight','blueWall','blueCorridor','plaster','in_r_blackboard','floorWood','terrazzoGray','pvc','entryRoad','patio','street','boulevard','stucco','weather','whiteDado','clayPot','brick','creamTile','ivoryTile','tileRoof','flagStone','pine','schoolBlue','in_desk_st_wood','in_r_console_wood'):
   if not (k,False) in mats:continue
   mat=mats[k,False]
   if k in ('waxOld','waxLight','terrazzoGray','entryRoad','patio','street','boulevard'):
    variation(mat,.835,.392,.112,0,.372)
   elif k in ('blueWall','blueCorridor','plaster','stucco','weather','creamTile','ivoryTile','guardTile','whiteDado','in_r_blackboard'):
    variation(mat,1.646,.262,.105,0,.185)
   elif k in ('floorWood','tileRoof','clayPot','in_desk_st_wood','in_r_console_wood','flagStone'):
    variation(mat,3.,.163,.076,0,.133)
   else:variation(mat,12.,.108,.077,.0015 if k in ('door','doorWhite','frame','sash','alum','sill','pvc') else 0,.28)
  for index,(ob,spec) in enumerate(zip(self.order,self.meta['lights'])):
   if ob is None:raise RuntimeError('Missing light '+str(spec))
   if spec['kind']=='POINT':
    ob.location.z+=.243
    ob.data.shadow_soft_size=.213
   if spec['zone']=='shell_structure':
    ob.data.shape='RECTANGLE';ob.data.size=.856;ob.data.size_y=.166
   if spec['zone']=='entrance':
    ob.data.shape='RECTANGLE';ob.data.size=1.055;ob.data.size_y=.24
   # Mild, fixed variation in the phosphor colour and lumen maintenance.
   if spec.get('link'):
    k=((index*101)%47)/47
    ob.data.color=(1.,.961+k*.038,.892+.076*k)
  for ob in self.sc.objects:
   if ob.type!='MESH':continue
   is_fixture=ob.name.endswith('/lighting') or ob.name.startswith('lodgeLamp')
   room=ob.name.split('/')[0] if is_fixture else ''
   for slot in ob.material_slots:
    m=slot.material
    if not m:continue
    if is_fixture and m.name in ('in_r_tube','in_r_louvre','bulb'):
     key=(m.name,room)
     if key not in self.variants:
      new=m.copy();new.name=m.name+' · '+room;self.variants[key]=new
      self.light_mats.append((new,room,principled(m).inputs['Emission Strength'].default_value))
     slot.material=self.variants[key]
    elif m.name=='milky':
     kind='外廊' if ob.name.startswith(('hall','shell')) else '球场'
     if kind not in self.variants:
      new=m.copy();new.name='柔光罩 · '+kind;self.variants[kind]=new
     slot.material=self.variants[kind]
  self.bulb=mats.get(('bulbWarm',False))
  if self.bulb:
   self.bulb.cycles.emission_sampling='NONE'
  self.amber=mats.get(('home_amber',False))
  if '外廊' in self.variants: self.variants['外廊'].cycles.emission_sampling='NONE'
  if '球场' in self.variants:self.variants['球场'].cycles.emission_sampling='NONE'
  self.sc.cycles.volume_bounces=1
  self.sc.cycles.max_bounces=max(9,self.sc.cycles.max_bounces)
  self.sc.cycles.diffuse_bounces=6
  self.sc.cycles.sample_clamp_indirect=8.
  print('Lighting lenses ready',len(self.order),'light sources',len(self.light_mats),'switch groups',flush=True)
 def grade(self,info):
  k=self.env['A'].sky or info.get('sky','day')
  night={'last':.56,'blue':1.,'evening':.79,'night':1.}.get(k,0.)
  air=float(info.get('mist',0))
  lamp=float(info.get('illuminance',1.))
  off=tuple(str(x) for x in info.get('off',[]))
  haze=info.get('haze',0.)
  change=(k,lamp,off,air,haze)
  if change==self.last:return 0
  self.last=change
  if haze and self.airlight is None:
   self.airlight=extinction(self.sc)
  if self.airlight:
   coef,colour=self.airlight
   coef.default_value=-max(haze,0)*280
   colour.default_value=(.89,.85,.764,1) if k in ('flight','early','sunbeam') else ((.191,.208,.331,1) if night else (.734,.807,.911,1))
  if air>0 and self.air is None:self.air=mistbox()
  if self.air is not None:
   box,value=self.air
   value.default_value=air;box.hide_render=air<=0
  self.street.data.energy=night*74.
  for j,(ob,spec) in enumerate(zip(self.order,self.meta['lights'])):
   zone=spec['zone'];power=spec['power']
   if spec.get('night'):power*=night
   elif zone.startswith('room_') or zone=='entrance':
    if zone[5:] in off or ('lodge' in off and zone=='entrance') or '*' in off:power=0
    else:power*=lamp*(.956+.065*((j*991)%317)/317.)
   else:power*=.72+.18*night
   ob.data.energy=power*self.env['A'].extra_light
  for mat,id,power in self.light_mats:
   e=0 if id in off or '*' in off or (id.startswith('lodge') and 'lodge' in off) else lamp*power
   warmth(mat,e,(1.,.976,.921))
  if self.bulb:warmth(self.bulb,.034+night*10,(1.,.652,.338))
  if self.amber:warmth(self.amber,.12+night*1.592)
  if '球场' in self.variants:warmth(self.variants['球场'],.011+night*11.,(.882,.931,1.))
  if '外廊' in self.variants:warmth(self.variants['外廊'],2.72+night*.74,(1.,.876,.672))
  return 0
