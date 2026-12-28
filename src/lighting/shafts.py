import json
from pathlib import Path
p=Path('lighting')
q=json.loads((p/'collection.json').read_text())
cams={x['id']:x for x in q}
rows=[cams[k] for k in ['a204','a213','a209','b209','a104','b104','b109','a113','lowroom204early','lowroom213lime','lowroom207early']]
def study(key,sky,ev,lum=0,n='',**kw):
 r=dict(cams[key]);r.update(id=key+'_'+sky+n,sky=sky,ev=ev,illuminance=lum,**kw)
 rows.append(r)
for name in ['a213','b213','b113','a210','b205','a204','a104','a207','a203','b101','a102','a109','b109','a209']:
 south=name.endswith(('213','113'))
 study(name,'lime' if south else 'early',2.714 if south else 3.233)
 study(name,'sunset' if south else 'flight',2.35,.058)
for key in ['a213','a210','a104','a204']:
 for sky in ['clear','gold','lateral','morning']:
  study(key,sky,2.247,.137)
(p/'shafts.json').write_text(json.dumps(rows,ensure_ascii=False))
print(len(rows))

