"""Camera presets, grouping, and launch from the remote project root.
No jobs start until --run. Every group writes to a fresh job prefix.
"""
import json,subprocess,argparse,shlex,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
nodes=json.loads((here/'nodes.json').read_text())
cams={n['id']:n for n in json.loads((here/'cameras.json').read_text())}
def save(name,obj):(here/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=1))
def configure():
    # The first shots permit review of foliage, a teaching screen, and the gate.
    order=['willow','r204','gate','basketball','r104','sky']
    ranks={k:i for i,k in enumerate(order)}
    # Same view and positions for A/B lighting. Keep route metadata separate.
    alt={
      'willow':('morning',.76),'gate':('evening',.84),
      'yard':('overcast',.22),'goal':('sunset',.46),
      'r204':('evening',1.23),'sky':('evening',.04)}
    versions=[];lights=[];master=[];timeline=[]
    for n in nodes:
        k=n['id'];c=cams[k]
        master.append(dict(c,pixels=8192,samples=80 if n['tier']==2 else 64,threshold=.019))
        if k in alt:
            sky,ev=alt[k];name=k+'_'+sky
            n['alt']=[dict(id=name,sky=sky)]
            versions.append(dict(n,id=name,ev=ev,sky=sky,alt=[]))
            lights.append(dict(c,id=name,sky=sky,ev=ev,pixels=8192,samples=64,threshold=.020))
            timeline.append(dict(c,id=name,sky=sky,ev=ev))
    master.sort(key=lambda n:ranks.get(n['id'],100))
    save('master',master); save('lights',lights);save('lookdev',timeline)
    save('versions',versions);save('album',nodes)
    return master,lights
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--scene',default='tmp/whole5')
    p.add_argument('--batch',default='p1')
    p.add_argument('--gpus',nargs='+',type=int,default=[])
    p.add_argument('--lights',action='store_true')
    p.add_argument('--run',action='store_true')
    p.add_argument('--only',default='')
    a=p.parse_args()
    master,lights=configure()
    if not a.gpus:return
    assert a.batch.isalnum()
    src=lights if a.lights else master
    if a.only:
        src=[n for n in src if n['id'] in a.only.split(',')]
        assert len(src)==len(a.only.split(','))
    frozen=here.parent/'frozen'/Path(a.scene).name
    if 'frozen' in Path(a.scene).parts:frozen=Path(a.scene).resolve().parent
    if a.run and not (frozen/'src/render.py').exists():
        (frozen/'src').mkdir(exist_ok=True,parents=True)
        shutil.copy2('src/render.py',frozen/'src/render.py')
        if not (frozen/'cc').exists():(frozen/'cc').symlink_to(Path('cc').absolute())
        for f in ('master.json','nodes.json','pano_driver.py'):
            shutil.copy2(here/f,frozen/f)
    jobs=[];commands=[];records=[]
    for i,idx in enumerate(a.gpus):
        name=a.batch+chr(97+i)
        ids=[n['id'] for n in src[i::len(a.gpus)]]
        if not ids:continue
        jobs.append(f'{name}:{idx}:{len(ids)}')
        env='LIST=lights PROJECTION=versions' if a.lights else 'LIST=master PROJECTION=nodes'
        cmd=env+' FX_CYCLES='+shlex.quote(str(frozen/'src/render.py'))+' bash panorama/tour/bench.sh '+shlex.join([name,a.scene,str(idx),','.join(ids),'8192','64'])
        commands.append(['tmux','new-session','-d','-s','fxp_'+name,cmd])
        records.append(dict(job=name,gpu=idx,scene=a.scene,ids=ids))
        print(name,idx,len(ids),','.join(ids[:5]))
        if a.run:
            assert not (here.parent/'logs'/('mux_'+name+'.log')).exists(),name
    if a.run:
        assert Path(a.scene,'scene.json').exists()
        (here.parent/'logs'/(a.batch+'_jobs.json')).write_text(json.dumps(records,indent=1))
        for cmd in commands:subprocess.run(cmd,check=True)
    print('tools/py/bin/python panorama/tour/watch.py',' '.join(jobs),'--event all')
if __name__=='__main__':main()
