from pathlib import Path
import json
p=Path(__file__).resolve().parents[1]
for name,sk,begin,end in [('glide','rise',577,634),('green','rise',635,669),('ivory','coda',1813,1908),('glass','coda',1531,1608),('goldrail','coda',1999,2112),('leaves','coda',1909,1998)]:
 src='long' if sk=='rise' else 'main'
 base=json.loads((p/'farm'/(src+'.json')).read_text())
 present={r['frame'] for r in json.loads((p/'lighting'/(sk+'.json')).read_text())}
 f=[q for q in base[begin-1:end] if q['frame'] not in present]
 print(name,len(f),f[0]['frame'],f[-1]['frame'])
 (p/'lighting'/(name+'.json')).write_text(json.dumps(f))

