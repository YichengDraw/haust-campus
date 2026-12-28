"""Tour locations and visible walk markers. Coordinates are in model space only."""
def exterior(point):
    point('gate','校门','校名牌前',(.11,-7.27,1.59),(0,15.,1.81),1.72,'overcast',72,source='gate',tier=2,focus='白底竖牌在右，进门便是两排垂柳。')
    point('path','柳荫道','入校小路',(-.34,7.91,1.58),(.03,47.,2.08),.65,source='gate',tier=2,focus='透过树荫，能看见南北小路尽头的教学楼。')
    point('willow','树下','球场之间',(.16,23.74,1.57),(.15,55.8,3.3),.71,source='gate',tier=2,focus='站在绿化带的开口，左右分别通向两片球场。')
    point('yard','教学楼前','前庭',(-5.41,36.15,1.58),(1.28,55.31,5.62),.31,source='school',tier=2,focus='两侧浅黄色面砖围着中间的白色外廊。')
    point('flag','升旗台','花坛旁',(2.55,42.85,1.58),(.23,49.86,2.16),.19,source='school',tier=2,focus='从花坛和旗杆间，近看蓝色墙裙与廊柱。')
    point('flowers','花坛','西侧花池',(-5.08,47.16,1.58),(-6.26,49.74,.61),.53,fov=78,source='model',focus='俯看教学楼门前的花池和砖沿。')
    point('west','西翼画墙','教学楼西侧',(-7.92,50.01,1.58),(-12.61,51.63,2.02),.85,fov=82,source='school',focus='校舍西翼的墙面画和浅黄色面砖。')
    point('football','足球场','中圈',(-26.79,17.65,1.598),(-48.,21.26,4.05),.52,source='sport',tier=2,focus='白色球门前有细网，近处能看到草坪的分色与边线。')
    point('goal','球门前','西侧端线',(-40.14,18.38,1.466),(-14.,17.16,1.68),.16,source='sport',focus='顺着球场长边，望向围网和柳树。')
    point('sideline','西翼楼前','球场边线',(-27.3,38.29,1.59),(-17.11,50.54,3.53),.20,source='school',focus='教学楼前的长凳与树池散落在西翼窗下。')
    point('basketball','篮球场','罚球线旁',(17.76,9.01,1.598),(18,5.575,2.53),1.24,source='sport',tier=2,focus='抬头看篮圈和球网，向东可见球场边的乒乓球台。')
    point('court','东翼楼前','篮球场北侧',(18.64,33.46,1.59),(16.11,49.34,3.15),.24,source='school',focus='从树池外侧看教学楼东翼的两排窗。')
    point('pingpong','乒乓球区','球台之间',(33.56,4.51,1.598),(33.53,5.95,.85),.63,'clear',source='sport',tier=2,focus='球台之间可见白线、球拍和细密的网带。')
    point('reception','门房','窗内',(4.48,3.48,1.682),(5.59,1.35,1.17),1.19,source='model',focus='桌边的水壶和登记簿后面，是临街的几扇窗。')
    point('store','体育器材室','收纳架旁',(-44.258,39.44,1.675),(-42.92,39.938,1.157),1.97,source='model',focus='小屋里布置了球类与体育课用品。')
    point('sky','校园上空','俯瞰西苑',(-6.45,6.90,37.12),(-3.08,37.96,1.62),.13,fov=92,source='sky',tier=2,focus='从上空看球场、小路和围合成凹形的教学楼。')

def galleries(point):
    for floor,z in ((1,1.937),(2,5.59)):
        nm='一层' if floor==1 else '二层'
        for sector,x in [('w',-30.4),('ww',-21.25),('sw',-13.76),('cw',-7.89),('mid',-1.53 if floor==1 else 1.578),('ce',7.84),('se',13.76),('ee',21.3),('e',30.47)]:
            if floor==2 and sector in ('sw','se'):x=15.60*(1 if x>0 else -1)
            p=(x,56.60,z)
            if sector=='mid':
                name='中央外廊'
                look=(.75,46.146,5.85) if floor==2 else (-.10,43.8,1.38)
                title='中庭入口' if floor==1 else '栏杆旁'
                focus='透过白色廊柱，可以看到两片球场之间的柳荫道。'
                ev=.78 if floor==1 else .72
            elif sector in ('se','sw'):
                name=('东' if x>0 else '西')+'楼梯口'
                title='楼梯与走廊交汇处'
                look=((13.90 if floor==1 else 15.47)*(1 if x>0 else -1),50.95,z+(.64 if floor==1 else -1.73))
                focus='栏杆把两段楼梯分开，转角处的窗户给台阶采光。'
                ev=1.23
            elif sector in ('ww','ee','cw','ce'):
                side='东' if x>0 else '西'
                wing=abs(x)>18
                name=side+('翼连廊' if wing else '侧外廊')
                title='专用教室门前' if wing else '教室窗前'
                look=(x+(-6.2 if x>0 else 6.2),55.82 if wing else 57.63,z-.11)
                if floor==1 and sector=='ee':
                    look=(16.92,55.78,1.49)
                    title='饮水处'
                if floor==1 and sector=='cw':look=(16.7,56.47,1.98)
                focus='沿着窗框和门牌看向楼梯口。' if wing else '从教室外的走廊望向中庭。'
                if floor==1 and sector=='ee':focus='饮水机靠走廊一侧摆放，点自由行走可到机器前接水。'
                ev=1.12
            else:
                name=('东' if x>0 else '西')+'走廊'
                look=(-x*.4,56.84,z-.049)
                title='连廊尽头'
                focus='沿走廊回望，门框、窗扇和壁上的展板次第排开。'
                ev=1.56 if x>0 else 1.39
            key='hall' if floor==2 and sector=='mid' else 'h'+str(floor)+sector
            point(key,name,title,p,look,ev,floor=floor,source='school' if sector=='mid' else 'model',focus=focus)
    for sign,side in [(-1,'西'),(1,'东')]:
        point('stair'+('w' if sign<0 else 'e'),side+'楼梯','半层平台',(sign*14.70,49.29,3.756),
              (sign*15.36,54.75,4.23),1.20,floor=1,source='model',focus='扶手沿两段反向的台阶连接上下两层。')

