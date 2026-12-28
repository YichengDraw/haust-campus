"""Spatial nonmusical ambience for the school film. No audio input files."""
import math, json, time
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
sr=48000
rng=np.random.default_rng(12262617)
U=rng.uniform
pi=np.pi
edl=json.loads(Path('edit.json').read_text())
shots={row['id']:row for row in edl}
at=lambda k:shots[k]['t0']
through=lambda k:shots[k]['t1']
length=through('return')
size=round(sr*length)
assert length==170.5 and sum(i['frames'] for i in edl)==4092
mix=np.zeros((2,size),np.float32)
sends={k:np.zeros(size,np.float32) for k in ['yard','room','steps']}
def db(x):return 10**(x*.05)
def count(d):return round(d*sr)
def timebase(n):return np.arange(n,dtype=np.float32)/sr
def curve(t,nodes):
    ts,vals=zip(*nodes)
    return np.interp(t,ts,vals).astype('f')
def ease(x):
    y=np.clip(x,0,1)
    return y*y*(3.-2.*y)
def fade(x,a=.02,r=.02):
    a=min(len(x),int(a*sr));r=min(len(x),int(r*sr))
    if a:x[:a]*=ease(np.linspace(0,1,a,dtype='f'))
    if r:x[-r:]*=ease(np.linspace(1,0,r,dtype='f'))
    return x
def air(n,rate):
    cnt=math.ceil(n/sr*rate)+2
    # Interpolated low-rate turbulence.
    v=np.clip(rng.standard_normal(cnt),-2.7,2.7)
    return np.interp(np.arange(n,dtype='f'),np.linspace(0,n,cnt),v).astype('f')
def norm(x):
    x=x.astype(np.float32,copy=False)
    return x/max(1.e-10,np.sqrt(np.mean(x*x)))
def filt(x,lo,hi,poles=2):
    if lo:
        sos=signal.butter(poles,[lo,hi],btype='bandpass',fs=sr,output='sos')
    else:sos=signal.butter(poles,hi,btype='lowpass',fs=sr,output='sos')
    return signal.sosfilt(sos,x).astype('f')
def noise(n,lo,hi,poles=2):
    return norm(filt(rng.standard_normal(n,dtype=np.float32),lo,hi,poles))
def put(bus,i,x):
    a=max(0,-i);b=min(len(x),size-i)
    if a<b:bus[i+a:i+b]+=x[a:b]
def place(sec,x,lev,pan=0,send='yard',room=.23):
    # Head-shadow shelving and up to 0.61 ms interaural delay.
    i=count(sec);x=(x*db(lev)).astype('f')
    if send is not None:put(sends[send],i,x*room)
    p=np.clip(pan,-.98,.98)
    low=filt(x,0,1650)
    bright=x-low
    for ear,sg in ((0,-1),(1,1)):
        side=np.maximum(-sg*p,0)
        v=(x-.30*side*bright)*np.sqrt(1+sg*.67*p)
        if np.isscalar(p):put(mix[ear],i+round(side*.00061*sr),v)
        else:
            q=np.arange(len(v))
            put(mix[ear],i,np.interp(q-side*.00061*sr,q,v))
def strike(sec,lev,p,metal=0,scale=1.,room='yard',send=.32):
    # Short attack plus several inharmonic, damped modes with contact-dependent radiation.
    d=.112+.181*metal
    n=count(d);t=timebase(n)
    x=.88*noise(n,180,2500+metal*5300)*np.exp(-t/(.0042+.002*metal))
    x+=.28*noise(n,95,780)*np.exp(-t/.013)
    f=np.array([183,410,762,1365,2190,3063])*(1+.47*metal)*scale
    for j,m in enumerate(f):
        tau=(.021+metal*.042)/(1+j*.19)*U(.83,1.12)
        x+=U(.12,.36)*np.exp(-t/tau)*np.sin(2*pi*m*t*U(.984,1.016)+U(0,6))
    place(sec,fade(x,.00035,.016),lev,p,room,send)
