# Preliminary Cp-vs-opening tests. Five closely spaced 230-degree cases.
# This trial pack is NOT distributed. It supplies fixed pressure maps for QA.
from refine import *
from ports import opening_table,sample_ports
target=Path('tmp/indoorTrial')
target.mkdir(exist_ok=True)
for f in Path('tmp/web5').iterdir():
 if f.name in ('fan.json','ports.gz','Campus.html') or not f.is_file():continue
 d=target/f.name
 if not d.exists():d.symlink_to(f.resolve())
rows=opening_table()
take=sample_ports(rows,info,material('summer'))
def cp(name):
 return take(np.memmap(fine/(name+'.f32.cp'),dtype='<f4',mode='r',shape=shape))
v=cp('summer042')
data=np.rint(np.broadcast_to(v,(32,)+v.shape)*2048).astype('<i2')
(target/'ports.gz').write_bytes(gzip.compress(data.tobytes(),mtime=0))
d=json.loads((base/'fan.json').read_text())
d.update(ports=rows)
(target/'fan.json').write_text(json.dumps(d))
print(len(rows),v.min(),v.max())

