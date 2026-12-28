"""Verify that all model thresholds are reachable in both directions."""
from pathlib import Path
from collections import defaultdict,deque
import json,sys,itertools,math
from plan import rooms,world,direction,SRC
ROOT=Path(__file__).resolve().parent
nodes=json.loads((ROOT/'nodes.json').read_text())
table={n['id']:n for n in nodes}
assert len(table)==len(nodes)
doors=defaultdict(list)
routes={}
minangle=(1000,'','')
for n in nodes:
    src=n['id']
    assert n['links'] and n['campus']
    routes[src]=n['campus']
    for a in n['links']:
        assert a['id'] in table
        if a.get('door'):doors[a['door']].append((src,a))
    for a,b in itertools.combinations(n['links'],2):
        gap=math.hypot((a['yaw']-b['yaw']+180)%360-180,a['pitch']-b['pitch'])
        minangle=min(minangle,(round(gap,2),src,a['id'],b['id']))
assert minangle[0]>4,minangle
dist={}
for key in table:
    q=deque([key]);cost={key:0}
    while q:
        x=q.popleft()
        for link in table[x]['links']:
            k=link['id']
            if k not in cost:
                cost[k]=cost[x]+1
                q.append(k)
    assert len(cost)==len(table),(key,set(table)-set(cost))
    dist[key]=cost
count=0
for room,r in rooms.items():
    assert routes['r'+room]=='r'+room
    for i,(y,w) in enumerate(r['doors']):
        key=f'{room}-{i+1}'
        enter=[];leave=[]
        for src,a in doors[key]:
            pos=world(r,(r['w'],y,1.19))
            assert [a['yaw'],a['pitch']]==direction(table[src]['p'],pos)
            tar=a['id']
            if table[src]['room']==room:leave.append(tar)
            else:
                assert table[tar]['room']==room
                enter.append(src)
        assert len(enter)==1 and set(enter)==set(leave),(room,i,enter,leave)
        count+=1
assert count==len(doors)
reverse={'gate':'gate','willow':'path','court':'yard','flagpole':'flag','flowers':'flowers',
         'west':'west','ball':'basketball','pitch':'football','pong':'pingpong','ground':'h1cw','fountain':'h1ee',
         'steps':'h1se','balcony':'hall','landing':'stairw','reception':'reception','store':'store',
         **{'r'+r:'r'+r for r in rooms}}
for k,v in reverse.items():assert routes[v]==k
(ROOT.parent/'hashes.json').write_text(json.dumps(dict(toCampus=routes,toPanorama=reverse),ensure_ascii=False,indent=2)+'\n')
out=['# 全景和自由行走的入口','',
     '两页放在同一文件夹。直接打开 Panorama.html#r204 可到五年级一班。次机位如 Panorama.html#r204b 返回原房间的自由行走起点。#204 也会定位到 #r204。','',
     '| 地点 | 全景 | 自由行走 |','|---|---|---|']
for k,v in reverse.items():
    n=table[v]
    out.append(f"| {n['label']} | `Panorama.html#{v}` | `Campus.html#{k}` |")
out+=['','全景里同一地点有多个角度，返回自由行走时合并到该区域的常用出发点。[完整双向对照](hashes.json) 中 toCampus 表示全景到自由行走，toPanorama 为反向推荐。']
(ROOT.parent/'hashes.md').write_text('\n'.join(out)+'\n')
stats=dict(views=len(table),rooms=len(rooms),entrances=count,jumps=sum(len(n['links']) for n in nodes),
           pairs=sum(len(d)-1 for d in dist.values()),maxHops=max(max(d.values()) for d in dist.values()),
           minAngularGap=minangle,campus=len(set(routes.values())))
(ROOT.parent/'route-check.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
