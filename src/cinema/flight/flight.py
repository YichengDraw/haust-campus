"""Camera choreography for the Xiyuan school short. Standard Python, metres, +Z up."""
import argparse
import json
import math
from pathlib import Path
from dataclasses import dataclass

FPS=24
BASE=Path(__file__).resolve().parent
ZERO=(0.,0.,0.)
LIGHT={'overcast':'阴天晨光','morning':'清晨','day':'白昼','clear':'晴朗午后','gold':'傍晚斜阳','sunset':'日落'}

NOTES={
    'gate':'正面缓推。开场标题可落在下沿路面，切到树荫前淡出。',
    'walk':'沿中轴推进，保留柳枝、球网与远处旗杆的纵深。',
    'ball':'低位绕球，焦点向后移，接篮圈的弧线。',
    'basket':'从篮板侧下方升到篮圈高度。',
    'school':'升高并向东滑行，交代两翼和主路。',
    'front':'回落到视线高度，在柳枝下向前庭推进。',
    'petal':'绕过花坛前沿，焦点落在红色月季。',
    'gallery':'借花卉题材衔接，斜向靠近画廊。',
    'hall':'沿横廊东行，利用外廊柱间的明暗变化。',
    'class':'向讲台方向靠近，保留桌椅、板书和窗光。',
    'book':'沿课桌轻移，书页上的叶脉与前段树荫呼应。',
    'rest':'慢推两排午休床之间的通道。',
    'stairs':'沿第一跑台阶上行，以平台窗户收尾。',
    'landing':'在平台转向后切入，向二层走廊推进。',
    'lab':'穿过实验台之间的过道，交代前排器材。',
    'scope':'小幅环绕物镜，背景虚化。',
    'art':'从课桌间靠近画架，保持黑板与静物同框。',
    'music':'以木地板和窗帘引向钢琴。',
    'piano':'平行琴键短距离滑行。',
    'window':'向窗边靠近，借窗框看向球场。',
    'balcony':'沿二层外廊斜向靠近栏板，露出庭院和林荫路。',
    'gold':'升高后拉远，保留两座球场、教学楼和主路。'
}

@dataclass(frozen=True)
class Shot:
    tag: str
    title: str
    secs: float
    sky: str
    lens: float
    ev: float
    start: tuple
    end: tuple
    target0: tuple
    target1: tuple
    bow: tuple=ZERO
    turn: tuple=ZERO
    aperture: float=0
    subject: tuple=None
    distance: tuple=None
    ease: tuple=(.55,.62)

