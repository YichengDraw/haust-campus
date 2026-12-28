"""Eye-level visits, all locations local to this model."""
from pathlib import Path
import json
from rooms import BASE,PITCH
from scene import *
def locations(s):
 def go(id,name,p,look,area='yard',level=0):
  s.anchor(id,name,p,look,category=area,floor=level)
 go('willow','柳荫道',(-.34,7.91,1.58),(.03,47,2.08))
 go('court','楼前广场',(-5.41,36.15,1.58),(1.28,55.31,4.14))
 go('flagpole','升旗台',(2.55,42.85,1.58),(-.17,46,2.07))
 go('flowers','花坛',(-5.08,47.16,1.58),(-6.26,49.74,.61))
 go('west','西翼画墙',(-7.92,50.01,1.58),(-12.61,51.63,2.02))
 go('ball','篮球场',(17.76,9.01,1.598),(17.65,10.03,.144),'sports')
 go('pitch','足球场',(-26.79,17.65,1.598),(-25.5,17.7,.125),'sports')
 go('pong','乒乓球台',(33.56,4.51,1.598),(33.53,5.51,.8),'sports')
 go('ground','一层外廊',(-7.89,56.16,BASE+1.58),(16.7,56.47,1.98),'hall',1)
 go('steps','楼梯间',(13.76,56.25,BASE+1.58),(13.76,50.3,2.88),'hall',1)
 go('balcony','二层外廊',(1.578,56.49,BASE+PITCH+1.58),(.58,31.,2.33),'hall',2)
 go('landing','楼梯平台',(-15.496,49.673,BASE+PITCH*.5+1.58),(-15.72,55.49,4.21),'hall',2)
 views=json.loads(Path(__file__).with_name('roomviews.json').read_text())
 index={v['id']:v for v in views}
 for r in s.rooms:
  v=index['r'+r['id']]
  with s.group(r['origin'],r['rz']):
   go(v['id'],r['name'],(*v['pos'][:2],1.654 if r['id'] in ('103','107') else 1.58),v['look'],'room',r['floor'])
   s.camera('inside'+r['id'],v['pos'],v['look'],20,ev=1.41)
