"""QA and thumbnail rasterizer mirroring the viewer's inverse gnomonic lens."""
import argparse,json,math
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
import io, time
cv2.setNumThreads(3)
def scene_file(folder,id):
    for ext in ('png','webp','jpg'):
        path=folder/(id+'.'+ext)
        if path.is_file():return path

def rect(src,yaw,pitch,hfov,w,h):
    """Map through a unit camera facing world +Y with Z as up."""
    y=math.radians(yaw);p=math.radians(pitch)
    l=math.tan(math.radians(hfov)/2)
    u=((np.arange(w,dtype='f')+.5)/w*2-1)[None,:]*l
    v=(1-(np.arange(h,dtype='f')+.5)/h*2)[:,None]*(l*h/w)
    f=math.cos(p)-v*math.sin(p)
    z=math.sin(p)+v*math.cos(p)
    sx=(.5+(y+np.arctan2(u,f))/(2*math.pi))*src.shape[1]-.5
    sy=(.5-np.arctan2(z,np.hypot(f,u))/math.pi)*src.shape[0]-.5
    sy=np.clip(sy,.01,src.shape[0]-1.01)
    return cv2.remap(src,sx,sy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

def save(file,a,q=90):
    file.parent.mkdir(parents=True,exist_ok=True)
    if file.suffix=='.jpg':
        cv2.imwrite(str(file),a,[cv2.IMWRITE_JPEG_QUALITY,q])
    else:
        Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB)).save(file,'WEBP',quality=q,method=5)

def stitch(img):
    """Overlapping rays absorb edge differences from the spatial Cycles denoiser."""
    height,width=img.shape[:2]
    m=(width-2*height)//2
    if m==0:return img
    assert 0<m<width//5 and width==height*2+2*m
    # Both strips image exactly the same rays. Favour interior samples over image edges.
    x=(np.arange(2*m,dtype=np.float32)+.5)/(2*m)
    t= (.5-.5*np.cos(x*np.pi)).reshape(1,-1,1)
    both=np.rint(img[:,:m*2]*t+img[:,-m*2:]*(1-t)).astype(np.uint8)
    inner=img[:,m:-m]
    inner[:,:m]=both[:,m:]
    inner[:,-m:]=both[:,:m]
    return inner

def process(src,n,dst,qa,thumb,compress,skip,quality):
    tag=n['id']
    jobs=[]
    def missing(file):return not(skip and file.is_file())
    origin=scene_file(src,tag)
    if not origin:return
    pose=dst/'views'/(tag+'.jpg');mini=dst/'thumbs'/(tag+'.webp');out=dst/'assets'/(tag+'.webp')
    need=qa and missing(pose) or thumb and missing(mini) or compress and missing(out)
    if not need:return
    frame=stitch(cv2.imread(str(origin),cv2.IMREAD_COLOR))
    H,W=frame.shape[:2]
    assert W==H*2 and W>=256, (tag,W,H)
    if qa or thumb:
        w=qa or 720
        r=rect(frame,n['yaw'],n['pitch'],n['fov'],w,round(w*.625))
        if qa:save(pose,r,94)
        if thumb:save(mini,cv2.resize(r,(320,200),interpolation=cv2.INTER_AREA),82)
    if compress:
        save(out,frame,quality if quality else (92 if n['tier']==2 else 90))
    print(tag,W,'px','webp',out.stat().st_size//1024 if out.exists() else '-',flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('dst',type=Path)
    p.add_argument('--qa',type=int,default=0)
    p.add_argument('--thumb',action='store_true')
    p.add_argument('--compress',action='store_true')
    p.add_argument('--quality',type=int,default=0)
    p.add_argument('--skip',action='store_true')
    p.add_argument('--shots',default='')
    p.add_argument('--nodes',type=Path,default=Path(__file__).with_name('nodes.json'))
    a=p.parse_args()
    nodes=json.loads(a.nodes.read_text())
    for n in nodes:
        if a.shots and n['id'] not in a.shots.split(','):continue
        process(a.src,n,a.dst,a.qa,a.thumb,a.compress,a.skip,a.quality)
if __name__=='__main__':main()
