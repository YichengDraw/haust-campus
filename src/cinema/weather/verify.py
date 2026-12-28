"""Decode a small preview of every delivery frame and flag within-shot jumps."""
from pathlib import Path
from PIL import Image,ImageFile
import numpy as np
import statistics
from story import frames
import json, argparse
args=argparse.ArgumentParser()
args.add_argument("--ready",action="store_true",help="Report only consecutive frames available during rendering")
a=args.parse_args()

root=Path(__file__).resolve().parent
seq=root/'sequence'
album=root/'album'
album.mkdir(exist_ok=True)
stills=['willow_fog_0000','gate_rain_0000','corridor_rain_0000','front_snow_0000']
selected=[71,151,206,328,377,483,573,715]
clips={}
sheet=[]
errors=[]
previous=None
timeline=frames()
if a.ready:
    available={p.stem for p in seq.glob('*.jpg')}
    groups=[]
    for i,shot in enumerate(timeline,1):
        if shot['id'] not in available:continue
        if groups and i==groups[-1][1]+1:groups[-1][1]=i
        else:groups.append([i,i])
    print('Completed ranges',groups)
    assert groups and groups[0][0]==1
    timeline=timeline[:groups[0][1]]
for shot in timeline:
    path=seq/(shot['id']+'.jpg')
    try:
        with Image.open(path) as im:
            assert im.size==(3840,1920),str(im.size)
            im.draft('RGB',(480,240))
            preview=im.convert('RGB').resize((480,240))
    except Exception as exc:
        errors.append([shot['id'],str(exc)])
        continue
    f=shot['frame']
    key=shot['shot']
    if key not in clips:
        clips[key]=[]
        previous=None
    pix=np.asarray(preview,dtype='f4')
    delta=float(np.abs(pix-previous).mean()) if previous is not None else 0.
    clips[key].append([f,round(float(pix.mean()),3),round(delta,3)])
    previous=pix
    if f in selected:sheet.append(path)
outliers=[]
for key,arr in clips.items():
    d=np.array([x[2] for x in arr[1:]])
    if len(d)==0:continue
    median=np.median(d)
    limit=max(median*2.65,median+4.)
    for f,mean,diff in arr:
        if diff>limit or mean<16 or mean>249:outliers.append([key,f,mean,diff])
    print(key,len(arr),round(float(median),2),float(d.max()))
report=dict(errors=errors,outliers=outliers,motion=clips,ready=groups if a.ready else [[1,len(timeline)]])
(root/('audit_ready.json' if a.ready else 'audit.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1))
print('Files read',sum(len(v) for v in clips.values()),'errors',len(errors),'outliers',len(outliers),outliers[:6])
if errors:raise SystemExit(1)
if a.ready:raise SystemExit()
for i,path in enumerate(sheet+[root/'stills'/(k+'.jpg') for k in stills],1):
    dst=album/f'{i:02d}_{path.name}'
    if not dst.exists():dst.hardlink_to(path)
