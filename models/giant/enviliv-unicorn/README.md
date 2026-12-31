# Liv EnviLiv「独角兽」· 网页展示版 1.0

本文引用的原始参考照片保存在本地工作区。

[下载 GLB](display/v1/EnviLiv-Unicorn.glb) · [打开 Blender 场景](source/EnviLiv-Unicorn.blend) · [车型清单](model.json) · [涂装参数](paint/factory/paint.json)

![传动侧](display/v1/preview/01-drive.png)

[前斜视](display/v1/preview/02-quarter.png) · [碟刹侧](display/v1/preview/03-left.png) · [俯视](display/v1/preview/04-top.png) · [车头](display/v1/preview/05-head.png) · [传动](display/v1/preview/06-detail.png) · [车漆](display/v1/preview/07-pearl.png)

## 参考与取舍

- 素材目录名为 giant-独角兽。根据[整车图](references/IMG_0672.JPG)的 Liv 标识和[上管近景](references/IMG_0675.JPG)的 ENVILIV 字样，在 GIANT 目录下以 Liv EnviLiv 建档。另存了 [0673](references/IMG_0673.JPG)、[0674](references/IMG_0674.JPG) 和[细节长图](references/IMG_0676.JPG)。
- 单独放样了低跨高车架、下沉后上叉、前叉、座杆与弯把，传动侧曲柄水平朝前。按照片保留脚踏安装孔、水壶架螺丝，未加装脚踏、水壶架和码表座。
- 珍珠白底漆、银色 Liv、后下叉金线、SLR 2 与 105 标记按照片拟合。银色随环境光变化，拉丝用明暗纹理近似。反侧位置、轮胎小字、认证贴、警示贴及零件内部结构为简化表达，细字和确切型号待确认。
- 用轮外径约 680 mm 拟合轴距约 974 mm。管型、曲柄长度、辐条数、齿数和把宽均为建模参数。年份、尺码、具体配置等级与装配接口未核实，维持空值。请勿据此选购配件或制作实车。

## 网页接入

直接向 Three.js 的 GLTFLoader 传入相对车型清单解析的 `assets.display` 地址。GLB 自带两张 2048 × 2048 PNG，无外部贴图、灯光、棚景、动画或额外解码器依赖。建议使用环境光照贴图展示金属字标。读取版本列表时过滤空路径，本车型 `assets.print` 为空。

| 项目 | 约定 |
| --- | --- |
| 标识 | `giant.liv.enviliv.unicorn`，版本 `1.0-display`，预设 `factory` |
| 坐标 | 后轴中心为原点。配置以毫米计，Blender 的 +X 朝前、+Y 朝左、+Z 朝上。GLB 使用米，+Z 朝前、+X 朝左、+Y 朝上 |
| 结构 | 872 个源对象按 10 个部件合并，保留 `part_id`、`mount` 和 7 个安装点。前后轮中心由 `mount.frontAxle`、`mount.origin` 指定 |
| 材质 | `Artwork` UV 对应 TEXCOORD_0。artwork.png 为 sRGB 基础色，finish.png 的 G 通道是粗糙度、B 通道是金属度。白漆使用 KHR_materials_clearcoat |
| 传输 | 约 7.96 MB，313,018 个三角面，47 个图元，17 种材质 |

## 重建与验证

在项目或解压目录根部运行。命令会重写本车型对应文件，手工修改请先另存。已有 BLEND 可从检查步骤开始。macOS 使用 Blender 5.3.1。仅重绘图集时需要 Python 3、Pillow 及系统附加字体 Arial、Times New Roman。

```bash
set -e
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
M=models/giant/enviliv-unicorn
S="$M/source/EnviLiv-Unicorn.blend"
mkdir -p "$M/source" "$M/display/v1"

# 可选，按独立预设重建图集和源场景
python3 scripts/unicorn/paint.py
"$B" -b --factory-startup --python-exit-code 1 -P scripts/unicorn/build.py

# 重开场景，检查后导出，再从 GLB 回读渲染
"$B" -b "$S" --python-exit-code 1 -P scripts/unicorn/check.py
"$B" -b "$S" --python-exit-code 1 -P scripts/unicorn/export.py
UNICORN_DISPLAY_VIEWS=01-drive,02-quarter,03-left,04-top,05-head,06-detail,07-pearl \
  "$B" -b "$S" --python-exit-code 1 -P scripts/unicorn/verify.py

# 独立安装校验工具，不改变前端依赖
TOOLS="$(mktemp -d)"
npm install --prefix "$TOOLS" gltf-validator@2.0.0-dev.3.10
NODE_PATH="$TOOLS/node_modules" node scripts/unicorn/validate.cjs
```

- [源场景检查](display/v1/mesh-check.json)覆盖车架和前叉的连通性、边及绕向、10 组静态相交及轮胎间隙抽样。没有验证运动包络或打印适用性。
- [GLB 回读](display/v1/display-check.json)核对源文件哈希、部件顶点、三角面数、边界、装配点和材质通道。七张预览来自回读模型。[Khronos 报告](display/v1/gltf-validator.json)记录格式检查结果。
- [浏览器记录](display/v1/browser-check.json)来自现有网页的临时副本，仅切换资源和显示文案。Chrome 桌面和移动模拟各测试四个视图并核对下载字节。此项独立于上述脚本，重新导出后应按 SHA-256 区分测试记录。尚未在手机实机测帧率。
