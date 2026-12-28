"""Tour route and scene metadata. Positive Y is zero bearing. Clockwise is positive."""
from pathlib import Path
from math import atan2,sin,cos,hypot,degrees,pi
import sys
SRC=Path(__file__).resolve().parents[2]/'src'
sys.path.insert(0,str(SRC))
from rooms import make_rooms
import json
HERE=Path(__file__).resolve().parent
rooms={r['id']:r for r in make_rooms()}
views=json.loads((SRC/'roomviews.json').read_text())
nodes={}
def world(r,p):
    x,y,z=p;a,b,c=r['origin'];t=r['rz']
    return [a+x*cos(t)-y*sin(t),b+x*sin(t)+y*cos(t),c+z]
def direction(origin,target):
    dx,dy,dz=(b-a for a,b in zip(origin,target))
    return [round(degrees(atan2(dx,dy)),2),round(degrees(atan2(dz,hypot(dx,dy))),2)]
def point(id,label,title,pos,look,ev,sky='day',fov=84,floor=0,room='',focus='',source='model',tier=1):
    assert id not in nodes
    p=[round(v,4) for v in pos]
    yaw,pitch=direction(pos,look)
    nodes[id]=dict(id=id,label=label,title=title,p=p,yaw=yaw,pitch=pitch,ev=ev,sky=sky,floor=floor,room=room,fov=fov,focus=focus,source=source,tier=tier,links=[])
def camera(n):
    x,y,z=n['p']
    return dict(id=n['id'],p=n['p'],look=[x,y+1,z],aspect=2,lens=21,ev=n['ev'],sky=n['sky'],pano=True)
def link(origin,dest,via=None,label=None,drop=None,door=''):
    a=nodes[origin];b=nodes[dest]
    yaw,pitch=direction(a['p'],via or b['p'])
    a['links'].append(dict(id=dest,label=label or b['label'],yaw=yaw,pitch=pitch if drop is None else drop))
    if door: a['links'][-1]['door']=door
from route import exterior,galleries,routes
def indoors():
    for v in views:
        r=rooms[v['room']];k=r['kind'];id=v['id']
        source={'nap':'visit','meeting':'visit','music':'lesson','class':'lesson','computer':'about','lab':'about','media':'about','dining':'food'}.get(k,'model')
        point(id,r['name'],v['title'],world(r,v['pos']),world(r,v['look']),
              ev={'wc':1.52,'nap':1.49,'meeting':1.65,'music':1.30,'media':1.45}.get(k,1.38),floor=r['floor'],fov=v['fov'],room=r['id'],focus=v['focus'],source=source,tier=2 if id in ('r101','r102','r204','r204b','r109','r210','r212','r213','r209','r201') else 1)
GAME={
 'gate':'gate','path':'willow','willow':'willow','yard':'court','sky':'court','court':'court',
 'flowers':'flowers','west':'west','flag':'flagpole','basketball':'ball','football':'pitch',
 'goal':'pitch','sideline':'west','pingpong':'pong','reception':'reception','store':'store',
 'h1ee':'fountain','h1sw':'steps','h1se':'steps','stairw':'landing','staire':'landing'}
def campus(n):
    if n['room']:return 'r'+n['room']
    if n['id'] in GAME:return GAME[n['id']]
    return {1:'ground',2:'balcony'}[n['floor']]
def generate():
    nodes.clear()
    exterior(point)
    galleries(point)
    indoors()
    routes(link,nodes,rooms,world)
    # A wider view of the chalk drawing and a lower view of the serving counter.
    nodes['r108'].update(yaw=48.0,pitch=-5.0)
    nodes['r110b'].update(yaw=-54.5,pitch=-23.0)
    nodes['h1ee'].update(yaw=-103.0,pitch=-10.5,fov=77)
    nodes['h2ee'].update(yaw=79.0,pitch=-4.6,fov=62,focus='从敞开的门扇之间，望向东端的长凳和窗边绿植。')
    nodes["r112"]["yaw"]+=11
    nodes["r113b"]["yaw"]-=15
    for n in nodes.values():n["campus"]=campus(n)
    (HERE/'nodes.json').write_text(json.dumps(list(nodes.values()),ensure_ascii=False,indent=1))
    (HERE/'cameras.json').write_text(json.dumps(list(map(camera,nodes.values())),ensure_ascii=False,indent=1))
if __name__=='__main__':generate()