def report(label):print(label,round(time.monotonic()-started,2),'s',flush=True)
started=time.monotonic()
# Continuity across cuts. Each value controls the outside bleed, the room tone and blade airflow.
# Times derive directly from the edit decision list. Adjacent scenes share pre-lap and release.
profiles={
 'lodging':(.19,.78,0),'football':(.96,.04,0),'basket':(.82,.04,0),
 'axis':(.98,.04,0),'exterior':(.84,.05,0),'rose':(.77,.04,0),
 'passage':(.62,.21,0),'hall':(.58,.31,0),'entry':(.47,.52,.35),
 'lesson':(.18,.86,.97),'desk':(.12,.87,.81),'library':(.115,.73,.62),
 'meal':(.12,.85,.68),'nap':(.075,.48,0),'stairs':(.23,.68,0),
 'landing':(.39,.55,0),'office':(.105,.92,.28),'computer':(.075,.94,.59),
 'screen':(.053,.84,.4),'lab':(.13,.86,.64),'scope':(.093,.65,.43),
 'basin':(.05,.45,.33),'art':(.127,.63,.54),'wash':(.041,.46,.00),
 'fill':(.22,.38,0),'pour':(.11,.34,.18),'weather':(.28,.18,0),
 'music':(.09,.58,.38),'keys':(.085,.57,.29),'light':(.23,.64,.46),
 'balcony':(.76,.18,0),'return':(.83,.05,0)}
def make_tracks():
    key=[(0.,.92,.01,0),(8.,.78,.03,0),(16.,.91,.05,0),(23.,.97,.03,0),(28.,.86,.04,0)]
    for row in edl[1:]:
        a=row['t0']
        width=.44 if row['id'] in ('entry','weather','balcony','return') else .24
        key.extend([(a-width,*key[-1][1:]),(a+width,*profiles[row['id']])])
        if row['id']=='entry':key.extend([(a+1.4,.42,.60,.48),(a+3.34,.19,.84,.94)])
    t=timebase(size)
    return [curve(t,[(v[0],v[j])for v in key])for j in (1,2,3)]
outside,indoors,fan=make_tracks()
def bed():
    # Common low frequencies establish a coherent field. The canopy and air vents
    # decorrelate at higher frequencies. Finite coherence is important on headphones.
    for lo,hi,lev,width,kind in [(41,124,-40,.28,0),(105,325,-43,.55,0),
        (220,805,-47,.71,0),(570,1880,-52.6,.84,0),(1700,4500,-59,.91,0),
        (3700,8200,-65.3,.95,0),(55,224,-48,.38,1),(187,616,-50,.71,1),
        (466,1630,-56.7,.86,1),(1200,4640,-65,.91,1)]:
        shared=noise(size,lo,hi)*math.sqrt(1-width**2)
        drive=(outside if not kind else indoors)*(1+.10*air(size,.63)+.047*air(size,2.2))
        for ch in range(2):
            side=noise(size,lo,hi)*width
            v=(side+shared)*db(lev)*drive
            mix[ch]+=v*(1+.09*air(size,1.21))
    report('air')
def traffic(t0,distance,speed,pan,lev,engine):
    # A pass-by uses the radial speed for the Doppler shift and
    # a steeper distance falloff for tread hiss than for engine radiation.
    duration=min(13.,6.6*distance/speed)
    n=count(duration);t=timebase(n)-duration/2
    sec=t0-duration*.5
    range_m=np.hypot(distance,t*speed)
    distance_gain=(distance/range_m)**1.35
    direction=t*speed/range_m*pan
    dv=speed**2*t/range_m
    rpm=engine*(1+.018*air(n,1.6)+.0012*air(n,45)+.018*t)
    ph=np.cumsum((rpm*(343/(343+dv)))*(2*pi/sr),dtype='d')
    x=np.zeros(n,'f')
    for j,amp in ((1,.31),(2,.39),(2.5,.095),(3,.13),(4,.082),(5,.053)):
        x+=amp*np.sin(j*ph+U(0,6))*(1+.1*air(n,4))
    x+=.66*noise(n,65,257)+.45*noise(n,250,710)
    x+=distance_gain*(.38*noise(n,470,1380)+.18*noise(n,1290,3220))
    windscreen=outside[np.clip(count(sec)+np.arange(n),0,size-1)]
    place(sec,fade(x*distance_gain*windscreen,.9,1.1),lev,direction,'yard',.33)
