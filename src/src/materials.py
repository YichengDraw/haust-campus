"""Campus surfaces. Texture scale in metres."""
from pathlib import Path
import math
from scene import ROOT,ASSETS
def common(s):
 for name,color,r,m in [
 ('white','#f1f0e9',.59,.01),('paper','#f2f0e5',.89,0),('steel','#868d8c',.40,.67),
 ('alum','#b7bbba',.34,.69),('chrome','#dbdedf',.20,.94),('brass','#c99c4c',.35,.8),
 ('rubber','#202221',.83,0),('ceramic','#eaece8',.2,0),('felt','#a1a29a',.91,0),('charcoal','#343538',.69,.15),
 ('snow','#f7f8f5',.61,0),('coal','#161918',.64,.03),('pearl','#d4d6d0',.39,.15),
 ('putty','#cecbc0',.65,.16),('lead','#575e60',.57,.61),('darkSteel','#414746',.35,.8),
 ('galv','#aaa9a4',.43,.72),('dullPipe','#b9b5a8',.57,.48),('rust','#75432f',.8,.25),
 ('pine','#2f4936',.8,.03),('firPaint','#0c503f',.48,.14),('lawn','#5f8237',.94,.0),
 ('blackInk','#202928',.7,0),('scarlet','#d62823',.48,.07),('maroon','#8e2420',.46,.19),('gold','#ebc35f',.31,.74),
 ('frame','#e1e1da',.34,.38),('sash','#d7d9d3',.41,.37),('sill','#b2b1a3',.66,.05),
 ('seam','#494c48',.68,.05),('pvc','#e8e7e1',.56,.08),('drain','#cbc8bb',.65,.11),
 ('door','#bcbdb5',.41,.19),('doorWhite','#d1d0c7',.46,.16),('hinge','#636c6a',.42,.62),
 ('shirt','#e7e8e1',.78,0),('doorInset','#b3b4ac',.44,.15),('doorRim','#c9c9be',.37,.18),
 ('coping','#b4b3ac',.66,.10),('paverJoint','#7b7970',.91,.0),
 ('schoolBlue','#167fb2',.55,.1),('navyBlue','#29456e',.52,.25),('porchRed','#ab2a25',.37,.28),
 ('enameledBlue','#346491',.41,.3),('skyBlue','#478abc',.48,.18),('coral','#cf3932',.5,.04),
 ('enamel','#f4f1e8',.4,.22),('porcelain','#eef1eb',.3,.07),('ironGray','#737979',.54,.57),
 ('roadMark','#e1dca7',.71,.0),('whiteLine','#f0eee5',.68,.0),('wetIron','#4e5451',.35,.7),
 ('tileTrim','#9c9990',.71,.02),('tileMortar','#bbb7a8',.84,.0),('creamWall','#dcc398',.78,.01),
 ('railBlue','#397eb0',.39,.31),('railTeal','#437f78',.49,.42),('flagRed','#db2126',.77,.01),
 ('flagStar','#ffda43',.66,.02),('rope','#e4dbb9',.83,0),('postBlack','#41454b',.38,.36),
 ('woodEnd','#865333',.68,0),('blueTrim','#0c5d91',.41,.23),('signGray','#323941',.47,.05),
 ('tileRoof','#998f7c',.85,0),('tar','#52504d',.91,.01),('electric','#cfd1c9',.39,.31),
 ('plantEmerald','#416c2c',.85,0),('clayPot','#904a35',.86,.05)
 ]:s.mat(name,color,r,m)
 s.mat('glass','#cfe2e5',.067,.02,alpha=.17,glass=True,transmission=.94,twoside=True,ior=1.48)
 s.mat('lightGlass','#dae4e3',.10,.015,alpha=.12,glass=True,transmission=.93,twoside=True,ior=1.42)
 s.mat('smokeGlass','#8aa4a2',.13,.08,alpha=.26,glass=True,transmission=.86,twoside=True,ior=1.51)
 s.mat('frosted','#bec8c4',.38,.08,alpha=.72)
 s.mat('sandGlass','#c5d3d1',.45,.01,alpha=.83)
 s.mat('milky','#e9efe9',.22,.01,emit=.17)
 s.mat('bulb','#fff7dc',.27,.01,emit=1.2)
 s.mat('bulbWarm','#fff1ce',.24,.0,emit=2.5)
 s.mat('redLed','#f42b1e',.23,.0,emit=1.6)
 s.mat('metalLetter','#b03527',.32,.46,clearcoat=.38)
 s.mat('blackStone','#424346',.29,.16,clearcoat=.21)
 def cc(name,key,size,gain=1.,rough=.66,tint='#ffffff',normal=.6,world=True,metal=0):
  t='cc/'+key+'/'
  s.mat(name,tint,rough,metal,tex=t+'Diffuse.jpg',normal=t+'nor_gl.jpg',roughMap=t+'Rough.jpg',scale=size,gain=gain,nStrength=normal,world=world)
 cc('oak','white_maple_veneer',(1.1,1.45),1,.52,'#d1a576',.43,False)
 cc('maple','white_maple_veneer',(1.,1.6),1,.55,'#f5e7cd',.42,False)
 cc('terrazzo','terrazzo_tiles',2.4,1.7,.5,'#cde3f2',.62)
 cc('masonry','concrete_wall_004',3.95,1.18,.87,'#f3f4f7',.76)
 cc('street','asphalt_02',3.1,1.26,.76,'#e3e8ef',.83)
 cc('courtyard','concrete_pavement_02',3.6,1.45,.74,'#e3e7ef',.73)
 cc('schoolWalk','concrete_floor_02',3.6,1.39,.68,'#e3ebfa',.77)
 cc('stone','granite_tile',1.48,1.48,.51,'#f0f3fc',.63)
 cc('terramat','rectangular_paving',2.1,1.35,.73,'#f7d5cf',.74)
 cc('bark','chinese_hackberry_bark',(.95,2.8),1.38,.88,'#edeaec',.82,False)
 cc('plaster','white_plaster_02',2.4,2.95,.78,'#eaf6ff',.28)
 cc('soiled','concrete_wall_004',2.4,1.0,.84,'#4d4033',.78)
 cc('graypaint','white_plaster_02',1.65,1.74,.81,'#b8c1c8',.35)
 cc('granitePillar','granite_tile',1.75,.61,.36,'#e0e4ed',.34)
 cc('redbrick','rectangular_paving',1.6,1.15,.72,'#b48c84',.51)
 cc('blacktop','clean_asphalt',2.5,1.23,.86,'#f4f2ed',.73)
 cc('screed','wood_textured_concrete',2.6,1.41,.87,'#dddfe9',.7)
 cc('dirt','concrete_floor_02',2.75,.70,.92,'#dbbb9e',1.28)
 cc('walkCement','concrete_floor_02',3.1,1.78,.68,'#d9e5f9',.6)
 s.mat('garden','#f7e9c1',.9,tex='cc/Grass004/Grass004_2K-JPG_Color.jpg',normal='cc/Grass004/Grass004_2K-JPG_NormalGL.jpg',scale=2.5,world=True,gain=1.17)