def shots():
    return [
    Shot('gate','校门 · 林荫下的校名',5.75,'overcast',29,1.56,
         (-.12,-10.14,1.42),(.075,-7.39,1.57),(-.03,15.,1.96),(.012,20.,1.78),
         bow=(-.046,.07,.041),ease=(.13,.5)),
    Shot('walk','主路 · 柳下向北',5.5,'morning',31,.97,
         (-.64,4.92,1.40),(-.32,12.63,1.64),(.28,43.,2.31),(.15,50.75,2.97),
         bow=(.135,.03,-.035),ease=(.79,.84)),
    Shot('ball','足球场 · 从草尖看教学楼',3.75,'morning',33,.31,
         (-26.54,16.18,.216),(-25.75,16.04,.362),(-25.24,17.91,.283),(-25.25,18.06,.402),
         bow=(-.071,-.069,-.018),aperture=6.3,distance=(1.84,4.25)),
    Shot('basket','篮球场 · 掠过篮圈',3.75,'morning',31,.28,
         (15.58,27.78,1.98),(16.67,27.40,3.16),(18.,30.39,3.18),(18.04,30.25,3.29),
         bow=(.055,-.103,.046),turn=(.035,0,.043),aperture=7.1,subject=(18.,30.42,3.07)),
    Shot('school','操场上空 · 东西两翼',5.25,'morning',21,.27,
         (-12.38,-1.43,23.18),(-4.21,-.91,26.42),(-1.02,47.98,3.98),(-1.05,48.54,2.51),
         bow=(.21,.23,.46),turn=(.16,.33,-.14)),
    Shot('front','前庭 · 廊柱与旗杆',4.5,'day',24,.41,
         (-.13,24.04,1.43),(.13,29.76,1.67),(.01,54.64,5.34),(.09,54.90,6.53),
         bow=(-.07,.10,.02)),
    Shot('petal','花坛 · 月季',3.5,'day',42,.32,
         (-6.18,47.92,.698),(-5.692,47.986,.778),(-5.67,49.21,.741),(-5.46,49.20,.783),
         bow=(0,-.042,-.004),aperture=4.5,subject=(-5.60,49.12,.77)),
    Shot('gallery','画廊 · 看向西墙',3.5,'day',31,.54,
         (-5.27,53.22,1.572),(-6.87,52.51,1.63),(-12.6,52.10,1.875),(-12.61,51.58,1.955),
         bow=(-.051,-.045,.015)),
    Shot('hall','一层 · 穿过横廊',4.25,'day',25,1.02,
         (-10.45,56.44,1.785),(-5.52,56.82,1.92),(11.26,56.94,1.76),(13.78,57.60,2.05),
         bow=(.05,.032,.055),ease=(.82,.66)),
    Shot('class','教室 · 窗影与黑板',4.5,'day',22,1.42,
         (-11.53,59.08,1.782),(-10.06,59.85,1.966),(-5.12,62.36,1.507),(-4.84,62.16,1.68),
         bow=(-.036,.047,.032)),
    Shot('book','课桌 · 摊开的课本',3.5,'day',37,1.34,
         (-7.68,60.25,1.361),(-7.65,60.479,1.348),(-7.316,60.438,.958),(-7.314,60.474,.957),
         bow=(-.018,-.005,.016),aperture=8,subject=(-7.31,60.432,.956)),
    Shot('rest','午休室 · 窗边的床铺',3.75,'day',23,1.39,
         (-35.55,62.86,1.761),(-34.42,62.35,1.825),(-30.02,61.86,1.447),(-30.12,61.23,1.48),
         bow=(.019,.071,.026)),
    Shot('stairs','东楼梯 · 迎光上行',4.5,'day',21,1.29,
         (13.88,54.996,1.786),(13.72,51.525,3.461),(13.72,50.76,2.624),(14.32,48.39,3.534),
         bow=(-.065,.011,-.051),turn=(-.17,0,.11),ease=(.59,.71)),
    Shot('landing','转过平台 · 二层',3.75,'day',22,1.22,
         (15.68,51.69,3.986),(15.51,54.86,5.373),(15.43,55.87,4.874),(14.67,58.,5.461),
         bow=(.04,-.021,.076),turn=(.13,0,.06)),
    Shot('lab','科学实验室 · 并排的实验台',4.,'clear',24,1.32,
         (-30.91,49.103,5.45),(-32.13,50.14,5.61),(-36.23,51.86,5.057),(-36.71,52.23,5.09),
         bow=(.06,.059,.038)),
    Shot('scope','实验台 · 显微镜',3.25,'clear',51,1.13,
         (-29.36,50.711,5.077),(-29.31,50.424,5.096),(-29.93,50.252,4.929),(-29.942,50.29,4.959),
         bow=(.038,0,.012),aperture=5.6,subject=(-29.93,50.25,4.944)),
    Shot('art','美术室 · 画架和水彩',4.25,'clear',24,1.38,
         (30.795,59.464,5.37),(32.30,60.03,5.45),(35.68,62.58,5.12),(36.17,62.33,5.15),
         bow=(-.09,.113,.044)),
    Shot('music','音乐室 · 镜面和琴凳',4.25,'gold',23,1.18,
         (26.94,50.38,5.357),(28.73,50.74,5.49),(36.66,51.28,5.256),(36.74,50.53,5.14),
         bow=(-.031,.08,.015),turn=(0,.09,.024)),
    Shot('piano','钢琴 · 黑白琴键',4.,'gold',54,1.13,
         (36.644,49.495,4.938),(36.658,49.007,4.999),(37.053,49.19,4.774),(37.051,48.757,4.792),
         bow=(-.039,.008,.023),aperture=5.6),
    Shot('window','向南 · 从音乐室看出去',3.75,'gold',30,.72,
         (26.71,49.804,5.481),(26.76,48.31,5.628),(25.61,32.5,1.85),(24.48,33.17,1.76),
         bow=(.027,.005,.031)),
    Shot('balcony','二层外廊 · 俯看柳荫路',4.75,'gold',25,.51,
         (5.33,56.937,5.48),(4.041,55.714,5.754),(1.87,30.76,3.23),(.33,29.57,3.39),
         bow=(.017,-.04,.048)),
    Shot('gold','日落 · 两座球场与庭院',7.,'sunset',22,.18,
         (21.69,-1.05,30.4),(4.78,-20.72,59.74),(-.45,44.4,5.13),(-1.82,30.77,.7),
         bow=(.76,.57,.917),turn=(.08,-.21,-.36),ease=(.64,.12)),
]

