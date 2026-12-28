"""Export every hit and anchor from the same assemble() used for the campus."""
import collections
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from build import assemble
from geometry import phys
from scene import dumpable

if __name__ == '__main__':
    scene = assemble()
    out = Path(sys.argv[1]) if len(sys.argv)>1 else Path('routes.json')
    hits = phys(scene)
    data = dict(entities=scene.entities, anchors=scene.anchors, rooms=scene.rooms, shapes=hits)
    out.write_text(json.dumps(data, ensure_ascii=False, default=dumpable, separators=(',',':')))
    print('shape counts',collections.Counter(h[0] for h in hits),'with actor',sum(h[1]>=0 for h in hits))
    print('collidable actors',collections.Counter(scene.entities[i]['kind'] for i in {h[1] for h in hits if h[1]>=0}))