def street():
    for event in [(3.14,42,10,-.60,-39,48),(9.09,31,11,.81,-38.8,54),
                  (15.7,18.8,8.7,-.81,-37.2,58),(24.35,16.2,9.4,.78,-41.5,69),
                  (31.4,29.,7,-.48,-44,40),(46.02,48.,9.7,.61,-44.4,43),
                  (60.87,43.,8.4,.71,-44.7,65),(160.3,57.,9.5,-.74,-45,52),
                  (166.7,49.,8.6,.68,-41.8,47)]:
        traffic(*event)
    # A passing bicycle freewheel, from the service lane behind the gate.
    phase=0.;t=12.24
    while t<14.4:
        v=(t-12.24)/2.16
        strike(t,-56+5*math.sin(pi*v),.77-1.45*v,.63,1.34,send=.31)
        t+=U(.94,1.05)*(.031+v*.023)
    report('street')
def leaves(start,duration,level,p,width):
    # A gust first flexes the larger branches, then a cloud of tiny contacts follows.
    n=count(duration);t=timebase(n)
    env=fade(np.maximum(0,1+.31*air(n,1.05)+.15*air(n,4.6)),min(.75,duration*.4),min(1.1,duration*.42))
    x=.55*noise(n,270,790)+.52*noise(n,720,1920)+.25*noise(n,1700,3760)
    x*=env*(1+.093*air(n,14.5))
    place(start,x,level,p,'yard',.19)
    for edge in [-1,1]:
        motion=np.zeros(n,'f')
        for k in range(int(duration*U(56,103))):
            a=rng.integers(0,n-1600)
            length=int(U(160,1560))
            u=timebase(length)
            motion[a:a+length]+=U(.17,.97)*np.exp(-u/U(.004,.014))*np.sin(np.pi*u*sr/length)**1.3
        x=(.67*noise(n,2300,5300)+.36*noise(n,5300,10200))*motion*env
        place(start,x,level-8.5,p+edge*width,'yard',.12)
def foliage():
    for event in [
        (7.4,6.8,-47,.15,.55),(11.6,6.2,-43,-.3,.42),
        (15.9,5.98,-42.4,.58,.34),(17.7,5.2,-46.1,-.44,.45),
        (22.14,5.3,-43.3,-.31,.49),(24.2,5.65,-40.6,.52,.28),
        (27.02,5.74,-40.4,-.64,.34),(29.12,3.97,-41.7,.39,.36),
        (36.28,5.27,-43,-.46,.39),(39.77,4.74,-44,.67,.27),(44.,6.5,-47,-.47,.42),
        (48.1,5.9,-43.1,.36,.41),(51.65,5.74,-40.4,-.5,.39),(55.97,4.93,-43,.62,.28),
        (60.14,5.33,-44.7,.49,.43),(63.37,4.74,-49,-.48,.42),
        (70.1,4.75,-56,-.75,.15),(88.8,4.3,-59,.45,.28),(94.5,5.2,-50,.37,.5),
        (130.,4.7,-54,.35,.46),(139.,7.6,-52,-.49,.4),(155.2,6.8,-47,-.57,.33),
        (159.,5.34,-43.9,.62,.3),(162.35,6.7,-44.1,-.36,.5)]:
        leaves(*event)
    report('leaves')
