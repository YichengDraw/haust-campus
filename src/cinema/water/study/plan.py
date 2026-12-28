"""Use the production lens and pose for direct comparison crops."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('timeline',type=Path)
p.add_argument('out',type=Path)
p.add_argument('--offset',type=int,default=0,help='Source index shift relative to original timeline')
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
frames=json.loads(a.timeline.read_text())
for f in frames:f['frame']+=a.offset
for n in (57,152,219,303):
 for radius in (0,1):
  selection=frames[n-radius:n+1+radius]
  name=f'plan{n}'+('_3' if radius else '')+'.json'
  (a.out/name).write_text(json.dumps(selection))
