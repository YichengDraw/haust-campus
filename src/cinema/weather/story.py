"""Eight takes on a fixed 24 fps clock. Coordinates are metres, Z up."""
from pathlib import Path
from dataclasses import dataclass
from math import sin,pi
import json

@dataclass
class Take:
    key:str
    weather:str
    name:str
    frames:int
    lens:float
    ev:float
    start:tuple
    end:tuple
    gaze:tuple
    to:tuple
    bow:tuple=(0.,0.,0.)
    aperture:float=7.1
    focus:tuple=(7.,9.)
    indoor:bool=False

def reel():
    window=(26.568,48.795,5.522)
    view=(24.47,32.49,1.894)
    return [
      Take('gate','fog','雾晨 · 校门',96,28.,.655,
        (-.217,-9.57,1.47),(.118,-7.34,1.397),(.12,15.5,1.985),(.04,18.,1.80),
        (.025,.06,.031),focus=(10.,8.2)),
      Take('willow','rain','骤雨 · 柳荫道',108,31.,.44,
        (-.824,7.285,.655),(-.423,10.08,.82),(.251,40.,2.5),(.324,43.,2.41),
        (.055,.02,-.04),focus=(6.4,9.4)),
      Take('impact','rain','雨点 · 球场地面',72,41.,.36,
        (19.91,22.24,.148),(19.72,22.54,.174),(18.16,28.51,-.037),(18.16,28.51,.076),
        (.012,-.004,.008),aperture=6.3,focus=(1.07,1.88)),
      Take('court','rain','雨幕 · 篮架',84,31.,.32,
        (22.95,13.72,.344),(21.23,14.96,.902),(17.42,39.26,2.23),(17.63,38.83,3.27),
        (-.059,.032,-.07),focus=(7.5,16.9)),
      Take('rack','rain','窗外 · 从水滴到操场',96,35.,.49,
        (26.666,48.885,5.558),window,(24.99,32.51,2.08),view,
        (.012,-.006,.004),aperture=4.7,focus=(1.21,12.),indoor=True),
      Take('glass','snow','初雪 · 同一扇窗',78,35.,.312,
        window,(26.47,48.656,5.59),view,(24.1,32.51,2.338),
        (-.008,.005,-.012),aperture=4.7,focus=(12.,9.),indoor=True),
      Take('powder','snow','雪霁 · 垂枝与庭院',102,32.,.28,
        (-.74,7.99,.50),(-.227,11.31,1.15),(.26,36.,1.817),(.31,43.,3.59),
        (.023,.064,-.087),focus=(6.,12.)),
      Take('aerial','snow','落雪 · 教学楼与操场',132,21.,.033,
        (-13.5,8.5,22.5),(-2.55,-8.77,35.04),(.44,43.1,3.34),(.26,39.1,4.22),
        (-.47,-.66,.59),aperture=0.,focus=(45.,53.))
    ]

def ease(u):
    return u*u*(3.-2.*u)

def mix(a,b,t,bow=(0.,0.,0.)):
    return [round(x+(y-x)*t+4*t*(1-t)*d,7) for x,y,d in zip(a,b,bow)]

def frames():
    result=[]
    for num,s in enumerate(reel(),1):
        for i in range(s.frames):
            frame=len(result)+1
            u=i/(s.frames-1)
            v=.62*u+.38*ease(u)
            f=v
            if s.key=='rack':
                f=ease(min(1.,max(0.,(u-.27)/.57)))
            focus=1./((1-f)/s.focus[0]+f/s.focus[1])
            result.append(dict(id=f'{frame:06}',frame=frame,secs=(frame-1)/24.,local=i/24.,
                shot=f'{num:02d}_{s.key}',case=s.key,name=s.name,weather=s.weather,indoor=s.indoor,
                origin=mix(s.start,s.end,.5),p=mix(s.start,s.end,v,s.bow),look=mix(s.gaze,s.to,v),
                lens=s.lens,ev=s.ev,aperture=s.aperture,focus=round(focus,6),sky='overcast'))
    return result

def save(folder):
    folder=Path(folder)
    seq=frames()
    tab=[]
    checks=[]
    for s in reel():
        clip=[f for f in seq if f['case']==s.key]
        a=clip[0]['frame']
        b=clip[-1]['frame']
        tab.append(dict(shot=clip[0]['shot'],name=s.name,weather=s.weather,indoor=s.indoor,
                        start_frame=a,end_frame=b,start=(a-1)/24.,duration=s.frames/24.,end=b/24.))
        checks.extend([a,a+s.frames//2,b])
    assert len(seq)==768 and seq[455]['p']==seq[456]['p'] and seq[455]['look']==seq[456]['look']
    for k,v in [('film',seq),('shots',tab),('checks',checks)]:
        (folder/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2 if k!='film' else None))
    table=['# 气象镜头','', '3840 × 1920，24 帧每秒。帧号从 1 开始，首尾均包含。每个镜头的结束时间等于下一个镜头的开始时间。','',
           '| 镜头 | 帧号 | 时间（秒） | 天气 | 场景 |','|--|--:|--:|--|--|']
    for t in tab:
        table.append('| {shot} | {start_frame}–{end_frame} | {start:.2f}–{end:.2f} | {weather} | {name} |'.format(**t))
    (folder/'shots.md').write_text('\n'.join(table)+'\n')
if __name__=='__main__':save(Path(__file__).resolve().parent)