def bird(t0,lev,pan,frequency,calls,near):
    # Brief, irregular friction chirps. Frequency arcs and durations vary inside a call.
    t=t0
    for k in range(calls):
        d=U(.077,.137)*(1 if near else 1.45)
        n=count(d);u=timebase(n)/d
        left=U(.71,.92);top=U(1.12,1.25)
        climb=U(.16,.42);dive=U(.61,.83)
        pitch=curve(u,[(0,left),(climb,top),(dive,U(.77,1.06)),(1,U(.58,.89))])
        pitch=pitch*frequency*U(.955,1.05)*(1+.014*air(n,103)+.004*air(n,650))
        ph=np.cumsum(pitch*(2*pi/sr),dtype='d')
        env=(np.sin(u*pi)**U(.51,1.11))*(.87+.13*np.sin(ph*.013)+.077*air(n,67))
        rasp=noise(n,frequency*.65,frequency*1.53)
        x=(.95*np.sin(ph)+U(.08,.22)*np.sin(2*ph+.4)+.13*rasp)
        if k%3==1:x+=.15*np.sin(ph*1.047+U(0,6))
        env*=1-ease((u-.67)/.33)
        place(t,fade(filt(x*env,0,8600 if near else 4600),.006,.01),lev+U(-2.4,1.3),pan+U(-.034,.034),'yard',.41 if near else .72)
        t+=d+U(.074,.276)
def birds():
    for ts,lev,p,f,c,n in [
        (5.07,-47,-.44,3020,2,False),(10.14,-48,.56,2600,1,False),
        (14.31,-43.8,-.64,3370,3,True),(16.06,-46.7,.37,2690,2,False),
        (22.07,-45,.79,3490,1,True),(26.87,-40.4,-.58,2950,3,True),
        (28.65,-46.2,.62,3690,2,True),(31.32,-45.1,-.44,3070,2,True),
        (37.51,-46,.45,2860,3,False),(43.02,-43.6,-.63,3400,2,True),
        (50.23,-45,.60,3180,3,True),(54.24,-40.8,-.39,2610,2,True),
        (55.62,-45.9,.23,3480,1,True),(61.13,-43.5,.68,2860,3,False),
        (68.42,-50.2,-.48,2710,2,False),(81.05,-51,.53,2750,2,False),
        (90.09,-52.6,-.63,2310,2,False),(97.55,-47.1,.42,3070,2,False),
        (122.85,-53,.52,2600,2,False),(155.88,-50.5,-.65,2730,2,False),
        (160.72,-44.1,.48,2560,2,True),(163.07,-48.3,-.38,2910,1,False),
        (166.38,-47.1,.37,3060,2,False)]:
        bird(ts,lev,p,f,c,n)
    report('birds')
def gate():
    trace=np.array(json.loads(Path('gate.json').read_text()))
    clock=trace[:,0];fraction=trace[:,1]
    start=clock[np.argmax(fraction<fraction[0])]
    end=clock[len(clock)-np.argmax(fraction[::-1]>fraction[-1])-1]
    n=count(end-start);t=timebase(n)+start
    x=-4.4+fraction*5.95
    velocity=np.interp(t,clock,-np.gradient(x,clock)).astype('f')
    motion=velocity/velocity.max();load=motion**.5
    pan=np.interp(t,clock,(x-trace[:,2])/np.hypot(x-trace[:,2],trace[:,3]))
    ph=np.cumsum(2*pi/sr*(74+36*motion+air(n,5)*.71+air(n,28)*.23),dtype='d')
    motor=.32*np.sin(ph)+.19*np.sin(ph*2.04)+.10*np.sin(ph*3.91)+.036*np.sin(ph*7.9)
    motor+=.59*noise(n,52,232)+.30*noise(n,220,526)
    motor+=.12*np.sin(4.5*ph+.21*np.sin(ph*.038))+.069*np.sin(9*ph+.045*np.sin(ph*.08))
    place(start,fade(motor*load,.18,.25),-35.6,pan,'yard',.39)
    wheel=.48*noise(n,104,345)+.61*noise(n,395,1240)+.19*noise(n,1140,2900)
    rot=np.cumsum(velocity/(.073*sr),dtype="d")
    wheel*=load*(.87+.125*air(n,24)+.062*np.sin(rot)+.081*np.sin(rot*2.99))
    place(start,fade(wheel,.15,.33),-37.6,pan,'yard',.43)
    # Rattling at a few of the hinges each time a strut passes a guide-track fastener.
    for j in [5,9,12,14,16]:
        xx=-4.4+fraction*(5.95*j/16)
        for pos in np.arange(-4.28,1,.41):
            if not xx.min()<pos<xx.max():continue
            t=float(np.interp(pos,xx[::-1],clock[::-1]))
            strength=float(np.interp(t,clock,-np.gradient(xx,clock)))
            p=float(np.interp(t,clock,(xx-trace[:,2])/np.hypot(xx-trace[:,2],trace[:,3])))
            lev=-43+8*strength+U(-2.5,2.1)
            strike(t,lev,p,.32,U(.68,1.08),send=.5)
            strike(t+U(.009,.024),lev-4,p,.76,U(.82,1.31),send=.38)
    for t,amp in [(start+.045,-34.3),(start+.105,-46),(end-.13,-42),(end-.015,-32.7),(end+.049,-43),(end+.113,-48)]:
        p=float(np.interp(t,clock,(x-trace[:,2])/np.hypot(x-trace[:,2],trace[:,3])))
        strike(t,amp,p,.6,.88,send=.48)
    report('gate '+str((start,end)))