def routes(link,nodes,rooms,world):
    def pair(a,b,lo=-16,hi=None):
        link(a,b,drop=lo)
        link(b,a,drop=lo if hi is None else hi)
    pair('gate','path',-12)
    pair('path','willow',-11)
    # Follow the central avenue before turning west into the forecourt.
    link('willow','yard',via=(-.92,34.69,0.),drop=-13)
    link('yard','willow',drop=-14)
    pair('yard','flag',-15)
    pair('flag','h1mid',-13)
    pair('flag','flowers',-13)
    pair('yard','flowers',-12)
    pair('flowers','west',-14)
    pair('west','h1cw',-13)
    pair('west','flag',-16,-23)
    pair('west','sideline',-13)
    booth=(3.96,3.36,1.28)
    link('path','reception',via=booth)
    link('reception','path',via=booth,label='走出门房')
    pair('path','basketball',-12)
    pair('willow','football',-11)
    pair('willow','basketball',-13)
    pair('football','goal',-15)
    pair('football','sideline',-10)
    door=(-45.12,39.42,1.24)
    link('goal','store',via=door)
    link('sideline','store',via=door)
    link('store','sideline',via=door,label='走出器材室')
    pair('yard','sideline',-12)
    pair('yard','court',-12)
    pair('basketball','pingpong',-14)
    pair('basketball','court',-11)
    pair('court','pingpong',-10)
    link('sky','yard')
    link('sky','gate')
    link('sky','football')
    link('sky','basketball')
    link('sky','hall')
    link('yard','sky',via=(0,53.,34.),label='俯瞰校园',drop=28)
    link('hall','yard',label='教学楼前',drop=-15)
    gallery={}
    for lev in (1,2):
        ids=['h'+str(lev)+key if not (lev==2 and key=='mid') else 'hall' for key in ('w','ww','sw','cw','mid','ce','se','ee','e')]
        gallery[lev]=ids
        for a,b in zip(ids,ids[1:]):pair(a,b,-16)
    for side,sg in [('w',-1),('e',1)]:
        tag='stair'+side
        for lev in (1,2):
            loc='h'+str(lev)+'s'+side
            down=lev==1
            x=(13.74 if down else 15.66)*sg
            link(loc,tag,via=(x,53.13,2.05 if down else 4.3),label=('上楼' if down else '下楼')+' · 半层',drop=-7 if down else -19)
            link(tag,loc,via=(x,51.38,3.756),label='一层走廊' if down else '二层走廊',drop=-22 if down else 8)
    for room,r in rooms.items():
        lev=r['floor']
        candidates=gallery[lev]
        entries=[world(r,(r['w'],y,1.19)) for y,w in r['doors']]
        primary='r'+room; alt=primary+'b'
        destinations=[primary]+([alt] if alt in nodes else [])
        used=set()
        for i,target in enumerate(entries):
            nearest=min(candidates,key=lambda id:abs(nodes[id]['p'][0]-target[0]))
            key=f'{room}-{i+1}'
            first=destinations[min(i,len(destinations)-1)]
            label=nodes[first]['label'] if r['kind']!='wc' else '洗手间 '+room
            if nearest in used:label+=' · 另一扇门'
            used.add(nearest)
            link(nearest,first,via=target,label=label,door=key)
            for id in destinations:
                text='回到走廊' if len(entries)==1 else ('后门' if i==0 else '前门')+' · 走廊'
                if r['south'] and len(entries)>1:text=('东门' if i==0 else '西门')+' · 走廊'
                link(id,nearest,via=target,label=text,door=key)
        if alt in nodes:
            for a,b in [(primary,alt),(alt,primary)]:
                link(a,b,label=nodes[b]['title'],drop=-18)
    seen={'gate'}
    for j in nodes:
        seen.update(l['id'] for v in list(seen) for l in nodes[v]['links'])
    assert not nodes.keys()-seen, nodes.keys()-seen
