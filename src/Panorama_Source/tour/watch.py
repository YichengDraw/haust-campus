"""One incremental status reader for a full group of Cycles jobs."""
import argparse,subprocess as sub,time,re,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('jobs',nargs='+',help='name:gpu:count')
p.add_argument('--event',choices=['check','done','frame','all','ready','rendered'],default='done')
p.add_argument('--heartbeat',type=int,default=1800)
p.add_argument('--step',type=int,default=20)
args=p.parse_args()
jobs={j.split(':')[0]:(j.split(':')[1],int(j.split(':')[2])) for j in args.jobs}
logs=Path('panorama/logs')
def output(*cmd):
    return sub.run(cmd,capture_output=True,text=True).stdout.strip()
class Log:
    def __init__(self,name):
        self.name=name;self.off={};self.frames={};self.peak=0
        self.last='-';self.err='';self.exit=False;self.finish=False;self.active=False
        self.lastmsg=time.time();self.started=None;self.zero=None;self.optix=False
    def read(self,path):
        if not path.exists():return
        with path.open('rb') as f:
            f.seek(self.off.get(path,0))
            while True:
                b=f.readline()
                if not b.endswith(b'\n'):break
                self.off[path]=f.tell();self.lastmsg=time.time()
                s=b.decode('utf8','replace').strip()
                if s.startswith(('Traceback','Error:','CUDA error','Killed')) or 'out of memory' in s.lower():
                    self.err=s[:120]
                if s.startswith('Using '):self.optix=True
                if s.startswith('EXIT '):
                    self.exit=True
                    if not s.startswith('EXIT 0 '):self.err=s
                if s.startswith('COMPLETE '):
                    self.finish=True
                    if not s.startswith('COMPLETE 0 '):self.err=s
                if s.startswith('BEGIN '):
                    self.last=s.split()[1];self.started=time.time()
                if s.startswith('FINISH '):
                    _,k,t=s.split()[:3]
                    self.frames[k]=float(t.rstrip('s'));self.started=None
                if s.startswith('Previous frame exists '):self.frames[Path(s.split()[-1]).stem]=0
    def state(self,active,total,util):
        now=time.time()
        if self.err:return 'error'
        if not active:
            return 'done' if len(self.frames)==total and self.exit and self.finish else 'stopped'
        if self.exit:return 'encoding'
        if util>0 or not self.started:self.zero=None
        elif not self.zero:self.zero=now
        if self.zero and now-self.zero>180:return 'idle'
        if now-self.lastmsg>600:return 'silent'
        return 'running' if self.optix else 'loading'
    def line(self,state,idx,total,util,free,mem):
        self.peak=max(mem,self.peak)
        samples=[t for t in self.frames.values() if t>0]
        count=len(self.frames)
        mean=sum(samples)/len(samples) if samples else None
        eta=round((total-count)*mean/60) if mean else None
        speed=(f'avg={mean:.0f}s eta={eta}min' if mean else 'first')
        return f'[L40S:{self.name}] {state} {count}/{total} {self.last} {speed} GPU{idx}={util}% own={mem}MiB peak={self.peak}MiB free={free}MiB '+self.err
reader={name:Log(name) for name in jobs}
def sample():
    raw=output('nvidia-smi','--query-gpu=index,utilization.gpu,memory.free','--format=csv,noheader,nounits')
    gpu={i:(int(u),int(m)) for i,u,m in (s.split(', ') for s in raw.splitlines())}
    processes=output('nvidia-smi','--query-compute-apps=pid,used_memory','--format=csv,noheader,nounits')
    mem={i:int(m) for i,m in (s.split(', ') for s in processes.splitlines()) if m.isdigit()}
    tasks=output('ps','-u',os.environ.get('USER','nobody'),'-o','pid=,args=')
    sessions=output('tmux','list-sessions','-F','#{session_name}').splitlines()
    result={}
    for name,(idx,total) in jobs.items():
        r=reader[name]
        r.read(logs/('pano_'+name+'.log'))
        r.read(logs/('mux_'+name+'.log'))
        own=max([mem.get(s.split(None,1)[0],0) for s in tasks.splitlines() if '/pano/'+name+' ' in s+' ' and 'pano_driver.py' in s]+[0])
        util,free=gpu[idx]
        state=r.state('fxp_'+name in sessions,total,util)
        result[name]=(state,len(r.frames),own,r.line(state,idx,total,util,free,own))
    return result
def main():
    first=time.time();before=None
    while True:
        out=sample();why=None
        for k,(state,count,mem,line) in out.items():
            if state in ('error','stopped','idle','silent'):why='fault'
            if state in ('encoding','done') and args.event=='rendered':why=why or 'rendered'
            if state=='done' and args.event in ('done','frame'):why=why or 'done'
            if before and args.event=='frame' and count!=before[k][1]:why=why or 'frame'
        if args.event=='check' or time.time()-first>=args.heartbeat:why=why or 'check'
        if args.event=='ready' and all(v[1] for v in out.values()):why=why or 'ready'
        if all(v[0]=='done' for v in out.values()):why=why or 'all'
        if why:
            for state,count,mem,line in out.values():print(line.rstrip())
            break
        before=out
        time.sleep(args.step)
if __name__=='__main__':main()
