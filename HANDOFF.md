# 公路自行车模型与配置器 · 项目交接

## 当前网页 · V2.0 涂装工作室

- [使用和复现说明](docs/web-v2.md)及[网页源码](web/src/paint/)已更新。两款展示车可独立调四个漆面区域、选预设、对比及恢复原车、撤销重做，并用鼠标或触控在模型上定位文字和图片。保留 GIANT 默认入口、双品牌选择、打印版原配色及独角兽无打印选项的约定。
- 「我的方案」按车型写入浏览器 IndexedDB，支持应用、更新、另存、重命名、删除和包含贴图的 JSON 交换。不同来源的存储隔离。当前会话保留草稿，刷新后手动应用已保存的方案。保留所有源模型和三份 GLB。页首下载的是原始 GLB。
- 已执行 `npm --prefix web test`（6 项通过）及生产构建。桌面与手机模拟完成了四部件换色、贴花定位、方案持久化、导入校验、车型和版本切换。回归检查覆盖原有交互及子目录部署。[本机预览](http://127.0.0.1:4173/)使用最新构建。Wi-Fi 已变化，旧局域网链接失效。推送到 `main` 会自动触发 [Pages 工作流](https://github.com/Sunday-web/bicycle-model/actions/workflows/pages.yml)，[在线版入口](https://sunday-web.github.io/bicycle-model/)使用独立的浏览器存储。
- 贴花每个部件一层，按侧面投影，左右联动。原标识遮罩按贴图颜色估算。打印版不参与涂装。手机实机和跨浏览器兼容性仍需验证。下一阶段的多品牌库管理、配件兼容和个性化 GLB 导出尚未开发。

## V1 双车型切换记录

- [现有网页](web/)已接入两款车型，刷新默认 GIANT PROPEL S 展示版。用户可以选择品牌，也可以按分组直接选择型号。切换车型时重置为展示版和前斜视，停止自动旋转。Liv EnviLiv 独角兽隐藏打印版，切回 PROPEL S 后可重新选打印版。
- [models.js](web/src/models.js)按车型清单解析品牌、型号、缩略图和 GLB，跳过空版本。[App.vue](web/src/App.vue)同步标题、选项、加载提示和下载链接。三份 GLB 与两车源模型均沿用现有文件。本次只改网页和文档。
- [启动和检查记录](docs/web-v1.md)对应本次构建。已验证开发服务、生产构建、子目录部署、桌面与移动模拟的双向切换、慢请求、错误重试与下载哈希。手机实机兼容性和性能仍待测。主预览入口为 [本机 4173](http://127.0.0.1:4173/)，此前独角兽的临时预览不作为主站入口。

## Liv EnviLiv「独角兽」· 展示资产

按用户提供的 5 张图片建模，依据 Liv 和 ENVILIV 字标归档为 `giant.liv.enviliv.unicorn`。当前为独立展示版 1.0，未记录用户外观验收。没有制作独角兽打印件。原紫银版的 BLEND 哈希与下方确认值一致。

- [车型说明和复现命令](models/giant/enviliv-unicorn/README.md)列出照片依据、尺寸估值、未确认细节及 7 个角度。新脚本在 [scripts/unicorn](scripts/unicorn)，包含独立几何、棚景、涂装生成、导出与回读校验。不要用 PROPEL S 脚本重建本车。
- [车型清单](models/giant/enviliv-unicorn/model.json)指向[源文件](models/giant/enviliv-unicorn/source/EnviLiv-Unicorn.blend)和[展示 GLB](models/giant/enviliv-unicorn/display/v1/EnviLiv-Unicorn.glb)。交付包为 `EnviLiv-Unicorn-display-v1.zip`（本地归档）。尺码、年份、等级、零件接口和打印资源为空。
- [验证目录](models/giant/enviliv-unicorn/display/v1)保留源场景静态检查、GLB 回读、Khronos 与浏览器报告。10 组静态相交均为零，10 个部件和 7 个定位点通过回读，格式校验无错误或警告。GLB 的 SHA-256 为 `6a5cdcee8b8f7063b9462a6bbc1ce82b1ee4a832699d1d7621bfccedde98a405`。
- 建模阶段的浏览器报告来自临时副本。已修复远景轮圈和曲柄贴花白边。双车型网页验证见上方记录。

## GIANT PROPEL S · 已确认车型

**用户已确认第二版模型外观和原车涂装。** README 中的“请先确认”是审阅时的提示，无需重复请求同一版外观确认。

| 项目 | 当前值 |
| --- | --- |
| 车型 | GIANT PROPEL，S 码，车型 ID 为 `giant.propel.s.photo01` |
| 确认版本 | 外观源场景保留 `0.2-review`，网页与两种 GLB 使用 V1.0 派生 |
| 可编辑场景 | [Propel-S.blend](models/giant/propel-s/source/Propel-S.blend) |
| 确认快照 | 本地归档 `Propel-S-review-02.zip`，第一版仅供追溯 |
| 运行环境 | macOS arm64，Apple M1 Max，Blender 5.3.1，Cycles |
| 当前范围 | V1.0 两种 GLB 与网页预览已完成数字验证 |
| 待验证或交付 | 实际试印、3MF、手机实机兼容性与性能 |

交接时已逐文件核对第二版 ZIP 与工作区的对应内容。下列 SHA-256 用于识别确认时的 BLEND 原文件。重新保存或重建可能改变文件哈希。

```text
8ae554d6a7e87bc2da51eb57b8ccb00a06c2da6b01556c0b5e97cc05c9013f58
```

恢复历史版本时将 ZIP 解压到新目录，保留当前文档及工作区修改。

## 从哪里接手

- [README](README.md) 包含预览索引及编辑方法。[AGENTS.md](AGENTS.md) 说明坐标、部件命名、重建命令和覆盖风险。Git 跟踪当前项目。第二版 ZIP 在本地作为可恢复快照。
- [车型清单](models/giant/propel-s/model.json) 管理主要参数、部件、接口与资源路径。[build.py](scripts/build.py) 生成网格、材质和装配点，再调用 [studio.py](scripts/studio.py) 设置灯光、相机、打包贴图并保存场景。[render.py](scripts/render.py) 可从现有 BLEND 单独渲染。
- [紫银原车预设](models/giant/propel-s/paint/factory/paint.json) 的底色为紫色 `#48166D` 和银色 `#C6C5C4`。两者是照片拟合值。场景已打包 `marks.png` 和 `fade.png`。贴花轮廓见 [marks.json](models/giant/propel-s/paint/factory/marks.json)，生成逻辑见 [paint.py](scripts/paint.py)。
- 原始素材在本机的「公路车素材」目录，包括 IMG_0659 至 IMG_0666 共 8 张 HEIC 及 IMG_0667.MOV。本地工作区中的 `references/` 保留照片副本、15 张视频帧和局部细节。见 [素材分析与待确认项](docs/reference.md)。

## 第二版已确认的改动

用户指出第一版下管与头管、前叉连接处偏离实车。第二版按 IMG_0659 和 IMG_0660 重做连续截面，去掉叉肩后缘凸台，收窄黑缝，调整下管 GIANT 字标与水壶架贴合方向。轮轴与头管上端保持原位。头管下端从 `[811, 0, 352]` 调整为 `[815, 0, 340]` mm。后续派生请对照 [修订前后与实车](docs/junction.md)、[头管近景](previews/09-junction.png) 和 [整车侧视](previews/01-drive.png)。

## 已验证与未验证

交接时在临时副本中重新打开 BLEND，运行 [check.py](scripts/check.py)，输出与 [保存的报告](docs/check.json) 逐字节一致。

| 检查 | 结果 |
| --- | --- |
| 车体 | 10 个部件组，915 个对象，364,604 个网格面，7 个装配点 |
| 整车包围盒 | 约 1660 × 437.4 × 946.8 mm，按 X、Y、Z 排列 |
| 车架与前叉主体 | 各 1 个连通部分，非流形边和相邻面绕序冲突均为 0 |
| 指定静态相交 | 检查的 10 组表面交叉数均为 0 |
| 轮胎间隙采样 | 车架与后胎约 6.35 mm，车架与前胎约 35.19 mm，前叉与前胎约 8.92 mm |

用户确认的是外观。年份、具体版本、齿数、轮组规格、轴距和接口尺寸等仍有估算值。间隙按理想轮胎与网格顶点采样，未验证转向、踩踏、任意零件间的碰撞或装配公差。传动、螺栓、壶架等存在用于展示的搭接。整车不能据此判定为可打印实体。

## V1.0 打印派生

- [打印指南](docs/print-v1.md)汇总 8 个 STL、装配顺序、朝向、支撑、上色和复现方法。车长 190.00 mm，底座 170 × 36 × 7.3 mm。轮辐加粗、传动简化和插销配合仅用于摆件。
- 编辑文件为 [Propel-S-print-v1.blend](models/giant/propel-s/print/v1/Propel-S-print-v1.blend)，车型清单的 `assets.print` 指向 [装配预览 GLB](models/giant/propel-s/print/v1/Propel-S-print-v1.glb)。打印版预览采用独立的分件配色。第二版源 BLEND、贴图、检查报告和历史归档已核对。
- [网格与装配](models/giant/propel-s/print/v1/mesh-check.json)、[导出回读](models/giant/propel-s/print/v1/export-check.json)及[切片](models/giant/propel-s/print/v1/slice-check.json)报告均基于打印派生。8 件闭合且各为单连通正体积，28 对装配部件与 7 条抽样插装路径无表面相交。PrusaSlicer 2.9.8 用 0.4 mm 喷嘴逐件生成路径，前后轮均验证 12 个辐条扇区有同层挤出。
- 试印与实物配合待验证。轮轴销、插孔和轮托余量为几何值。切片数据对应验切配置，设备配置与耗材按实际打印调整。

## V1.0 展示派生

- [Propel-S-display-v1.glb](models/giant/propel-s/display/v1/Propel-S-display-v1.glb) 已登记到车型清单的 `assets.display`。9 张内嵌贴图保存紫银渐变、贴花、车架金属度与粗糙度，以及轮胎、把带等处的细纹。车架和前叉的清漆使用 glTF 清漆扩展。车体与定位点以外的棚景资源排除在导出之外。
- [展示说明](docs/display-v1.md)收录六个同机位回读渲染、烘焙方法及复现命令。核对了两侧 GIANT、PROPEL 顶部贴花、渐变和头管接合处。回读尺寸约为 1660 × 437.4 × 946.8 mm，轴距 980 mm。GLB 用米，后轴中心为原点，+Z 朝前轮、+Y 朝上、+X 朝骑行者左侧。
- [回读验证](models/giant/propel-s/display/v1/display-check.json)记录 10 个部件节点、7 个装配点、48 个图元批次和 617,706 个三角面。各组顶点与源场景对应顶点的最大距离低于 0.001 mm。[Khronos 校验](models/giant/propel-s/display/v1/gltf-validator.json)为 0 个错误、0 个警告。GLB 约 29.4 MB。手机实机帧率和移动网络加载时间待测。

## V1.0 网页预览 · PROPEL S

- [网页项目](web/)使用 Vue 3、Vite 和 Three.js，读取车型清单，默认显示原车紫银展示版，可切换打印版并下载所选 GLB。交互支持旋转、缩放、平移、四个预设视角、复位、自动旋转和全屏。两版在查看器内按轴定位点对齐，再各自取景。
- 页面样式由 [style.less](web/src/style.less) 维护。
- [网页启动与验证](docs/web-v1.md)记录命令和范围。生产构建通过。在 Chrome 159 桌面和 iPhone 13 仿真触屏核对了交互。两个下载文件的 SHA-256 与现有 GLB 一致。快速切换、失败后重试和全屏回退均已检查。
- V1 曾在当时的 Wi-Fi 局域网完成页面和两版 GLB 验证。重启命令见[局域网访问](docs/web-v1.md#局域网访问)。
- 下一步为打印实测和 3MF。手机实机兼容性与性能需在目标设备上测量。

后续路线为 V3 多品牌车型库、V4 配件装配与兼容性检查。

## GitHub Pages

[发布与仓库说明](docs/web-v1.md#github-pages)记录 GitHub Actions 构建与发布方式。Git 收录建模源文件、派生资源、脚本和网页工程。交付 ZIP 和拍摄参考素材保存在本地。
