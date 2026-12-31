# 公路自行车模型与配置器 · 项目协作规范

适用于本目录及子目录。用中文沟通和维护项目文档。开始工作前先读 [HANDOFF.md](HANDOFF.md) 确认当前版本、已通过的检查和本次任务边界，再按需查阅 [README.md](README.md) 与 [素材分析](docs/reference.md)。

## 保护已确认的外观

- 用户已确认 GIANT PROPEL S 第二版模型及紫银涂装。后续工作以此为基准，保留 [第二版归档](Propel-S-review-02.zip)。除非用户要求修改造型，否则打印加粗、减面、材质烘焙等处理都在派生副本上进行。
- 以 [整车侧视](previews/01-drive.png)、[涂装近景](previews/08-paint.png) 和 [头管近景](previews/09-junction.png) 复核外观。重点保护下管下缘至头管的圆弧、叉肩后缘、下碗组细缝以及 GIANT 末尾 T 的位置。旧版差异见 [局部对照](docs/junction.md)。
- 保留原始照片与视频。区分照片可见特征、建模估值和实测数据。遇到无法辨认的字样、零件型号或接口规格，记为待确认。仅在它们影响当前任务时提出具体测量或补拍需求。
- 按用户当前任务推进 V1.0。路线图只描述后续计划。未要求时不启动打印、网页、涂装编辑器、车型库或动态装配开发。

## 修改约定

1. **几何**。优先修改 [车型参数](models/giant/propel-s/model.json) 和 [生成脚本](scripts/build.py)。局部截面仍在脚本内。头管接合处由 `headset_section`、`down_stations`、`crown_sections` 和 `blades` 控制。手工改过的 BLEND 先另存，并记录无法随脚本重建的修改。
2. **坐标与接口**。后轴中心为原点，+X 朝前轮，+Y 朝骑行者左侧，+Z 朝上。配置和建模输入用毫米，生成网格时乘 0.001 转为米。保留部件 `part_id`、集合的 `mount` 属性及 `Mounts` 中的定位点。接口为 `null` 或 `verified: false` 时不得推定兼容。
3. **涂装**。保留 [factory 预设](models/giant/propel-s/paint/factory/paint.json)。新方案使用独立目录和配置，保持车架、前叉、座杆、轮圈材质可分别调整。`Artwork` UV 对应贴花图集，`Fade` UV 对应渐变遮罩。颜色、粗糙度、金属度和贴花位置由配置控制。避免将字标做成实体凸起。
4. **资源分层**。车型独立保存几何与清单，资源路径相对车型配置解析。展示版和打印版从同一确认模型派生，输出分开保存。只导出车体及任务需要的定位信息，排除 `Studio` 棚景。先验证资源可用，再填写 `assets.display` 和 `assets.print`。

## 复现与验证

在项目根目录执行。默认使用 macOS 的 Blender，可用 `BLENDER` 指定可执行文件。以下检查会写入 `docs/check.json`，需要保留原报告时在项目副本运行。

```bash
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
"$BLENDER" -b models/giant/propel-s/source/Propel-S.blend \
  --python-exit-code 1 -P scripts/check.py

# 从已有场景渲染带前缀的小样，避免覆盖确认图
PREFIX=trial- SIZE=50 SAMPLES=6 scripts/run.sh 01 08 09
```

下列操作会覆盖对应输出。仅在要重建的工作副本执行，先核对副本中是否有未保存到脚本的手工修改。

| 目的 | 命令 | 写入内容 |
| --- | --- | --- |
| 更新贴花轮廓或图集 | `python3 scripts/paint.py` | 预设内的图集、遮罩和布局，依赖 Pillow 及字体 |
| 仅重建场景 | `scripts/run.sh build` | 车型清单指定的 BLEND |
| 完整复核 | `SAMPLES=28 scripts/review.sh` | 重建 BLEND、重新打开检查、写报告和 9 张预览 |

- 几何变动后，重新打开保存的文件检查，并复核相关相机视图。涂装变动后同时查看左右侧、俯视和近景。检查失败时保留错误信息，不能用旧报告代表新结果。
- [静态检查](scripts/check.py) 针对当前车型、指定对象名和两张打包贴图。更换资源结构时同步更新检查依据。检查通过仅覆盖脚本列出的组合和静态姿态。
- 交接时更新 [HANDOFF.md](HANDOFF.md)，列明实际产物、验证方法、已知限制和未完成事项。变动了生成或运行方式时同步更新 README。保留历史归档，后续交付使用新文件名。
