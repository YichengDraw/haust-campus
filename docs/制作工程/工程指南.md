# 河南科技大学附属小学 · 工程指南

## 直接观看

在交付文件夹中双击「打开校园.html」。影片、照片、全景与交互均可离线浏览。用 Blender 打开 Campus.blend 可直接检查校园，镜头从 204 教室开始。水流特写的四个独立工程各固定在一帧，可改材质、灯光和镜位。

## 修改摄影机和剪辑

用 Blender 5.3.1 打开「镜头与剪辑.blend」。文件使用相对路径链接同目录的 Campus.blend、原声文件夹的电影混音，以及上级目录的「河南科技大学附属小学·4K.mp4」。三者随工程一起移动即可。

- 场景「01　摄影机轨迹」链接校园模型，按时间标记切换 33 台摄影机。第 1 帧对应影片 0 秒。拖动时间轴或播放动画，可检查 4,092 帧的位置、朝向、镜头焦距和对焦距离。在大纲视图中展开「09  影片机位」选择摄影机，再到曲线编辑器中修改。校园使用主工程的基础光线。水、雨雾、风动、开门和投影等逐镜效果保留在成片和制作代码里。
- 场景「02　影片剪辑」将 4K 成片按 33 个剪辑段拆开。切换场景后，把左上角编辑器类型换成「视频序列编辑器」，按 Home 显示全部片段。第 2 轨可重排画面，第 1 轨是整段电影混音，长短和顺序改变时请同步调整声音。
- 「镜头表.csv」给出时间码及每段的逐帧渲染尺寸。「逐帧来源.json」里的 first 从 0 开始，sourceFirst 沿用各素材的原帧号，sourceLast 包含末帧。影片的 38 个编码片段合为 33 段剪辑。
- 新建一个相同的镜头工程时，先解压「三维校园源码.zip」，在源码根目录执行 `blender -b --factory-startup --python-exit-code 1 -P kit/cameras.py -- create /实际路径/制作工程`。运行前先给自改的镜头文件另存副本。

## 修改交互程序

把「三维校园源码.zip」及「漫游数据.zip」解压到同一个空目录，确保 package.json、web、tmp 在同一级。内含压缩几何、模型清单、天光图、室内外光照预计算、反射环境图、风场和各门窗压差表。网页已内嵌 WebAssembly 程序。复用成品网页和运行三维场景不需要安装开发工具。

在 Node.js 22 环境下，从这个目录运行下列命令。首次安装开发依赖需要联网。测试浏览器录制功能另需 Google Chrome。

```sh
npm install
npm test
npm run build
```

生成 dist/Campus.html。把交付目录里的 Panorama.html 一并放到 dist 文件夹，两个页面就能在同一地点互相切换。全景源码.zip 里有从成品页拆出 8K 图像及重建页面的方法。导航编号可查 web/links.json，直达活动见 web/panels.js。

- 主循环在 web/index.js，拍照、曝光和屏幕空间光效在 photography.js，材质着色在 campus.frag.glsl。
- 交互、刚体、球场与网布分见 interact.js、avatar.js、play.js、nets.js。按键与粉笔见 piano.js、chalk.js。
- 日照、天空、风场、室内换气、降水和地表水分见 solar.mjs、skyDriver.js、flowField.js、ventilation.mjs、weather.js、hydrology.js。
- 近景水流由 fluid/jet.cpp 计算，液面绘制和交互由 web/liquid.js、jetWorker.js、liquidView.js 及 spill.mjs 驱动。需要重新编译时可装 Clang 与 wasm-ld，运行 `bash fluid/build.sh web`。地面水流内核位于 tests/hydro_kernel.c。
- 打包数据与物件编号、顶点顺序相互对应。仅改脚本、界面和着色器，可直接复用漫游数据。改动模型位置、几何或材质图后，需要重新导出几何与贴图，再计算光照和风场。

## 从三维数据渲染

把「场景数据.zip」解压到与源码相同的根目录，应得到 cc、assets、interiors、cluster 和 tmp/whole10。已有完整网格，能直接从命令行渲染。以下命令使用 Blender 5.3.1，Linux 测试环境用 Cycles。默认 GPU 模式会查找 OptiX 或 CUDA，CPU 样例如下。

```sh
blender -b -t 8 --python-exit-code 1 -P src/render.py -- tmp/whole10 --cpu --atelier --shots room204 --width 1280 --samples 24 --jpeg --output render/study
```

可将 room204 换成 path、football、hall、stair、room104、room213。相机表在 tmp/whole10/scene.json 的 cameras。单位为米，Z 轴朝上。src/build.py、architecture.py、rooms.py、interiors/ 包含建筑壳体和陈设的构造规则。src/atelier.py 处理电影材质，src/filmfx.py 定义逐帧变化。可直接在打包网格或 Blender 场景中改造。用 Python 重新生成参数化网格时，建议使用 Python 3.12、NumPy、Pillow、OpenCV 与 Noto CJK 字体。不同分支的重算还会用到 Embree、CUDA、C++、网格简化和自定义烘焙工具。

## 影像与声音

