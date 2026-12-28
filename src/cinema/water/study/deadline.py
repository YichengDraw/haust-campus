"""One-shot heartbeat for the two independent water sequences. Run on the render host."""
import datetime,re,signal,subprocess,sys,time
from pathlib import Path
tz=datetime.timezone(datetime.timedelta(hours=8))
def local():return datetime.datetime.now(tz)
def clock(at):
 h,m=map(int,at.split(':'))
 return local().replace(hour=h,minute=m,second=0,microsecond=0)
def found(d):return {int(p.stem[1:]) for p in Path(d,'frames').glob('w????.jpg')}
def end_sinks():
 # Per the 16:54 delivery change only the opening art shot is part of edition 2.
 log=Path('edition2/log/s2')
 watched=log.with_suffix('.phase')
 pid=(log.with_suffix('.pid')).read_text().strip()
 proc=Path('/proc',pid)
 def target():
  if not proc.exists():return
  caller=(proc/'cmdline').read_bytes().split(b'\0')
  if caller[1:4]!=[b'cinema/water/study/render14.sh',b'2',b's']:return
  for child in (proc/'task'/pid/'children').read_text().split():
   fp=Path('/proc',child,'cmdline')
   if not fp.exists():continue
   args=fp.read_bytes().split(b'\0')
   if all(s.encode() in args for s in ['cinema/water/macro.py','edition2/sinks.json','edition2','--worker','s2']):return int(child)
 child=target()
 if not child:raise SystemExit('s2 Blender child not identified')
 while proc.exists():
  art=len(found('edition2')&set(range(84)))
  if art==84 or local()>=clock('18:08'):
   if child!=target():raise SystemExit('s2 Blender already exited')
   reason=f'{local():%H:%M:%S} art {art}/84. End extended shot at the approved editorial cutoff.'
   watched.write_text(reason+'\n');print(reason,flush=True)
   import os
   os.kill(child,signal.SIGINT)
   for _ in range(25):
    if not proc.exists():return
    time.sleep(1.)
   if target()==child:os.kill(child,signal.SIGTERM)
   return
  time.sleep(20 if art<82 else 4)
 raise SystemExit('s2 ended before planned cutoff')
if sys.argv[1]=='end-sinks':
 end_sinks()
 raise SystemExit(0)
at=clock(sys.argv[1])
jobs={k:Path('production/log') for k in ['w1','w5','cpuA','cpuB','cpuC']+sys.argv[2:]}
jobs.update({k:Path('edition2/log') for k in ('s2','fill14')})
idle={};first=True
while True:
 now=local();out=[];error=[]
 original=found('production');art=found('edition2')&set(range(84))
 gpu=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
 info={k:(u,m) for k,u,m in (s.split(', ') for s in gpu.splitlines())}
 rate=0;active=0
 for name,root in jobs.items():
  file=root/(name+'.log')
  data=file.read_text(errors='ignore')
  scheduled=file.with_suffix('.phase').exists()
  end=file.with_suffix('.exit')
  pid=file.with_suffix('.pid').read_text().strip()
  if end.exists() and (scheduled or end.read_text().strip()=='0'):
   out.append(name+' done');continue
  stat=''
  if name.startswith(('w','s')):
   u,m=info[name[1:]];stat=f'{u}%/{m}MiB'
   if u=='0' and time.time()-idle.setdefault(name,time.time())>300:error.append(name+' idle')
   if u!='0':idle.pop(name,None)
  if not scheduled and (end.exists() or not Path('/proc',pid).exists() or time.time()-file.stat().st_mtime>(1180 if name.startswith('cpu') else 560) or re.search(r'Traceback|out of (GPU )?memory|CUDA error|Error:|[ =]NaN\b',data,re.I)):
   error.append(name+': '+' '.join(data.splitlines()[-4:])[-360:])
  if name=='fill14':
   out.append(name+' '+data.splitlines()[-1]);continue
  timings=list(map(float,re.findall(r'FINISH w\d+ ([\d.]+)s',data)))
  t=sum(timings[-9:])/max(len(timings[-9:]),1)
  if root.parts[0]=='production':
   active+=1
   if t:rate+=1/t
  out.append(f'{name} {len(timings)}f {t:.1f}s/f {stat}')
 flags=(len(original)==330,len(art)==84)
 if not first and any(a and not b for a,b in zip(flags,old)) or error or not active or now>=at:
  print(f'{now:%H:%M:%S} production {len(original)}/330 art {len(art)}/84',f'ETA {now+datetime.timedelta(seconds=(330-len(original))/rate):%H:%M}' if rate else '')
  print(*out,*error,sep='\n');raise SystemExit(int(bool(error)))
 first=False;old=flags
 time.sleep(min(23,max(1,(at-now).total_seconds())))