def arc(a,b,c,t):
    return [round(x+(y-x)*t+4*t*(1.-t)*z,7) for x,y,z in zip(a,b,c)]

def pose(s,u):
    # Cubic progress preserves motion over cuts. Each arc has its own tangent.
    a,b=s.ease
    t=u*(a+u*(3-2*a-b+u*(a+b-2)))
    p=arc(s.start,s.end,s.bow,t)
    look=arc(s.target0,s.target1,s.turn,t)
    d=dict(p=p,look=look,lens=s.lens,ev=s.ev,sky=s.sky,aspect=2.)
    if s.aperture:
        focus=math.dist(p,s.subject or look)
        if s.distance:
            f0,f1=s.distance
            # A focus pull is near linear in dioptres rather than metres.
            q=max(0.,min(1.,(u-.17)/.73));q=q*q*(3-2*q)
            focus=1./((1.-q)/f0+q/f1)
        d.update(aperture=s.aperture,focus=round(focus,7))
    return d

def render_list():
    full=[];marks=[];samples=[]
    for k,s in enumerate(shots(),1):
        count=round(s.secs*FPS)
        ident=f'{k:02d}_{s.tag}'
        first=len(full)+1
        for i in range(count):
            n=first+i
            info=dict(id=f'{n:06d}',frame=n,shot=ident,secs=round((n-1)/FPS,7),local=round(i/FPS,7))
            info.update(pose(s,i/(count-1)))
            full.append(info)
            if i in (0,count//2,count-1):samples.append(info)
        marks.append(dict(shot=ident,title=s.title,start=first,end=len(full),seconds=s.secs,
                          in_time=(first-1)/FPS,out_time=len(full)/FPS,sky=s.sky,lens=s.lens,
                          ev=s.ev,aperture=s.aperture or None,note=NOTES[s.tag]))
    return full,marks,samples

def export(dest):
    dest.mkdir(exist_ok=True,parents=True)
    full,marks,samples=render_list()
    for name,data in [('film',full),('shots',marks),('samples',samples),('centres',samples[1::3])]:
        (dest/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
    lines=['# 从校门到晚霞','','全片按 24 帧每秒、2∶1 画幅设计。每行对应一个连续镜头，帧号含首尾。时间从零开始，出点就是下一镜的入点。所有机位均为三维校园模型内的创作视角。','',
           '| 镜号 | 场景 | 帧号 | 入点至出点（秒） | 光线 | 焦距 | 画面与切点 |',
           '|---|---|---:|---:|---|---:|---|']
    for i,m in enumerate(marks,1):
        lines.append(f"| {i:02d} | {m['title']} | {m['start']}–{m['end']} | {m['in_time']:.2f}–{m['out_time']:.2f} | {LIGHT[m['sky']]} | {m['lens']} mm | {m['note']} |")
    (dest/'shots.md').write_text('\n'.join(lines)+'\n', encoding='utf8')
    print(f'{len(marks)} cuts | {len(full)} frames | {len(full)/FPS}s')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=BASE)
    export(ap.parse_args().out)
