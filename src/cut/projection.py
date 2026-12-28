"""Read back actual encoded frames. Check decoded luminance, continuity, cuts and chapter framing."""
import cv2,numpy as np,sys,time,subprocess as sp,json,os
from pathlib import Path
cv2.setNumThreads(1)
base=Path('output/delivery/cut')
folder=base/sys.argv[1]
out=folder/'timeline'
out.mkdir(exist_ok=True)
plan=json.load(open('cut/edit.json'))
targets=[6,21,52,102,175,238,347,424,526,592,617,639,764]
for t in plan[1:]:
 a=t['offset'];n=t['frames']
 for k in (.09,.46,.9):targets.append(int(a+k*n))
targets.extend([3288,3364,3458,3550,3864,3901,3940,3975,4011,4056,4080,4091])
targets=sorted(set(targets))
videosrc=folder/'film.mp4'
while not videosrc.exists():time.sleep(7)
shots,labels,prev=[],[],None
metrics=[]
W,H=480,240
p=sp.Popen(['ffmpeg','-v','error','-nostdin','-threads','12','-i',str(videosrc),'-filter_threads','4','-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=sp.PIPE)
for n in range(4092):
 raw=p.stdout.read(W*H*3)
 if len(raw)<W*H*3:raise RuntimeError(str(n))
 a=np.frombuffer(raw,dtype=np.uint8).reshape(H,W,3)
 light=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
 ell=cv2.resize(light,(160,80),interpolation=cv2.INTER_AREA)
 delta=0 if prev is None else float(cv2.mean(cv2.absdiff(ell,prev))[0])
 metrics.append((n,round(float(ell.mean()),4),round(float(ell.std()),3),round(delta,4)))
 prev=ell.copy()
 if n in targets:
  shots.append(a.copy());labels.append(n)
assert p.wait()==0
(out/'metrics.json').write_text(json.dumps(metrics))
for j in range(0,len(shots),18):
 canvas=np.zeros((6*(H+24),3*W,3),dtype='uint8')+18
 for idx,im in enumerate(shots[j:j+18]):
  x=(idx%3)*W;y=idx//3*(H+24)
  n=labels[j+idx];t=next(t for t in plan if t['offset']<=n<t['offset']+t['frames'])
  canvas[y:y+H,x:x+W]=im
  cv2.putText(canvas,f'{n/24:06.2f}s  {t["id"]}  #{n}',(x+8,y+H+17),cv2.FONT_HERSHEY_SIMPLEX,.45,(230,230,230),1,cv2.LINE_AA)
 cv2.imwrite(str(out/('s%02d.jpg'%(j//18))),canvas,[cv2.IMWRITE_JPEG_QUALITY,94])
cut={t['offset'] for t in plan}
live=[r for r in metrics[29:-92] if r[0] not in cut]
worst=sorted(live,key=lambda r:r[-1],reverse=True)[:8]
answer={'frames':len(metrics),'missing':[r[0] for r in live if r[1]<4.5 or r[2]<1],'repeats':[r[0] for r in live if r[3]<.025],'fastest':worst,'shots':len(targets)}
print(answer,flush=True)
(out/'result.json').write_text(json.dumps(answer,indent=1))