def palette(s):
 common(s)
 from retrofit import finishes
 def surf(name,key,c,scale,rough=.65,gain=1,normal=.48,**kw):
  root='assets/masonry/'+key
  s.mat(name,c,rough,tex=root+'.jpg',normal=root+'_n.jpg',scale=scale,gain=gain,nStrength=normal,world=True,**kw)
 surf('facade','ceramic','#f5c48e',(2.4,2.4),.52,.93,.64)
 surf('ivoryTile','ceramic','#f5f4ed',2.40,.42,1.05,.69)
 surf('guardTile','ceramic','#faf9f2',(3.6,3.6),.38,1.05,.76)
 surf('creamTile','ceramic','#e6dfca',2.4,.44,1.05,.57)
 surf('blueWall','wear','#168ac4',(3.9,2.25),.56,1,.5)
 surf('blueCorridor','wear','#258abb',(4.55,2.18),.58,1.02,.59)
 surf('powder','paint','#e9e6dd',3.18,.77,1.,.4)
 surf('ceiling','paint','#efede6',3.65,.76,1.,.21)
 surf('sunbleach','paint','#dedcd0',2.5,.77,1.,.48)
 surf('weather','paint','#d4d2ca',3.21,.8,1,.61)
 surf('concreteClass','cement','#899296',3.95,.51,1.06,.31,clearcoat=.087)
 surf('terrazzoGray','chips','#a2a4a0',1.23,.46,1,.51,clearcoat=.18)
 surf('floorWhite','square','#d6d3c9',3.,.39,1,.43,clearcoat=.12)
 surf('floorCold','square','#b1bbbd',3.,.48,.99,.44)
 surf('floorWood','parquet','#ecc491',(3.8,3.1),.33,1.02,.45,clearcoat=.21)
 surf('screenPaint','paint','#ebebe5',2.8,.63,1.04,.34)
 surf('wallbase','paint','#8b8a82',2.4,.61,1.02,.47)
 surf('stucco','paint','#f4eee1',3.2,.81,1.01,.50)
 surf('stepGray','chips','#aaa8a1',1.1,.47,1,.57)
 surf('flagStone','chips','#a26052',1.23,.34,1,.40)
 surf('patio','cement','#b2b0a6',4.25,.72,1.04,.52)
 surf('boulevard','cement','#868788',4.8,.71,.96,.47)
 finishes(s)
 surf('paver','square','#aaa59e',2.4,.72,.99,.87)
