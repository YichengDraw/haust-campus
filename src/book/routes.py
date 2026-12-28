"""Use edit frames to link each screen location with a nearby spherical view and a walking spot."""
from pathlib import Path
import json,re
root=Path(__file__).resolve().parent.parent
reel=json.loads((root/'cut/edit.json').read_text())
mapping=json.loads((root/'web/links.json').read_text())
spawns=set(mapping['toPanorama'])|set(re.findall(r"\{id:'(\w+)',name:",(root/'web/panels.js').read_text()))
# All offsets below are local frames, including the first frame at 0.
places=[
 ('approach',0,'西苑上空','sky','court','在空中全景里拖动视野，可以看清两座球场、教学楼和周边住宅。'),
 ('approach',391,'校门','gate','gate','从校门朝北走，柳荫道在两座球场之间。'),
 ('approach',622,'柳荫道','path','willow','把风向转到西北，观察柳梢和远处的旗面。'),
 ('lodging',0,'门房','reception','reception','环顾桌上的水壶、日历和窗外的小路。'),
 ('football',0,'足球场','football','pitch','靠近足球，按住 F 蓄力，松开射门。'),
 ('basket',0,'篮球场','basketball','ball','拿起篮球瞄准篮圈，按住 F 蓄力，松手投篮。'),
 ('axis',0,'前庭','yard','court','沿中轴线走到旗杆下，转身看两侧球场。'),
 ('exterior',0,'升旗台','flag','flagpole','点击旗杆升降旗帜，按 B 调节风向和风力。'),
 ('rose',0,'月季花坛','flowers','flowers','在花前按 P 进入摄影，调大光圈，拍一张浅景深特写。'),
 ('passage',0,'西侧画廊','west','west','沿黄砖墙走近，看看墙上两排小画。'),
 ('hall',0,'一层走廊','h1cw','ground','走到白柱之间，试试午后斜阳和傍晚的光线。'),
 ('entry',0,'五年级教室','r204','r204','教室里有展开的投影幕布，点一下就能卷起。'),
 ('lesson',0,'二年级教室','r104','r104','走近讲台，点黑板写字，再回座位看看。'),
 ('desk',0,'课桌边','r104','r104','点凳子坐下，低头看书页，也可以按 P 拍细节。'),
 ('library',0,'阅览室','r109b','r109','从阅读桌走到书架中间，看看窗边书脊的颜色。'),
 ('meal',0,'配餐与就餐室','r110b','r110','沿着长桌看过去，餐具边缘会映出窗光。'),
 ('nap',0,'午休室','r101b','r101','沿床铺间的过道走到窗边，可以开合窗帘。'),
 ('stairs',0,'东侧楼梯','h1se','steps','沿楼梯上行，到半层平台看转角的光。'),
 ('landing',0,'楼梯平台','staire','staire','转向栏杆，走进二层外廊。'),
 ('office',0,'会议室','r212','r212','围着长桌看一圈，窗边有帘子和浅色柜子。'),
 ('computer',0,'电脑室','r201','r201','走到一排显示器前，留意屏幕和键盘。'),
 ('screen',0,'多媒体教室','r113b','r113','从后排看银幕，走近讲台看看设备。'),
 ('lab',0,'科学实验室','r210','r210','沿两排实验台之间的通道前进，走近显微镜。'),
 ('scope',0,'显微镜旁','r210b','r210','用滚轮放大物镜，按 P 可单独调整焦点。'),
 ('basin',0,'实验台水槽','r210b','lab','点击水嘴放水，按 R 转动水嘴，观察落点变化。'),
 ('art',0,'美术室','r209','r209','从画架走向窗边，留意桌上的绘画工具。'),
 ('wash',0,'水彩清洗池','r209b','wash','点开水嘴，按 H 进入水流实验，试试慢放。'),
 ('fill',0,'饮水处 · 接水','h1ee','fountain','点水嘴接水，再点一次关水。点杯身拿起水杯。'),
 ('pour',0,'饮水处 · 倾倒','h1ee','fountain','拿起装水的杯子，后退几步，按住 Q 倾倒，按 Z 扶正。'),
 ('weather',0,'雾中的校门','gate','gate','按 B 打开天气面板，选浓雾，看看远景怎样隐去。'),
 ('weather',72,'柳荫道的雨','path','willow','按 B 选雷雨，按 N 听雨滴落在树叶上。'),
 ('weather',180,'球场上的雨点','basketball','ball','在天气面板增加雨量，低头看地面积水和反光。'),
 ('music',0,'音乐舞蹈室','r213b','r213','从镜子旁走向钢琴。可以拉动窗帘，改变地板上的光。'),
 ('keys',0,'琴键前','r213','piano','按 N 开启声音，点击黑键或白键，滚轮可以放大。'),
 ('light',0,'琴房南窗','r213b','r213','按 B 打开时刻与灯光，试试傍晚开灯前后的室内光线。'),
 ('balcony',0,'二层外廊','hall','balcony','走近栏杆俯看校园。按 B 可以把天气切换到下雪。'),
 ('return',0,'西苑日落','sky','court','在前庭按 V 开启飞行，按住空格升高，按 B 切到傍晚。')]
def collect():
 data=[]
 for k,f,t,s,g,h in places:
  r=next(x for x in reel if x['id']==k)
  assert 0<=f<r['frames'] and s in mapping['toCampus'] and (g in spawns or g in mapping['toCampus']),(k,s,g)
  data.append(dict(n=reel.index(r)+1,at=r['offset']+f,name=t,pano=s,play=g,hint=h))
 assert len(data)==37 and all(x['at']<y['at'] for x,y in zip(data,data[1:])) and set(x['n'] for x in data)==set(range(1,34))
 return data
if __name__=='__main__':
 print(len(collect()))