def fans():
    # The interior fans are three-bladed, 8.7 rad/s at the hub before the film speed adjustment.
    # Sum two imperfect blade-pass modulations, not an audio-rate oscillator.
    left=at('entry');right=at('balcony')+.30
    n=count(right-left);t=timebase(n)
    amp=fan[count(left):count(left)+n]
    for i,p in enumerate([-.39,.46]):
        hub=8.7*.827+(.23 if i==1 else -.177)
        phase=hub*t+.074*air(n,.45)+i*2.31
        gust=(1+.11*np.cos(3*phase)+.036*np.sin(phase)+.031*np.sin(6*phase-.13))
        gust*=.95+.076*air(n,1.23)
        airflow=noise(n,87,208)*.74+noise(n,180,477)*.54+noise(n,451,1410)*.27+noise(n,1250,2630)*.08
        x=airflow*gust+.107*np.sin(2*pi*99.89*t+phase*.22+i*2.75)
        place(left,fade(x*amp,.28,.35),-45.4,p,'room',.28)
    for name,level,base,pan in [('meal',-47.5,166,.45),('computer',-45.5,221,-.29),('screen',-48,181,.21),('lab',-49.6,146,-.34)]:
        t0=at(name)-.21;n=count(through(name)-t0+.22);t=timebase(n)
        angle=np.cumsum(2*pi/sr*(base+.44*air(n,.7)),dtype='d')
        x=noise(n,85,425)*.7+.46*noise(n,330,1150)+.20*noise(n,1070,2540)
        x+=.078*np.sin(angle)+.037*np.sin(angle*2)+.026*np.sin(angle*4)
        place(t0,fade(x*(1+.05*air(n,3.2)),.39,.44),level,pan,'room',.33)
    report('fans')
def paper(start,duration,level,pan):
    n=count(duration);t=timebase(n)/duration
    # Lifting the page is a dragging contact, the mid-air bow crackles, and
    # touchdown has a short asymmetric low-end transient.
    envelope=curve(t,[(0,.01),(.12,.49),(.23,.34),(.43,.84),(.56,.45),(.67,.72),(.88,.16),(1,.0)])
    envelope*=np.maximum(0,.95+.32*air(n,42)+.18*air(n,220))
    rush=.48*noise(n,170,550)+.56*noise(n,600,1550)+.41*noise(n,1530,3530)+.21*noise(n,3100,8400)
    place(start,fade(rush*envelope,.008,.024),level,pan+.44*(.52-t),'room',.26)
    for j in range(37):
        ti=U(.11,.84)
        m=count(U(.007,.034));u=timebase(m)
        snap=noise(m,1700,6500)*np.exp(-u/.0055)
        place(start+duration*ti,fade(snap,.00038,.0023),level+U(-13,-4),pan+.18-ti*.38,'room',.21)
    strike(start+duration*.794,level+.55,pan-.14,.0,.56,'room',.25)
    strike(start+duration*.876,level-6.2,pan-.19,.0,.74,'room',.24)
def distant_thump(t,p,amp):
    n=count(.48);u=timebase(n)
    x=noise(n,72,203)*np.exp(-u/.069)+.46*noise(n,330,788)*np.exp(-u/.028)
    x+=.74*np.sin(2*pi*(143+32*np.exp(-u/.039))*u)*np.exp(-u/.051)
    place(t,fade(x,.004,.05),amp,p,'yard',.74)
