"""Re-use the locked camera path with the higher resolution particle set."""
from pathlib import Path
import argparse,json
p=argparse.ArgumentParser()
p.add_argument('initial',type=Path);p.add_argument('out',type=Path)
a=p.parse_args()
frames=json.loads((a.initial/'timeline.json').read_text())
for f in frames:f['folder']=f['folder'].replace('25','14')
heroes=[frames[i] for i in (57,152,219,303)]
priority=heroes+[f for f in frames if f not in heroes]
sinks=[f for f in priority if f['folder'] in ('lab14','art14')]
hall=[f for f in priority if f['folder'] in ('fill14','pour14')]
art=frames[:84]
album=[frames[i] for i in (57,125,212,303)]
opens=[frames[57],frames[303]]+[f for f in art if f['index']!=57]
for name,data in [('art-only',art),('album',album),('opens',opens),('timeline',frames),('heroes',heroes),('sinks',sinks),('hall',hall)]:
 (a.out/(name+'.json')).write_text(json.dumps(data,separators=(',',':')))
