from pathlib import Path
import json
p=Path(__file__).resolve().parents[1]
base=json.loads((p/'farm/long.json').read_text())
present={r['frame'] for r in json.loads((p/'lighting/rise.json').read_text())}
for name,begin,end in [('highrun',337,415),('trees',670,792),('behind',505,576),('hoist',239,336),('slip',416,436),('altitude',41,238)]:
 f=[r for r in base[begin-1:end] if r['frame'] not in present]
 print(name,len(f),f[0]['frame'],f[-1]['frame'])
 (p/'lighting'/(name+'.json')).write_text(json.dumps(f))

