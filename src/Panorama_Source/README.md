# 河南科技大学附属小学 · 全景漫游

把 `Panorama.html` 和 `Campus.html` 放在同一文件夹。用 Chrome 或 Edge 打开全景页。全部全景和缩略图都在文件内。点地点说明里的原始报道链接时才需要联网。

## 看校园

- 拖动画面环顾，滚轮或双指缩放。双击、按 R 或点指北针回到初始角度。
- 点箭头前往相邻地点。按 N 依次看向相邻地点，按回车前往。按住 Shift 再按 N 可反向选择。
- 打开地点册，按区域浏览，或搜索“204”“音乐”“球场”。带有时段标签的地点可以点太阳按钮，保持当前角度切换日照。
- 按 H 隐藏界面，空格自动环顾，按 I 查看当前地点的资料。点立方体图标进入同区域的自由行走模式。
- 可直接打开 `Panorama.html#gate`、`Panorama.html#sky` 或 `Panorama.html#r204`。更多入口见 [入口对照](hashes.md)。

## 校园依据

所有画面由同一套三维模型渲染。地面照片和卫星图用于比较建筑轮廓、颜色和陈设。校门、白色开敞走廊、蓝墙裙、部分课堂与运动场细节可在原始照片里辨认。26 个房间的编号、楼层分配、尺寸和多数室内布置是推演结果。朝夕与阴天是模拟光照。各地点的依据见 [资料索引](SOURCES.md) 和页内地点说明。

## 修改页面

只需 Python 3.10 或以上版本及 Pillow 即可拆开和重组页面。源码包展开后在包的根目录运行以下命令。将正式版 HTML 放在同一目录，原文件保留。

```sh
python3 tour/unpack.py Panorama.html extracted
python3 tour/pack.py Preview.html extracted --nodes tour/album.json --game Campus.html --start willow
```

`tour/viewer.html` 和 `tour/viewer.css` 管理界面，`tour/viewer.js` 管理地点、操作和路线，`tour/sphere.js` 负责 WebGL 2 绘制和纯二维备用绘制，`tour/sources.py` 保存参考文字。修改上述文件后重新运行第二条命令即可。全景为等距柱状投影，宽高比 2 比 1。图片按所在位置解码，设备性能受限时使用较低的显示分辨率。

## 重算视点与重渲染

`tour/plan.py` 读取主工程内的 `src/rooms.py` 和 `src/roomviews.json`，生成主机位与跳转。`tour/audit.py` 核对门位和路线。`tour/release.py` 写出采样设置、时段选项及有对照图的导览清单。按主工程布局把 `tour` 放到 `panorama/tour`、`src` 放到主工程根目录，再执行以下命令。

```sh
python3 panorama/tour/plan.py
python3 panorama/tour/audit.py
python3 panorama/tour/release.py
```

若要重新渲染，需使用主工程的场景数据、纹理、天空、Blender 与 Python 环境。渲染脚本为本版冻结的 `src/render.py`。在主工程根目录，可用下面的命令生成一个柳荫道全景和一个同位置的晨光对照。第 3 个参数选用当前机器相应的显卡。

```sh
LIST=master PROJECTION=nodes bash panorama/tour/bench.sh tree tmp/whole9 0 willow 8192 80
LIST=lights PROJECTION=versions bash panorama/tour/bench.sh dawn tmp/whole9 0 willow_morning 8192 64
```

`pano_driver.py` 让相机覆盖完整球面，在左右经线各留 96 像素重叠区。`project.py` 融合接缝并输出 WebP、透视预览和缩略图。主画面采用 8192 × 4096 分辨率，重点视点采样上限 80 次，其余为 64 次。Cycles 会按噪声水平提前结束部分像素的采样。脚本使用的太阳角度和光照只用于呈现时段变化。
