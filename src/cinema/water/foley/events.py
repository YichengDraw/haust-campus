"""Extract per-frame millilitres, valve state and simulated contact from solver logs."""
from pathlib import Path
import json,sys
base=Path(sys.argv[1])
timeline=json.loads(Path(sys.argv[2]).read_text())
out=[]
for folder in dict.fromkeys(s['folder'] for s in timeline):
    d=json.loads((base/folder/'frames.json').read_text())
    for s in (s for s in timeline if s['folder']==folder):
        f=s['frame'];a=d[f];m=a['statistics']
        prev=d[max(0,f-1)]['statistics']
        ml=1.e6*m[16]
        input_mlps=(m[2]-prev[2])*ml*24 if f else a['rate']*1.e6
        out.append(dict(id=s['id'],folder=folder,frame=f,seconds=s['time'],inlet=input_mlps,
             cup=m[5]*ml,drain=m[3]*ml,airGap=m[14],speed=m[11],density=a['density'],tension=a['tension']))
assert len(out)==330
Path(__file__).with_name('events.json').write_text(json.dumps(out,separators=(',',':')))
