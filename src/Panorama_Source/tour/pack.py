"""Assemble an offline album. There is no dependency on an HTTP server or a CDN."""
from pathlib import Path
from base64 import b64encode
from PIL import Image
import argparse,json,sys,os
from sources import SOURCES,kind
ROOT=Path(__file__).resolve().parent
def data(file):
    return b64encode(file.read_bytes()).decode('ascii')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('sources',nargs='+',type=Path,help='prepared assets/thumbs directories, in order of priority')
    p.add_argument('--start',default='yard')
    p.add_argument('--game',default='')
    p.add_argument('--nodes',type=Path,default=ROOT/'nodes.json')
    p.add_argument('--partial',action='store_true')
    p.add_argument('--shots',default='')
    p.add_argument('--stats',type=Path)
    args=p.parse_args()
    route=json.loads(args.nodes.read_text())
    table=[];files={};rows=[]
    ids=set(args.shots.split(',')) if args.shots else None
    def find(id):
        for folder in args.sources:
            f=folder/'assets'/(id+'.webp')
            if f.is_file():return f
    def add(id,path):
        files[id]=path
        with Image.open(path) as pic:w,h=pic.size
        if w!=2*h:raise ValueError(path)
        rows.append(dict(key=id,width=w,bytes=path.stat().st_size,src=path.parent.parent.name))
        return w
    for n in route:
        key=n['id']
        if ids and key not in ids:continue
        src=find(key)
        if not src:
            if args.partial:continue
            raise FileNotFoundError(key)
        thumb=src.parent.parent/'thumbs'/src.name
        entry={k:n[k] for k in ('id','label','title','yaw','pitch','floor','room','sky','focus','links','fov','campus')}
        entry.update(thumb='data:image/webp;base64,'+data(thumb),w=add(key,src),source=kind(n))
        for alt in n.get('alt',[]):
            extra=find(alt['id'])
            if not extra:
                if args.partial:continue
                raise FileNotFoundError(alt)
            entry.setdefault('alt',[]).append(dict(alt,w=add(alt['id'],extra)))
        table.append(entry)
    assert table
    start=args.start if args.start in files else table[0]['id']
    known=set(e['id'] for e in table)
    for e in table:e['links']=[l for l in e['links'] if l['id'] in known]
    # Render the first selected location immediately after opening the page.
    out=args.output;out.parent.mkdir(exist_ok=True,parents=True)
    tmp=out.with_suffix('.part')
    metadata=dict(start=start,nodes=table,refs=SOURCES,game=args.game)
    html=(ROOT/'viewer.html').read_text().replace('/*STYLE*/',(ROOT/'viewer.css').read_text())
    html=html.replace('/*DATA*/',json.dumps(metadata,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    js=(ROOT/'sphere.js').read_text()+'\n'+(ROOT/'viewer.js').read_text()
    html=html.replace('/*VIEWER*/',js)
    def script(f,key):
        f.write(('<script type="application/x-panorama" id="p-'+key+'">').encode())
        f.write(b64encode(files[key].read_bytes()))
        f.write(b'</script>\n')
    head,rest=html.split('<!--HERO-->');body,tail=rest.split('<!--PANOS-->')
    with tmp.open('wb') as f:
        f.write(head.encode());script(f,start);f.write(body.encode())
        for key in files:
            if key!=start:script(f,key)
        f.write(tail.encode())
    os.replace(tmp,out)
    summary=dict(scenes=len(table),panoramas=len(files),rooms=len({n['room'] for n in table if n['room']}),links=sum(len(n['links']) for n in table),size=out.stat().st_size)
    if args.stats:args.stats.write_text(json.dumps({**summary,'frames':rows},indent=1))
    print(out,summary)
if __name__=='__main__':main()
