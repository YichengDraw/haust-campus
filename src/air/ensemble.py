"""Queue 64 headings per season, then compare interpolation with off-grid headings.
One process per GPU under tmux. Existing results on the SSD are reused.
"""
from refine import *
from ports import opening_table,sample_ports
import socket,statistics
N=64
extra=[('summerA',233.4375),('winterA',25.3125),('summerB',98.4375),('winterB',284.0625)]
order=[(f'{season}{num:03}',num*360/N) for rem in (0,2,1,3) for num in range(rem,N,4) for season in ('summer','winter')]+extra
def available(name):return (fine/(name+'.json')).exists()
def enqueue(wid):
 start=last=time.time();made=0;items=[]
 for name,deg in order:
  if available(name):continue
  if name in {f'summer{j:03}' for j in range(40,45)} and not (fine/'tuned').exists():continue
  with open(fine/(name+'.lock'),'a+') as lock:
   try:fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:continue
   if available(name):continue
   item=run(name,deg)
   made+=1;items.append(item['wall'])
   if made==1 or time.time()-last>1620:
    last=time.time()
    n=sum(available(k) for k,a in order);cost=statistics.mean(items[-7:])
    event(f'{wid} {made} done, {n}/{len(order)} total, recent {cost:.1f}s/heading {item["key"]} peak {item["peak"]:.3f} rmsHalf {item["rmsHalf"]:.3f}')
 event(f'{wid} complete {made} in {time.time()-start:.1f}s')
def pack_fine(n=64):
 d=fine/('pack%d'%n);d.mkdir(exist_ok=True)
 keys=[f'{season}{num:03}' for season in ('winter','summer') for num in range(0,N,N//n)]
 assert all(map(available,keys))
 fields=[]
 openings=opening_table()
 evaluate=sample_ports(openings,info,material('summer'))
 coeffs=[];metrics=[];err=[]
 for key in keys:
  cp=np.memmap(fine/(key+'.f32.cp'),dtype='<f4',mode='r',shape=shape)
  at=evaluate(cp)
  coeffs.append(at)
  f=sample(field(key))
  q=quant(f)
  fields.append(q)
  err.append(np.mean(((q[...,:3].astype(float)-128)/46-f[...,:3])**2)*3)
  metrics.append(json.loads((fine/(key+'.json')).read_text()))
 cp=np.stack(coeffs)
 assert np.max(np.abs(cp))<15.
 print('Cp range',round(float(cp.min()),4),round(float(cp.max()),4))
 (d/'ports.gz').write_bytes(gzip.compress(np.rint(cp*2048).astype('<i2').tobytes(),compresslevel=9,mtime=0))
 buf=np.stack(fields).reshape(-1,4)
 buf[1:]=buf[1:]-buf[:-1]
 (d/'fan.gz').write_bytes(gzip.compress(buf.tobytes(),compresslevel=7,mtime=0))
 info2=dict(nx=int(width[0]),ny=int(width[1]),nz=int(width[2]),spacing=2*unit,low=world.tolist(),n=n,directions=360/n,heading=18.25,slot=int(np.prod(width)*4),ports=openings)
 (d/'fan.json').write_text(json.dumps(info2,separators=(',',':')))
 errors=[]
 for name,deg in extra:
  if not available(name):continue
  t=sample(field(name));season=name[:-1]
  u=deg/(360/n);p=int(u);frac=u-p
  a=sample(field(f'{season}{p*(N//n):03}'));b=sample(field(f'{season}{((p+1)%n)*(N//n):03}'))
  de=np.linalg.norm((a*(1-frac)+b*frac-t)[...,:3],axis=-1)
  mask=np.linalg.norm(t[...,:3],axis=-1)>.001
  errors.append(dict(key=name,heading=deg,rms=float(np.sqrt((de[mask]**2).mean())),p95=float(np.percentile(de[mask],95)),ground=float(np.sqrt((de[:3][mask[:3]]**2).mean()))))
 stats=dict(maxWeightedCp=float(np.abs(cp).max()),referencePoints=len(openings),encodingRMS=float(np.sqrt(np.mean(err))),headings=n,checks=errors,
            halfAverage=float(np.mean([m['rmsHalf'] for m in metrics])),halfWorst=float(max(m['rmsHalf'] for m in metrics)),seconds=sum(m['wall'] for m in metrics))
 print(json.dumps(stats))
 (d/'metrics.json').write_text(json.dumps(stats,indent=2))
 (d/'jobs.json').write_text(json.dumps(metrics,indent=2))
def watch():
 prevn=-1
 while True:
  allkeys=[k for k,a in order if available(k)]
  if len(allkeys)==len(order):
   for n in [16,32,64]:pack_fine(n)
   event('all 128+4 packed')
   return
  if len(allkeys)>prevn and len(allkeys)>=32:
   for n in [16,32]:
    if not (fine/('pack%d'%n)/'metrics.json').is_file() and all(available(f'{s}{i:03}') for s in ('summer','winter') for i in range(0,N,N//n)):
     pack_fine(n)
     event(f'pack{n} ready')
  prevn=len(allkeys)
  state={}
  for p in fine.glob('*.out'):
   key=p.stem
   if available(key):continue
   delay=time.time()-p.stat().st_mtime
   if delay>225:state[key]='stalled'
  if state:
   event(str(state));return
  time.sleep(27)
if __name__=='__main__':
 act=sys.argv[1]
 try:
  if act=='worker':enqueue(sys.argv[2])
  elif act=='watch':watch()
  elif act=='pack':pack_fine(int(sys.argv[2]))
  elif act=='pilot':
   openings=opening_table()
   evaluate=sample_ports(openings,info,material('summer'))
   x=evaluate(np.memmap(fine/'summer042.f32.cp',dtype='<f4',mode='r',shape=shape))
   print(len(openings),np.percentile(x,[0,50,100]),'first opening',openings[0],x[0])
 except Exception as e:event(str(sys.argv[1:])+' error '+repr(e));raise

