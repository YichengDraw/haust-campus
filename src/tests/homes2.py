"""Build generated material maps (--assets), or export the residential test views on Ubuntu."""
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT),str(ROOT/'exterior')]

def materials():
    from home_textures import noise,gauss,fade,tint,save,mix,R,OUT,image,Image,ImageDraw,normal
    from neighborhood import earthwork
    # The blue-green dust screen follows the draped ground, with staggered sheet
    # edges, drawn seams and tyre marks on the exposed soil at its eastern edge.
    w,h=1728,1080
    y,x=np.mgrid[:h,:w].astype('f')
    x=-90+143*x/w;y=163-91*y/h
    rise,track,dirt=earthwork(x,y)
    grain=gauss(w,h);mote=noise(w,h,166)
    organic=noise(w,h,16)+.41*noise(w,h,41)+.29*mote
    holes=fade(organic+grain*.14+dirt,1.09,1.68)
    holes=np.maximum(holes,1-fade(abs(track)+organic*.55,2.31,6.9))
    holes=np.maximum(holes,1-fade(np.minimum.reduce([x+90,53-x,y-72,163-y])+organic,1.76,4.2))
    u=(x+.44*np.sin(y*.24)+.17*np.sin(x*.6+y*.3)+.048*mote+.74*rise)/5.43
    v=(y+.26*np.sin(x*.37)+.23*np.sin(y*.57)+.075*mote+.83*rise)/12.6
    folds=4*np.sin(u*22+y*.27)+1.7*np.cos(v*38+u*7)+.8*np.sin(u*166)
    edge=np.minimum(abs(u-np.round(u)),abs(v-np.round(v))*2)
    seam=(1-fade(edge,0,.044))
    patches=gauss(46,28)[np.floor(v).astype('i')%28,np.floor(u).astype('i')%46]
    dust=grain*6+mote*4+organic*6
    screen=tint((51,90,89),dust+folds+patches*5.2+seam*12)
    trackprint=(1-fade(abs((track+.015*mote+1.14)%2.28-1.14),.064,.27))*(abs(track)<4.55)
    dirt=tint((171,132,94),dust+organic*6+np.sin(y*1.41)*2+19*trackprint+grain*3)
    # Existing trees occupy the perimeter. Disturbed earth and sparse weeds
    # break through the old screen as the soil meets the tree strips.
    margin=np.minimum.reduce([x+90,53-x,(y-80)*1.06,(133-y)*.55])
    fibers=noise(w,h,34)+.55*noise(w,h,103)+.22*mote
    grass=fade(fibers+.6*organic+.55,-.53,.88)
    bank=mix(dirt*.88,tint((105,106,65),grain*11+mote*8+organic*9),grass[:,:,None])
    pathmask=fade(margin+organic*1.32+fibers*.83,0,4.31)
    paths=mix(bank,mix(screen,dirt,holes[:,:,None]),pathmask[:,:,None])
    save(paths,'screened',90)
    # Far ground seen only in oblique views across urban blocks.
    w=h=768
    patches=noise(w,h,6)+.4*noise(w,h,25)+.3*noise(w,h,143)
    xx=np.arange(w)[None,:]/w;yy=np.arange(h)[:,None]/h
    lane=np.minimum(np.abs(xx*2-np.round(xx*2))*2,np.abs(yy*3-np.round(yy*3)))
    grain=gauss(w,h)*6+noise(w,h,120)*4+patches*8
    lawn=tint((89,99,64),grain)
    asphalt=tint((109,109,101),grain*.67)
    save(mix(asphalt,lawn,(fade(lane,.081,.11)*fade(patches,-.83,.45))[:,:,None]),'district',88)
    # Old felt on a 10 x 6 m roof, patch joins, runoff and eroded footprints.
    w,h=1280,768
    x=np.arange(w,dtype='f')[None,:]*(10/w);y=np.arange(h,dtype='f')[:,None]*(6/h)
    grain=gauss(w,h);fine=noise(w,h,340)
    stain=noise(w,h,7)+noise(w,h,21)*.55+noise(w,h,88)*.31+fine*.19
    x0=x+fine*.0028+noise(w,h,25)*.006
    row=np.floor(x0).astype('i')%10
    dist=(x0+.5)%1-.5
    joint=1-fade(abs(dist),0,.017)
    strip=fade(dist,-.002,.008)*(1-fade(dist,.017,.084))
    cross=(y+gauss(10,1)[0,row]*2+fine*.0027+.047)%6-.047
    cap=1-fade(abs(cross),.003,.023)
    staining=fade(stain,.5,1.85)
    flecks=fade(grain,1.7,2.65)
    membrane=grain*4.1+fine*4.8+stain*4.6-26*staining+6.8*gauss(10,1)[0,row]
    rubber=tint((145,138,127),membrane-joint*35+strip*15-cap*26+flecks*21)
    save(rubber,'felt',91)
    normal(.038*grain+.065*fine-joint*.45+strip*.72-cap*.62,'felt',.78)
    # Aged brick and plaster directly below window ledges and roof overhangs.
    # Each band spans one storey bay. Its edges blend back into the basic wall.
    w,h=768,224
    atlas=Image.new('RGB',(w*2,h*4))
    for k in range(8):
        pale=k%2==1
        u=np.arange(w,dtype='f')[None,:]/w
        v=np.arange(h,dtype='f')[:,None]/h
        var=gauss(w,h)*3+noise(w,h,9)*3+noise(w,h,74)*1.8
        vertical=noise(w,h,32,3)+noise(w,h,127,5)*.61+noise(w,h,271,4)*.46
        streak=fade(vertical+.17*noise(w,h,101),.17,2.33)
        debris=fade(noise(w,h,55)*.56+noise(w,h,180)*.37+streak*1.1,1.05,1.49)
        edge=fade(np.minimum(u,1-u)+vertical*.018,.153,.287)*(1-fade(v,.55,.97))
        damp=fade(vertical*.28+noise(w,h,8)*.31+.4-v,.08,.67)
        run=((streak*28+6)*np.exp(-v*(3.7 if k<4 else 2.8))+9*damp+debris*11)*edge
        for j in [.241,.759]:
            xx=j+R.uniform(-.039,.039)
            run+=np.exp(-(np.abs(u-xx)*R.uniform(16,50))**2)*np.exp(-v*3.5)*21
        base=tint((221,207,178) if pale else (130,73,64),var-run)
        if not pale:
            warp=noise(w,h,93)*.011
            by=v*13.5+warp
            bx=u*13+np.floor(by)*.5+warp
            mortar=1-fade(np.minimum(abs(bx-np.rint(bx))*59,abs(by-np.rint(by))*16),.36,1.75)
            base+=gauss(13,14)[np.floor(by).astype('i')%14,np.floor(bx).astype('i')%13,None]*3.4
            base+=np.asarray((-15,4,5))[None,None,:]*mortar[:,:,None]
        if k in (4,6):
            # Small irregular spots of exposed mortar below damp sills.
            scab=fade(streak+debris+noise(w,h,44)*.21,1.83,2.12)*edge*np.exp(-v*2.6)
            base=mix(base,tint((163,146,119),var*2),scab[:,:,None])
        atlas.paste(image(base),((k%2)*w,(k//2)*h))
    save(atlas,'drip',92)
    # Long-distance foliage for other blocks. Several crossed, lit layers per
    # crown are enough at this scale. All marks and branches are procedural.
    px=448
    trees=Image.new('RGBA',(px*2,px*2))
    for k in range(4):
        tree=Image.new('RGBA',(px,px),(53,66,38,0));g=ImageDraw.Draw(tree)
        for x in [-2,2]:
            g.line((224+x,447,224+x,353,213+x,283),(79,70,54,255),7)
        centre=(224,184)
        groups=[]
        for i in range(31):
            th=R.random()*np.pi*2;radius=R.uniform(0,145)
            sx=224+np.cos(th)*radius;sy=184+np.sin(th)*radius*.87
            g.line((224,347,212+(sx-212)*.46,258+(sy-184)*.22,sx,sy),(72,63,49,255),4)
            groups.append((sx,sy))
        for sx,sy in sorted(groups,key=lambda a:-a[1]):
            f=R.uniform(.86,1.18)
            for _ in range(44):
                a=R.gauss(sx,18);b=R.gauss(sy,19)
                illum=(1-.0057*(b-sy))*f
                for j in range(19):
                    c=R.gauss(a,9);d=R.gauss(b,8)
                    radius=R.uniform(1.3,5.8)
                    val=illum*R.uniform(.67,1.29)*(1-.022*(d-b))
                    clr=[(65,79,31),(87,102,45),(61,85,40),(94,102,49)][k]
                    col=tuple(max(15,min(180,int(t*val))) for t in clr)+(255,)
                    g.ellipse((c-radius,d-radius,c+radius,d+radius),fill=col)
        trees.paste(tree,((k%2)*px,(k//2)*px))
    trees.quantize(colors=192).save(OUT/'district_trees.png',optimize=True)

def export():
    # --patch reuses an existing home test export while the rest of the
    # campus is being edited. Only regenerate the two residential batches.
    patch='--patch' in sys.argv
    folder=ROOT/'tmp/homes2'
    if patch:
        import json
        from scene import Scene
        from geometry import cycles_geometry,writejson
        from neighborhood import build_neighborhood
        s=Scene()
        build_neighborhood(s)
        s.validate()
    else:
        import build
        from geometry import export_cycles
        from landscape import plants
        s=build.assemble()
    s.camera('windows',(-23,3.1,8.39),(-26.56,-6.,8.),34,sky='overcast',ev=.93)
    s.camera('gable',(-36.,11.,4.6),(-48.,22.,7.28),36,sky='overcast',ev=.9)
    s.camera('street',(-5.,-1.63,1.85),(-22,-5.8,3.5),33,sky='overcast',ev=1.07)
    s.camera('roofline',(-31.,44.,21.),(-61,22.,15.7),41)
    s.camera('north',(48.,15.,41.),(-23.,136.,0.),31)
    s.camera('outside',(-3.97,65.5,5.94),(-22.,127.,6.8),38)
    s.camera('high',(-51.,-39.,73.),(-9,45.,5.),24)
    s.camera('match0',(-28.,21.37,1.6),(-48,22.,4.8),27,sky='overcast',ev=1.12)
    s.camera('match4',(-29.,18.51,1.57),(-52.,6.,4.7),17,sky='overcast',ev=1.16)
    s.camera('match1',(-25.,19.6,1.6),(45,17,4.73),29,sky='clear',ev=.56)
    if patch:
        path=folder/'scene.json'
        meta=json.loads(path.read_text())
        meta['objects']=[o for o in meta['objects'] if o['zone'] not in ('housing','distant')]
        extra,count=cycles_geometry(s,folder,prefix='residential')
        meta['objects'].extend(extra)
        meta['materials'].update(s.mats)
        meta['assets'].update({k:str(v) for k,v in s.assets.items()})
        cams={c['id']:c for c in meta['cameras']+s.cameras}
        meta['cameras']=list(cams.values())
        writejson(path,meta)
        print('Updated residential batches',count,'triangles')
    else:
        export_cycles(s,folder,trees=plants(s,1))

if __name__=='__main__':
    if '--assets' in sys.argv:materials()
    else:export()
