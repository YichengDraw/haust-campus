import cv2,numpy as np,sys
from pathlib import Path
p=Path('render/vse')
cap=cv2.VideoCapture('previewsite/河南科技大学附属小学·4K.mp4')
proof=[]
for f in sorted(p.glob('*.png')):
 t=int(f.stem)
 a=cv2.imread(str(f))
 cap.set(cv2.CAP_PROP_POS_FRAMES,t-1)
 ok,b=cap.read();assert ok
 b=cv2.resize(b,(960,480),interpolation=cv2.INTER_AREA)
 err=float(cv2.absdiff(a,b).mean())
 print(t,a.shape, 'MAE',round(err,2),'luma',round(float(a.mean()),1),round(float(b.mean()),1))
 proof.append(cv2.resize(np.concatenate([a,b],axis=1),(800,200),interpolation=cv2.INTER_AREA))
assert len(proof)==6
cv2.imwrite('render/vse/qa.jpg',np.concatenate(proof,axis=0))
