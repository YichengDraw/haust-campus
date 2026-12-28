"""Extract the original WebP assets from the offline tour without executing JS."""
import argparse,base64,json,mmap
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    p.add_argument('album',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    for name in ('assets','thumbs'):(a.out/name).mkdir(parents=True,exist_ok=True)
    with a.album.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as view:
        h=b'<script>const DATA='
        begin=view.find(h)+len(h);end=view.find(b';</script>',begin)
        items=json.loads(view[begin:end])['nodes']
        for node in items:
            for rec in [node,*node.get('alt',[])]:
                k=rec['id']
                if not k.replace('_','').isalnum():raise ValueError(k)
                tag=b'<script type="application/x-panorama" id="p-'+k.encode()+b'">'
                off=view.find(tag,end)
                if off<0:raise ValueError(k)
                off+=len(tag)
                (a.out/'assets'/(k+'.webp')).write_bytes(base64.b64decode(view[off:view.find(b'</script>',off)],validate=True))
            (a.out/'thumbs'/(node['id']+'.webp')).write_bytes(base64.b64decode(node['thumb'].split(',',1)[1]))
    print('Extracted',len(items),'viewpoints')
if __name__=='__main__':main()