- cut/edit.json 记录正片 33 段镜头顺序，每段给出源帧、帧数、入点和出点。24 帧每秒，出点为下一段起点。33 段对应 38 个编码片段，章节表用 7 处入口。
- farm/long.json 与 farm/main.json 为航拍和跟拍相机轨迹。feature/ 与 cinema/flight/ 为构图和相机脚本，lighting/ 为定格照片和补拍镜头。
- cinema/water/ 保留水面重建、镜头表和拟音代码。cinema/weather/ 保留天气的建模方法和取景设计。部分导演分镜超出正片采用的时长，剪辑用量以 cut/edit.json 为准。
- 影片中的美术室钢槽和实验室釉面水槽使用 1.4 毫米网格，杯中接水与倾倒使用 2.5 毫米网格。页面「水流慢镜.html」可在同一镜位对比两种解算与表面重建。两份水量表按每种精度各 84 个瞬间排列。网格编号 25 对应 2.5 毫米，14 对应 1.4 毫米。帧的展示入点比该帧最后一个求解时刻早约 1/24 秒。水量来自求解粒子，反光和水面厚度还会受后续表面重建影响。
- 原声文件夹含配乐母带、网页试听、原始生成文件、环境声和电影混音。拟音与天气声分别收在源码里的 cinema/water/foley 和 cinema/weather/ambience/selected。频率为 48 kHz 的混音每个画面对应 2,000 个采样点。
- 部分开源浏览器缺少 H.264 解码器。首页和水流慢镜会根据浏览器的能力自动使用「制作工程/兼容播放」里的 AV1 版本，请保留这个目录。
- 源码收录制作时的算法、相机和实测记录。逐帧中间图、未压缩粒子缓存、第三方运行库和渲染集群留在制作环境。影片以两套 MP4 成片交付，网页和 Blender 各有可直接打开的版本。

## 怎样理解模拟结果

### 风向和通风

在室外把风向调到两个已计算方向之间，程序会混合两组风速。为测这一步的偏差，另在夏季树冠下单独计算了三个中间方向。用交付页里的 16 方向数据，按网页的解码、角度插值与取整方式还原速度，再逐点减去单独的求解结果。下表取速度差大小的均方根，除以来流参考速度。角度用模型坐标，近地三层的采样高度为 0.625、1.875 和 3.125 米。

| 模型中的来风角度 | 计算区全部有效采样点 | 近地三层有效采样点 |
|---|---:|---:|
| 230.625° | 29.7% | 12.1% |
| 236.250° | 44.4% | 22.9% |
| 241.875° | 42.9% | 30.2% |

例如在中间一行，来流若按 5 米每秒换算，近地速度矢量的均方根差约为 1.15 米每秒。此表衡量方向采样和压缩的影响。学校实地风速、树冠透风性与材料阻力还缺测量。看树叶、旗帜和开窗后的流向时，局部风速适合作趋势参考。计算脚本为 `air/check_interpolation.py`，统计为 `validation/wind_holdouts.json`。

204 教室关闭门窗和风扇时，测试点风速为零。只开风扇时，测试点速度为 0.041 米每秒，室外换气量仍为零。打开两个外窗和一扇廊窗后，模拟每小时换气约 36.2 次。模型把关紧的窗视作密封，实际门窗缝隙会改变结果。详见 `validation/airbank.json`。

### 水和质量

饮水处空杯重 138 克。一次接水测试中，杯内约 80 毫升时总重 218.2 克，约 211 毫升时总重 349.0 克。拿起后倾倒，约余 128 毫升时总重 265.4 克。体积按毫升显示，质量计算保留了更细的数值，记录在 `validation/liquidFilm3.json`。

两座水槽各对照 84 帧，两种精度合计 336 组粒子记录。每组的入水粒子数都等于场内、排走和逸出三部分之和。这项检查覆盖模拟中的水量收支。水面重建、折射、飞沫形态和真实水压还涉及额外的模型与现场条件。

## 修改浏览入口

成品网页可以直接离线运行。需要改动时，把交付文件夹命名为 `outputs`，在它旁边新建 `work`，把「三维校园源码.zip」解压到 `work`。从 `work` 内运行下面的命令。脚本会覆盖 `outputs` 里对应的网页，建议用工作副本编辑。

```sh
python3 book/publish.py --publish
python3 book/guide.py --publish
python3 book/extract.py
python3 book/micro/slow.py --publish
```

前两条命令分别重建入口和使用说明，后两条从现有的「水流慢镜.html」提取对照视频和水量，随后重组页面。照片目录和原视频沿用成品。`book/routes.py` 记录看片时的 37 个地点入口。`book/album.json` 保存相册名称、跳转目标与小图。光照对照的 12 张照片保存在 `book/compare`。`validation` 中的 JSON 记录了场景测试、正片解码和逐帧统计。

## 素材和方法

贴图与天空环境使用 [Poly Haven](https://polyhaven.com/license) 的 CC0 资源，草地使用 [ambientCG Grass004](https://ambientcg.com/view?id=Grass004)，[授权说明](https://docs.ambientcg.com/license/)。课本、墙绘与板书以原创示意内容填充。原始报道照片仅作比对，空间证据见交付目录「复原依据.html」。

字体采用 Ma Shan Zheng 与 Noto CJK。随包字体及网页依赖的许可文本见 licenses/。试映阶段使用 [RIFE NCNN Vulkan](https://github.com/nihui/rife-ncnn-vulkan) 的 4.6 模型检查剪辑节奏。交付的 4,092 帧全部直接从三维场景渲染，其中 1,786 帧原生 3840 × 1920，2,306 帧由 2048 × 1024 放大。近场水流的时间采样参考 [Braun 等的时空 FLIP 方法](https://ge.in.tum.de/publications/spatiotemporal-flip/)。相机视点及模拟参数针对这组场景设置，误差和适用范围见「使用与制作说明.html」。
