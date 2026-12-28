"""Check off-grid wind directions against independent high-resolution solves."""
from refine import *
bank=np.frombuffer(gzip.decompress((fine/'pack16/fan.gz').read_bytes()),dtype=np.uint8).reshape(-1,4)
decoded=np.cumsum(bank,axis=0,dtype=np.uint8).reshape(2,16,14,72,80,4)
summary=[]
for id in (41,42,43):
 key=f'summer{id:03d}'
 target=sample(field(key))[...,:3]
 valid=np.linalg.norm(target,axis=-1)>.001
 w=(id-40)/4
 u=decoded[1,10,...,:3].astype(float)
 v=decoded[1,11,...,:3].astype(float)
 vx=(np.floor(.5+u*(1-w)+v*w)-128)/46
 err=np.linalg.norm(vx-target,axis=-1)
 def score(e):return round(float(np.sqrt(np.mean(np.square(e)))),6)
 r=dict(angle=id*360/64,raw_direction_ids=[40,44],metric='velocity vector RMS / reference speed',active=int(valid.sum()),total=score(err[valid]),low=score(err[:3][valid[:3]]),ground_sample_heights_m=[.625,1.875,3.125])
 print(r)
 summary.append(r)
Path('wind_holdouts.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))

