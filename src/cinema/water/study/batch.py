"""Independent resumable second-pass mesh conversion, single manifest per shot."""
import argparse,os,time,json,sys,traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed

def convert(args):
 phase,src,out,entry,spacing=args
 from surface import surface,temporal
 work=out/'partial'/str(os.getpid());work.mkdir(parents=True,exist_ok=True)
 frame=entry['frame'];name=f'{frame:05d}.npz'
 dest=out/name
 if dest.exists():return
 if phase=='spatial':surface(entry,src,work,spacing,False)
 else:temporal(entry,src,work,24,1)
 os.replace(work/name,dest)

def execute(args,name):
 mesh=args.output;source=args.source/name
 try:records=json.loads((source/'frames.json').read_text())
 except (FileNotFoundError,json.JSONDecodeError):
  if args.follow:return False
  raise
 table={e['frame']:e for e in records}
 first,count,mm={'fill14':(0,102,.24),'pour14':(8,60,.24),'art14':(0,84,.34),'lab14':(0,84,.34)}[name]
 if args.selected:
  first,count={"art14":(0,84),"lab14":(57,1),"fill14":(40,3),"pour14":(34,1)}[name]
 complete=all(j in table for j in range(first,first+count))
 if not args.follow:assert complete,name
 dest=mesh/name;dest.mkdir(exist_ok=True,parents=True)
 spatial=dest if name!='fill14' else mesh/'raw'/name
 spatial.mkdir(exist_ok=True,parents=True)
 for d in (dest,spatial):
  (d/'frames.json').write_text(json.dumps(records))
 stages=[('spatial',source,spatial)]
 if spatial!=dest:stages.append(('temporal',spatial,dest))
 plan=[j for j in range(first,first+count) if j in table]
 lead=[j for j in plan if j in (0,12,57,65,67,68,69,71,40,41,42,83,96)]
 plan=lead+[j for j in plan if j not in lead]
 for phase,src,out in stages:
  tic=time.monotonic()
  ready=plan if phase=='spatial' else [j for j in plan if (j==first or j-1 in table) and (j==first+count-1 or j+1 in table)]
  if args.selected and phase=="temporal":ready=[j for j in ready if j==41]
  queue=[j for j in ready if not (out/f'{j:05d}.npz').exists()]
  if not queue:continue
  print(f'START {name} {phase} {len(queue)} frames',flush=True)
  with ProcessPoolExecutor(max_workers=args.workers) as pool:
   jobs=[pool.submit(convert,(phase,src,out,table[j],mm*.001)) for j in queue]
   for n,f in enumerate(as_completed(jobs),1):
    f.result()
    print(f'COMMIT {name} {phase} {n}/{len(queue)} {(time.monotonic()-tic)/n:.2f}s/frame',flush=True)
  print('DONE',name,phase,flush=True)
 if complete:print('SHOT OK',name,len(plan),flush=True)
 else:print('WAIT',name,len(plan),'/',count,flush=True)
 return complete
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('names',nargs='+')
 p.add_argument('--source',type=Path,default=Path('../fluid/refined'))
 p.add_argument('--output',type=Path,default=Path('edition2'))
 p.add_argument('--workers',type=int,default=3)
 p.add_argument('--selected',action='store_true',help='only opening and album, including adjacent fill frames for temporal alignment')
 p.add_argument('--follow',action='store_true')
 args=p.parse_args()
 for name in args.names:
  while not execute(args,name):time.sleep(25.)
 print('MESH COMPLETE',flush=True)
