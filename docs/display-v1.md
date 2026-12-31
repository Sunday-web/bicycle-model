# GIANT PROPEL S · V1.0 展示版

[下载展示 GLB](../models/giant/propel-s/display/v1/Propel-S-display-v1.glb) · [烘焙记录](../models/giant/propel-s/display/v1/bake.json) · [回读验证](../models/giant/propel-s/display/v1/display-check.json) · [Khronos 校验](../models/giant/propel-s/display/v1/gltf-validator.json)

![从展示 GLB 回读渲染的传动侧](../models/giant/propel-s/display/v1/preview/01-drive.png)

## 外观与资源

- 源场景的 Artwork 贴花和 Fade 渐变烘焙到展示材质。车架使用 4096 × 4096 的基础色及金属度／粗糙度贴图，前叉基础色使用 2048 × 2048。曲柄、拨链器和手变的贴花另外烘焙，轮胎、手变胶套及把带的细纹使用切线空间法线贴图。9 张 PNG 均嵌在 GLB 内。
- KHR_materials_clearcoat 保存车架和前叉的清漆参数。预览图使用确认场景的相机和灯光。实时查看器中的高光与反射取决于环境和光照。
- 随原场景尺度导出。车长 1660 mm，轴距 980 mm，来源仍为照片拟合。GLB 以米为单位，后轴中心为原点，+Z 朝前轮、+Y 朝上、+X 朝骑行者左侧。
- 10 个部件节点保留原 part_id 和对应 mount，节点原点位于对应安装点。GLB 另含 7 个可单独读取的 mount.* 定位点，其方向也与源场景一致。车架、前叉、座杆和轮圈各用独立材质。导出范围为车体与定位点。
- 915 个源车体对象按装配组和材质导出为 10 个网格节点与 48 个图元批次，保留倒角、加权法线与 617,706 个三角面。GLB 约 29.4 MB，移动端帧率和加载时间将在网页阶段测量。

## 验证

回读后按确认版的相机和灯光复核 [传动侧](../models/giant/propel-s/display/v1/preview/01-drive.png)、[左侧碟刹](../models/giant/propel-s/display/v1/preview/03-disc.png)、[俯视](../models/giant/propel-s/display/v1/preview/04-overhead.png)、[传动近景](../models/giant/propel-s/display/v1/preview/06-transmission.png)、[涂装近景](../models/giant/propel-s/display/v1/preview/08-paint.png)和[头管近景](../models/giant/propel-s/display/v1/preview/09-junction.png)。对照重点为两侧 GIANT 白字、字标末尾 T、上管紫银渐变、PROPEL 顶部贴花、下管至头管的圆弧、叉肩后缘和下碗组细缝。

Khronos Validator 报告为 0 个错误、0 个警告。Blender 回读逐组核对三角面数、顶点位置和包围盒，并核对部件原点、装配点的坐标与朝向、9 张内嵌贴图的通道与分辨率。

## 复现

在项目根目录执行。将 xatlas 安装到 Blender Python 对应的临时目录。以下命令用于本机 Blender 5.3.1 的 CPython 3.13 和 macOS arm64。导出及报告写入临时目录，预览相机可通过逗号分隔的环境变量选择。

```bash
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$(mktemp -d)"
python3 -m pip install --target "$OUT/python" --only-binary=:all: \
  --platform macosx_11_0_arm64 --python-version 3.13 --implementation cp \
  --abi cp313 --no-deps xatlas==0.0.11
PYTHONPATH="$OUT/python" PROPEL_DISPLAY_OUT="$OUT" \
  "$BLENDER" --python-use-system-env -b models/giant/propel-s/source/Propel-S.blend \
  --python-exit-code 1 -P scripts/build_display.py
PROPEL_DISPLAY_OUT="$OUT" \
  PROPEL_DISPLAY_VIEWS=01-drive,03-disc,04-overhead,06-transmission,08-paint,09-junction \
  "$BLENDER" -b models/giant/propel-s/source/Propel-S.blend \
  --python-exit-code 1 -P scripts/check_display.py
```

格式和工具版本见 [Khronos glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)、[Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator)和 [xatlas Python 绑定](https://github.com/mworchel/xatlas-python)。
