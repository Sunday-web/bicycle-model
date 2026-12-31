# GIANT PROPEL S · V1.0 打印版

整车长 **190.00 mm**，轴距 112.17 mm。底座为 **170 × 36 × 7.3 mm**，含轮托。车体按第二版 BLEND 缩放到 11.4458%，沿用整车姿态和装配基准。打印件把轮胎与轮辋做成一体，每轮保留 12 根加粗辐条。简化后的齿盘、链条、曲柄和脚踏并入车架。车把和座杆各带定位销，座杆与座垫合为一件。打印预览采用紫色车架和深色部件，供上色参考。

[编辑 BLEND](../models/giant/propel-s/print/v1/Propel-S-print-v1.blend) · [装配预览 GLB](../models/giant/propel-s/print/v1/Propel-S-print-v1.glb)

![装配后的打印版摆件](../models/giant/propel-s/print/v1/assembly.png)

## 分件与打印方向

STL 以毫米导出，已排好朝向，底面为 Z = 0。切片器按 100% 导入即可。验切配置使用 0.4 mm 喷嘴、0.16 mm 层高、0.20 mm 首层、0.45 mm 线宽、3 道周壁、15% 填充和 220 × 220 mm 虚拟热床。带支撑的零件用 3 mm 裙边（brim），支撑阈值 35°，顶面接触距离 0.20 mm。轮轴销使用 2 mm brim。

| STL | 打印方向 | 支撑 |
| --- | --- | --- |
| [车架、前叉与传动](../models/giant/propel-s/print/v1/stl/frame.stl) | 侧放，传动侧朝上 | 开启 |
| [前轮](../models/giant/propel-s/print/v1/stl/front-wheel.stl)、[后轮](../models/giant/propel-s/print/v1/stl/rear-wheel.stl) | 平放，轮轴方向竖直 | 开启，托住轮辋和辐条 |
| [车把](../models/giant/propel-s/print/v1/stl/cockpit.stl)、[座杆与座垫](../models/giant/propel-s/print/v1/stl/saddle-seatpost.stl) | 按装配姿态朝上，插销端朝下 | 开启 |
| [前轮轴销](../models/giant/propel-s/print/v1/stl/front-axle.stl)、[后轮轴销](../models/giant/propel-s/print/v1/stl/rear-axle.stl) | 法兰朝下，短销装前轮 | 关闭 |
| [双轮托底座](../models/giant/propel-s/print/v1/stl/base.stl) | 平放 | 关闭 |

## 装配与上色

1. 去掉支撑和 brim，清理轴孔、插座、轮托及接合面。拆轮辐支撑时托住轮辋，分段去除。先干装，按成件情况修去毛边。
2. 从开口下方把前后轮移入叉脚，分别从传动侧插入轴销。孔径为 2.76 mm，销轴直径为 2.22 mm，名义直径间隙 0.54 mm。
3. 沿头管、座管轴线插入车把和座杆。车把与座杆销孔各留 0.52 mm 名义直径间隙。干装后可点胶固定车把、座杆和轮轴销。
4. 将整车竖直放入底座。轮托槽宽 4.30 mm。分件喷涂可用紫色车架、深色车把和轮组、金属色轮轴端面，孔销及轮托接触面留空，避免漆膜占用配合余量。

## 验证记录

- [网格与装配报告](../models/giant/propel-s/print/v1/mesh-check.json)记录八件各为单连通闭合网格、法线朝外，28 个装配零件对及 7 条抽样插装路径无表面相交。抽检横向实体厚度中，两轮每根辐条中段约 2.03 mm，后上叉约 1.47 mm，后下叉约 2.23 mm，前叉腿约 2.34 mm。沿插装方向离散取样，厚度也仅覆盖报告列出的截面。
- [导出回读报告](../models/giant/propel-s/print/v1/export-check.json)记录重新打开 BLEND 后回读 GLB 和 8 个 STL 的结果。GLB 含 8 个网格与 7 个装配点，车长 190.00 mm。STL 校验尺寸、三角面绕序、闭合和正体积。
- [切片报告](../models/giant/propel-s/print/v1/slice-check.json)记录 PrusaSlicer 2.9.8 对最终 STL 逐件生成的路径。8 件均有模型周壁路径。前后轮各自存在同一层横跨半径 18 mm 处全部 12 个辐条扇区的模型挤出路径。报告含 STL SHA-256、模型层数和分类型挤出统计。G-code 供验证时临时使用，实际打印按目标机器和耗材重新切片。
- 实际试印、去支撑后的表面和装配手感待验证。底座和打印接口为此摆件专用尺寸。

## 复现

在项目根目录执行。通过 `PROPEL_PRINT_OUT` 可在任意绝对路径验证新派生。生成脚本核对源 BLEND 的 SHA-256，并保存到指定打印目录。第二条命令只在临时进程中回读资产并写报告。

```bash
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$(mktemp -d)"
PROPEL_PRINT_OUT="$OUT" "$BLENDER" -b models/giant/propel-s/source/Propel-S.blend \
  --python-exit-code 1 -P scripts/build_print.py
"$BLENDER" -b "$OUT/Propel-S-print-v1.blend" \
  --python-exit-code 1 -P scripts/check_print_exports.py
python3 scripts/check_print_slice.py --directory "$OUT" \
  --slicer /Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer
```

PrusaSlicer CLI 下载及安装说明见 [PrusaSlicer 项目](https://github.com/prusa3d/PrusaSlicer)。
