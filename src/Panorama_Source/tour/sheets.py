"""Generate compact inspection sheets from existing camera projections on L40S."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys,argparse
p=argparse.ArgumentParser()
p.add_argument('output',type=Path)
p.add_argument('sources',type=Path,nargs='+')
p.add_argument('--nodes',type=Path,default=Path(__file__).with_name('nodes.json'))
p.add_argument('--width',type=int,default=340)
p.add_argument('--cols',type=int,default=3)
p.add_argument('--rows',type=int,default=5)
p.add_argument('--ids',default='')
a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True)
ids=a.ids.split(',') if a.ids else [n['id'] for n in json.loads(a.nodes.read_text())]
w=a.width;h=round(w*.625);count=a.cols*a.rows
for base in range(0,len(ids),count):
    now=ids[base:base+count]
    image=Image.new('RGB',(w*a.cols,(h+22)*((len(now)+a.cols-1)//a.cols)),(22,28,30))
    draw=ImageDraw.Draw(image)
    for i,k in enumerate(now):
        x=i%a.cols*w;y=i//a.cols*(h+22)
        paths=[root/'views'/(k+'.jpg') for root in a.sources]
        file=next((v for v in paths if v.exists()),None)
        if not file: raise ValueError(k)
        with Image.open(file) as im:
            im.draft('RGB',(w,h))
            image.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+5,y+h+3),k,fill='white')
    image.save(a.output/('sheet%02d.jpg'%(base//count+1)),quality=91)
