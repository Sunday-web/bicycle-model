# 公路自行车模型与配置器

[打开在线版](https://sunday-web.github.io/bicycle-model/) · [打开本机预览](http://127.0.0.1:4173/) · [V2.0 自定义涂装与个人方案](docs/web-v2.md) · [启动、构建及局域网访问](docs/web-v1.md)

网页默认加载 GIANT PROPEL S 展示版。可在「品牌」中选择 Liv，或在「型号」中直接选择 EnviLiv · 独角兽。换车后恢复展示版及前斜视。只有 PROPEL S 提供打印版，下载按钮始终对应当前选择。

## V2.0 涂装工作室

两款展示车均可独立编辑车架、前叉、座杆及轮圈。选择预设或自定义配色、漆面和贴花，在「我的方案」按车型保存。页首下载原版 GLB，涂装用 JSON 导出和迁移。草稿刷新后会重置，保留方案请先保存。

[桌面编辑器](docs/web-v2-editor.jpg) · [手机贴花界面](docs/web-v2-phone.jpg) · [测试与重建说明](docs/web-v2.md#开发和验证)

## Liv EnviLiv「独角兽」· 网页展示版

[车型说明及重建命令](models/giant/enviliv-unicorn/README.md) · [展示 GLB](models/giant/enviliv-unicorn/display/v1/EnviLiv-Unicorn.glb) · [前斜视](models/giant/enviliv-unicorn/display/v1/preview/02-quarter.png) · 本地独立资源包 `EnviLiv-Unicorn-display-v1.zip`

按 5 张参考图制作，包含独立车架、珍珠白与拉丝银涂装和 7 张预览。只提供展示版。

## GIANT PROPEL S · 外观审阅稿 02

第二版外观已验收，保留可编辑 Blender 场景、参数化生成脚本、原车紫银涂装和九张渲染图。模型根据 8 张 HEIC 照片和 1 段 MOV 视频拟合，比例尚未实测。

[V1.0 网页预览与启动命令](docs/web-v1.md) · [V1.0 展示 GLB 与回读预览](docs/display-v1.md) · [V1.0 打印指南、分件下载与验证](docs/print-v1.md)

[打开 Blender 源文件](models/giant/propel-s/source/Propel-S.blend) · [素材依据与不确定项](docs/reference.md) · [车型配置](models/giant/propel-s/model.json) · [原车涂装](models/giant/propel-s/paint/factory/paint.json) · [静态检查结果](docs/check.json)

[本轮修正对照](docs/junction.md) · [头管与前叉接合处近景](previews/09-junction.png)

![传动侧整车](previews/01-drive.png)

| 前斜视 | 左侧碟刹 |
| --- | --- |
| [![前斜视](previews/02-front-quarter.png)](previews/02-front-quarter.png) | [![左侧碟刹](previews/03-disc.png)](previews/03-disc.png) |
| **俯视** | **涂装与坐垫** |
| [![俯视](previews/04-overhead.png)](previews/04-overhead.png) | [![涂装](previews/08-paint.png)](previews/08-paint.png) |
| **车头与弯把** | **传动细节** |
| [![车头](previews/05-head.png)](previews/05-head.png) | [![传动](previews/06-transmission.png)](previews/06-transmission.png) |

另见[正前方](previews/07-front.png)。所有预览均由场景中的 Cycles 相机渲染。地面、棚灯与相机位于 Studio 集合，不属于车体。

## 查看与修改

本机验证环境为 macOS arm64、Blender 5.3.1 和 Apple M1 Max。直接打开 BLEND 即可编辑各个网格，贴花和渐变遮罩已打包。若看到灰色，请在 3D 视图按 Z 选择材质预览。F12 渲染当前相机。默认视图隐藏了灯光、相机和装配基准，展开大纲视图的 Studio 与 Mounts 可以查看。

- 在 PROPEL S • 01 下按部件组选择和隐藏。车架主体、前叉和一体把各自做了曲面融合，修改局部形状可使用 Blender 编辑模式，修改截面和连接点可调整生成脚本。没有保留每根管的独立修改器栈。
- 调整几何时先看 [model.json](models/giant/propel-s/model.json) 中的 parameters。特定车型的截面、壶架、传动及其他局部尺寸保存在 [build.py](scripts/build.py)。大幅改动轮距、车架或传动规格后，需要重配局部控制点、贴花与链路，检查间隙。
- 需要保留手工编辑时先另存副本。重建命令会覆盖约定位置的 BLEND，渲染命令会覆盖同名 PNG。只重渲染不需要重建。

在项目根目录执行以下命令。默认使用 /Applications/Blender.app/Contents/MacOS/Blender，其他路径用 BLENDER 环境变量指定。

```bash
# 仅从已保存的场景渲染传动侧与前斜视
SAMPLES=28 scripts/run.sh 01 02

# 仅从参数和涂装重建场景
scripts/run.sh build

# 重建、重新打开、静态检查、渲染全套审阅图
SAMPLES=28 scripts/review.sh

# 可选，用 CPU 生成小样，保留原图
CPU=1 PREFIX=draft- SIZE=45 SAMPLES=5 scripts/run.sh 05
```

生成场景和渲染只需 Blender 与随附资源。仅修改字标路径或重新制作图集时，在系统 Python 3 中使用 Pillow 执行 `python3 scripts/paint.py`，再重建。文字优先用 macOS 的 Arial 字体，回退字体会改变字形。颜色和贴花位置调整无需重新绘制图集。重建默认读取 factory 预设，从临时 Blender 改色恢复时使用保留的原始配置重建即可。

## 资源和装配约定

1. 每种车架几何在 models/品牌/车型尺寸/ 下单独管理。model.json 记录 id、版本、来源、默认预设、部件接口和资源相对路径。增加车型时需提供对应几何与配置。当前只含一个已建模的 S 码实例，脚本入口也针对这款车。
2. 后轴中心为原点，+X 指向前轮，+Y 指向骑行者左侧，+Z 向上。配置和建模尺寸用毫米，网格生成时乘 0.001 转为米。车轮接地面位于 Z = −340 mm。日后转换到 glTF 时只做一次坐标系转换。
3. 集合按两位顺序号和稳定部件 id 命名。对象以部件和用途命名，重复件用 Blender 数字后缀区分。每个网格和部件集合带 part_id，集合的 mount 指向场景中的同名装配空物体。原点、前轴、上下头管、座管、座轨与五通共七个基准。具体位置见 [check.json](docs/check.json)。
4. [components 与 interfaces](models/giant/propel-s/model.json) 是后续配件元数据的实例。例如 wheel.front 引用 frontAxle 基准和接口。接口数值标为未验证或 null 时保留待测状态，不能据此认定兼容。动态换件和兼容性引擎尚未开发。
5. paint/factory/ 内的 paint.json 维护 sRGB 色值、各材质的金属度和粗糙度二元组、清漆权重、渐变范围及贴花位置。上管、后下叉沿 X 方向渐变，座管沿 Z 方向渐变。Artwork UV 读取 marks.png，Fade UV 读取线性灰度 fade.png。[marks.json](models/giant/propel-s/paint/factory/marks.json) 保存手描轮廓，[atlas.json](models/giant/propel-s/paint/factory/atlas.json) 记录图集像素位置。side、top、front 分别投影到 XZ、XY、YZ 面，center 和 size 用毫米，angle 用度。车架、前叉、座杆、轮圈使用可独立编辑的材质。贴花可随曲面修改，未建成凸起文字。
6. 车型清单的 assets.display 指向保留原车涂装的展示 GLB，assets.print 指向 190 mm 打印版装配预览 GLB。展示资源位于车型的 display/v1，打印 BLEND、STL 和报告位于车型的 print/v1。两种派生共有已验收的第二版源模型。

## 当前检查边界

[scripts/check.py](scripts/check.py) 从保存后的场景读取集合、材质贴图、装配点和包围盒，对车架、前叉、轮胎、轮圈、大小盘和曲柄的 10 个指定组合进行三角面相交检查。还将车架和前叉顶点与理想圆截面轮胎进行间隙采样。模型共 915 个车体对象、10 组，当前姿态所查组合均无表面交叉。螺栓、齿轮、链节、壶架等按静态外观搭接。未做整车任意部件对、转向行程、踩踏运动、机械公差或打印适用性验证。
