"""Select low resolution colour proofs before full-size stills."""
from pathlib import Path
import json,sys
d=Path(__file__).resolve().parent
world=json.loads(Path('tmp/whole10/scene.json').read_text())
cams={a['id']:a for a in world['cameras']}
shots=[]
def shot(tag,key='gate',**kw):
 shots.append(dict(cams.get(key,{}),id=tag,**kw))
shot('archive_gate','gate',ev=1.69,aspect=1.)
shot('street','return',sky='night',ev=1.83,aspect=2.)
shot('walk','path',sky='earlysoft',ev=.91,mist=.0024,aspect=2.)
shot('walk2','path',sky='flight',ev=.51,mist=.0011,aspect=2.)
shot('guests','path',sky='blue',ev=1.09,mist=.0025,aspect=2.)
shot('cobalt','path',sky='night',ev=1.4,mist=.0012,aspect=2.)
shot('atrium','hall',sky='lateral',ev=.63,aspect=2.)
shot('eve','hall',sky='blue',ev=.81,aspect=2.)
shot('study','room204',sky='early',ev=1.46,off=['204'],aspect=2.)
shot('study2','room204',sky='day',ev=1.38,aspect=2.)
shot('study3','room204',sky='night',ev=1.06,aspect=2.)
shot('study4','room204',sky='night',ev=1.85,off=['204'],aspect=2.)
shot('sunset','room102',sky='sunbeam',ev=1.19,off=['102'],aspect=2.)
shot('late','room207',sky='early',ev=1.05,off=['207'],aspect=2.)
shot('piano','room213',sky='lime',ev=.97,off=['213'],aspect=2.)
shot('shadow','room213',sky='lateral',ev=1.12,off=['213'],mist=.0026,aspect=2.)
shot('streetA','roof',sky='flight',p=[-44.03,-39.72,53.9],look=[4.5,27.3,3.6],lens=28,ev=.63,mist=.0016,aspect=2.)
shot('streetB','roof',sky='flight',p=[31.58,-36.08,48.4],look=[-6.2,25.,1.1],lens=25,ev=.61,mist=.0018,aspect=2.)
shot('streetC','roof',sky='early',p=[-4.,-27.,66.7],look=[-1.1,21.,.3],lens=21,ev=.86,mist=.0024,aspect=2.)
shot('streetD','roof',sky='flight',p=[23.,-12.11,17.3],look=[-3.,26.,1.6],lens=26,ev=.67,mist=.0019,aspect=2.)
shot('streetE','roof',sky='flight',p=[6.24,-10.21,7.7],look=[.0,7.,2.6],lens=28,ev=.77,mist=.0019,aspect=2.)
shot('studio','roof',sky='blue',p=[-3.,21.,16.3],look=[2.,58.6,3.36],lens=23,ev=1.01,mist=.0021,aspect=2.)
(d/'angles.json').write_text(json.dumps(shots,indent=1,ensure_ascii=False))
print(','.join(s['id'] for s in shots))

