"""Photograph plans. View samples originate from the full architectural model."""
import json,itertools,sys
from pathlib import Path
base=Path('lighting')
model=json.loads(Path('tmp/whole10/scene.json').read_text())
cams={o['id']:o for o in model['cameras']}
rooms=model['rooms'];album=[]
def take(tag,key,title=None,**kw):
 q=dict(cams['meeting' if key=='room212' else key]);q.update(kw)
 q['id']=tag
 if title:q['title']=title
 album.append(q)
take('gate','return','正门',ev=1.61,sky='overcast')
take('gilt','return','开门前',ev=1.51,sky='flight')
take('path','path','正午之前',sky='flight',ev=.611)
take('willow','path','一条路',sky='morning',ev=.845)
for r in rooms:
 n=r['id']
 ev={'101':1.318,'201':1.27,'112':1.29,'204':1.31,'213':1.255,'207':1.24,'212':1.522,'209':1.33,'113':1.299}.get(n,1.314)
 take('a'+n,'room'+n,r['name'],sky='day',ev=ev)
for r in rooms:
 n=r['id']
 sky='lateral' if r['south'] else 'flight'
 ev={'101':1.306,'201':1.314,'112':1.272,'204':1.296,'213':1.281,'207':1.28,'212':1.44,'209':1.39,'113':1.231}.get(n,1.321)
 take('b'+n,'inside'+n,r['name'],sky=sky,ev=ev-(.285 if sky=='flight' else .03),illuminance=.78)
for k in ['axis','yard','wing','hall','double','field','stair','stairtop','elevated','eastcourt','football','westcourt','garden','flowers','gatehouse','name','turn','wall','desk','approach','lobby']:
 if k in cams:
  sky='day' if k not in ['yard','field','garden','flowers','football','wing','eastcourt','gatehouse','name'] else 'flight'
  e=cams[k].get('ev',.46)-(.21 if sky=='flight' else .04)
  take('v'+k,k,ev=e,sky=sky)
for k,v,night in [('return',.58,-.022),('path',.524,.282),('gatehouse',.768,.258),('field',.404,.238),('hall',.331,-.27),('room204',.317,-.229),('room213',.265,-.34)]:
 for name,val in [('blue',v),('night',night)]:
  take(name+k,k,sky=name,ev=val,illuminance=.753 if name=='blue' else .636)
for k,sky,ev,ill in [('room213','lime',1.881,.22),('room213','lateral',1.978,.134),('room204','early',1.956,.244),('room207','early',2.469,.053),('room102','early',2.13,.16),('room213','sunset',1.344,.283)]:
 take('low'+k+sky,k,sky=sky,ev=ev,illuminance=ill)
for i,c in enumerate(json.loads(Path('feature/opening.json').read_text())):
 if i not in [0,6,9,16]:continue
 q=dict(c);q.update(id=f'opening{i:02}',aspect=16/9)
 album.append(q)
(base/'collection.json').write_text(json.dumps(album,ensure_ascii=False,indent=1))
(base/'book.ids').write_text(','.join(x['id'] for x in album))
print(len(album),'candidates',flush=True)