def details():
    # One remote basketball bounce, heard off-screen through the trees.
    for t,amp in [(37.13,-38.8),(37.77,-41.1),(38.24,-43.4),(38.60,-46.5)]:distant_thump(t,.66,amp)
    # Gatehouse kettle and furniture. No people or dialogue.
    for t,p,level,m,q in [(34.45,.18,-44.4,.66,1.37),(34.58,.12,-51.2,.45,1.04),
        (72.85,.29,-47,.00,.94),(72.97,.23,-51,.0,1.14),(81.88,-.26,-49,.06,.65),
        (83.57,.36,-46.3,.56,1.09),(83.64,.41,-50,.71,1.16),(84.55,.39,-53,.8,1.85),
        (100.99,.35,-50,.02,.84),(104.25,-.36,-51,.18,1.49),(104.33,-.36,-51.7,.1,1.28),
        (113.42,-.43,-49,.53,1.33),(116.18,.23,-48,.36,1.68),(116.25,.21,-53,.53,1.53),
        (124.37,.23,-52,.0,.8),(149.4,-.51,-51,.07,.61),(153.4,-.36,-53,.04,.53)]:
        strike(t,level,p,m,q,'room',.41)
    for t,level in [(57.74,-48.4),(58.16,-49.9),(58.65,-52.6),(92.55,-48.6),(93.18,-50.3),(96.93,-50.8)]:
        strike(t,level,-.48,.01,.53,'steps',1.13)
    paper(at('desk')+.87,.64,-36.8,-.1)
    paper(at('library')+1.36,.48,-43.2,.41)
    paper(at('office')+.64,.58,-45.8,-.34)
    # A few strokes across the graphite paper and the easel.
    for t in [73.34,73.61,73.84,74.06,123.10,123.27,123.41]:
        n=count(U(.047,.153));x=noise(n,1900,4600)*.82+noise(n,710,2050)*.45
        place(t,fade(x*(.71+.18*air(n,64)),.018,.035),U(-54,-49),-.34,'room',.17)
    # Quiet window curtain at the end of the music-room tracking shot.
    n=count(1.48)
    place(at('light')+.48,fade((noise(n,260,1660)*.8+noise(n,900,3220)*.22)*(.85+.2*air(n,7)),.6,.58),-47.5,-.59,'room',.31)
    report('details')
def reflections():
    # A handful of specific specular early returns, followed by band-limited
    # stochastic late fields; a different impulse response for each ear/space.
    for bus,rt,early,edge in [('yard',.69,[.031,.054,.078,.123,.159],3400),
                              ('room',.49,[.0067,.0126,.022,.031,.053],4900),
                              ('steps',1.18,[.0118,.027,.049,.094,.136],3500)]:
        x=sends.pop(bus)
        nz=np.where(np.abs(x)>.00000001)[0]
        beg,end=int(nz[0]),int(nz[-1])+1
        del nz
        n=count(rt*1.07);t=timebase(n)
        for channel in range(2):
            impulse=np.zeros(n,'f')
            for i,delta in enumerate(early):
                dt=delta+U(-.0007,.0007)
                impulse[count(dt)]=U(.68,1.16)*.60*math.exp(-4.4*delta/rt)*(-1 if (i+channel)%3==1 else 1)
            late=noise(n,82,edge)*np.exp(-6.91*t/rt)*ease((t-early[0])/early[1])
            impulse+=late/np.linalg.norm(late)*.67
            ir=filt(impulse,62,edge)
            ir/=np.linalg.norm(ir)
            decay=signal.oaconvolve(x[beg:end],ir,mode='full')
            put(mix[channel],beg,decay)
    report('reflections')
def render():
    bed();street();foliage();birds();gate();fans();details();reflections()
    for ch in range(2):
        mix[ch]=fade(filt(mix[ch],37,14700),1.27,2.53)
    wavfile.write('base.wav',sr,mix.T)
    report('base mix')
if __name__=='__main__':render()
