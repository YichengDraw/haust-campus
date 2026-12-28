"""Short provenance notes for the independently generated views."""
ABOUT=('学校概况','https://fuxiao.haust.edu.cn/fxgk.htm')
ADDRESS=('西苑附小招生须知','https://www.haust.edu.cn/info/1049/330351.htm')
GATE=('校门正面参考图','https://www.baike.com/wikiid/2170827359511212058')
WALL=('学校官网的外墙照片','https://fuxiao.haust.edu.cn/images/2.png')
NEIGHBOR=('球场旁的家属楼 · 2025 年','https://www.idxxd.com/sanxiaxiang/28835.html')
OUT=('河南科技大学校园报道','https://www.haust.edu.cn/info/1063/34767.htm')
ACTIVITY=('暑期活动中的球场','https://m.dxsyb.com/mmp/ohoihaAa/lilhLl.html')
VISIT=('附小调研报道 · 2020 年','https://fuxiao.haust.edu.cn/info/1034/1743.htm')
FRONT=('前墙与投影幕 · 2024 年','https://m.dxsyb.com/mpaper/2024/0725/659873.html')
REAR=('低年级教室与外廊 · 2024 年','https://m.dxsyb.com/mpaper/2024/0719/653424.html')
LESSON=('暑期课堂记录 · 2024 年','https://m.dxsyb.com/mmp/ohoihaAa/liiola.html')
ENG=('英语课堂 · 2025 年','https://m.dxsyb.com/mpaper/2025/0718/730076.html')
LCD=('实验演示与教学屏 · 2025 年','https://m.dxsyb.com/mpaper/2025/0723/744903.html')
TILE=('白砖教室 · 2025 年','https://m.dxsyb.com/mpaper/2025/0723/744586.html')
def source(text,*links):return {'text':text,'links':list(links)}
SOURCES={
 'gate':source('校门照片里能看见白底竖牌、伸缩门、门房和夹道的柳树。树冠和路边小景依照照片的疏密布置。',GATE,ADDRESS),
 'school':source('外墙面砖、两层白色外廊和墙面小画可在照片里找到。柱距、开间和内廊陈设按图中比例补全。',OUT,REAR,WALL),
 'sport':source('校方列有足球、篮球和乒乓球场地。球场照片可见红砖家属楼、17 号楼牌和双头灯。球台数量、器材摆放和树木位置按场地大小估计。',ABOUT,ACTIVITY,FRONT,NEIGHBOR),
 'sky':source('校园轮廓参考 Esri World Imagery 卫星影像和地面照片。近处住宅的红砖、阳台和浅黄顶层可在照片中看到。楼间距和远景按街区尺度估计。',OUT,NEIGHBOR,ADDRESS),
 'visit':source('床架、铺盖和窗帘参考校方调研报道的第一张照片。床位数和床品花纹按房间大小补画。',VISIT),
 'meeting':source('会议长桌、文件柜、红盖水瓶、盆架和门帘采用校方调研报道第二张照片中的式样。',VISIT),
 'lesson':source('蓝墙裙、双人桌、钢架方凳、左侧投影幕和后墙板报取自多次支教照片。班级分配、板书和桌上用品为模拟布置。',FRONT,REAR,LESSON),
 'english':source('活动照片显示左边放下投影幕，右边留有英文板书。这里重绘了字母练习和投影内容。',ENG,FRONT),
 'white':source('同一支教团队在 2025 年的照片中记录了白砖墙裙和蓝边课桌。这里把嵌入式教学屏与两侧绿板安排在同一间教室。',LCD,TILE),
 'music':source('校方列有音乐舞蹈室。木地板、双侧窗、把杆和深色窗帘参考太极活动照片，钢琴与器乐区按教学用途布置。',LESSON,ABOUT),
 'about':source('校方介绍列出了这类专用教室。内部的设备、数量和布局按照课程用途及模型净空设计。',ABOUT),
 'food':source('校方报道提到了配餐和就餐区。取餐台、餐桌与食具按小学用餐场景补建。',VISIT),
 'model':source('这处空间根据教学楼体量和使用场景设计。具体位置、设备和配色属于推测。',ABOUT,ADDRESS)
}
def kind(n):
    return {'212':'meeting','203':'english','207':'white','213':'music'}.get(n.get('room'),n['source'])
