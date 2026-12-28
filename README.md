# 柳荫深处

[在线试玩](https://yichengdraw.github.io/haust-campus/) · [进入三维校园](https://yichengdraw.github.io/haust-campus/Campus.html) · [全景漫游](https://yichengdraw.github.io/haust-campus/Panorama.html) · [制作素材](https://github.com/YichengDraw/haust-campus/releases/tag/v1.0.0)

洛阳河南科技大学附属小学（西苑）的非官方三维重建。建筑比例依据公开影像估算，室内布局按教学用途推演。所有场景均为渲染画面。参见[复原依据](https://yichengdraw.github.io/haust-campus/复原依据.html)。

![柳荫道](docs/影集/02-柳荫道.jpg)

沿柳荫道进入教学楼，可探索 26 个房间，试弹钢琴、开关水龙头、切换天气。实时物理采用近似计算。桌面浏览器建议开启硬件加速，移动设备可优先选择按需加载的全景。

## 本地预览

克隆仓库后运行 `python3 -m http.server 8080 --directory docs`，打开 http://localhost:8080/ 。静态网站由 GitHub Pages 从 main 分支的 docs 目录发布。

## 修改三维漫游

使用 Node.js 22，将 Release 的 [runtime.zip](https://github.com/YichengDraw/haust-campus/releases/download/v1.0.0/runtime.zip) 解压到 src，使模型清单位于 src/tmp/web5/model.json。然后执行

```sh
cd src
npm install
npm run build
cp dist/Campus.html ../docs/
```

[工程指南](src/README.md)介绍场景生成、光照、风场和影片制作。[全景源码](src/Panorama_Source/)保留离线版打包流程。网页版将全景拆成单独的 WebP 文件。Release 中 scene.zip 为场景生成数据，Campus.blend 为可编辑模型，film-4k.mp4 为高分辨率成片。工程指南里的中文文件名对应下载项标签。

## 许可

原创代码使用 [MIT](LICENSE)。影片、声音、模型与渲染图保留各自权利。第三方软件、字体和纹理遵循[原许可](NOTICE.txt)。校名仅用于标明重建对象。
