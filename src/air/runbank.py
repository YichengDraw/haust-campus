from bank import *
import datetime
events=Path('log/wind.events')
def event(text):
 msg=datetime.datetime.now().isoformat(timespec='seconds')+' '+text
 print(msg,flush=True)
 with events.open('a') as fp:fp.write(msg+'\n')
def compute(key,angle):
 season=re.match('[a-z]+',key)[0];start=time.time()
 lp=Path('log')/('wind_'+key+'.log')
 cmd=[str(base/'canopy'),str(base/(season+'.u8')),str(path(key)),str(angle),'6592','4608']
 with lp.open('w') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
  warning=False
  while proc.poll() is None:
   try: proc.wait(timeout=24)
   except subprocess.TimeoutExpired:pass
   if not warning and time.time()-lp.stat().st_mtime>125:
    event(f'{key} possible stall, inspect '+str(lp));warning=True
 if proc.returncode:raise RuntimeError(key+' '+lp.read_text()[-200:])
 q=quantify(key)
 report=dict(seconds=round(time.time()-start,1),meanSpeed=q['range'][1],maxSpeed=round(q['maximum'],2),key=key)
 with open(base/'log.jsonl','a') as f:f.write(json.dumps(report)+'\n')
 return q
def main():
 order=[('summer',j) for j in [10,12,8,0,4,2,6,14,1,3,5,7,9,13,15,11]]+[('winter',j) for j in range(16)]
 start=prev=time.time();n=0
 for s,num in order:
  k=s+str(num).zfill(2)
  if (base/(k+'.json')).exists():continue
  q=compute(k,num*22.5)
  n+=1
  if n==1 or time.time()-prev>=1200:
   prev=time.time()
   event(f'active {n}/31 last={k} max={q["maximum"]:.3f} time/heading={(prev-start)/n:.1f}s')
 q=compute('summer_check',236.25)
 t=sample(read('summer_check'))[:,:,:,:3]
 m=.5*(sample(read('summer10'))+sample(read('summer11')))[:,:,:,:3]
 e=np.linalg.norm(m-t,axis=-1)
 keep=(np.linalg.norm(t,axis=-1)>.001)
 case=dict(angle=236.25,mae=float(e[keep].mean()),rms=float(np.sqrt(np.mean(e[keep]**2))),p95=float(np.percentile(e[keep],95)))
 (base/'holdout.json').write_text(json.dumps(case,indent=2))
 event('holdout '+str(case))
 pack(16)
 event(f'complete 32+1 in {time.time()-start:.0f}s')
if __name__=='__main__':
 try:main()
 except Exception as e:event('failed '+repr(e));raise

