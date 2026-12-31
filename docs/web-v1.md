# 公路车模型 · V1.0 网页预览

前端位于 [web/](../web/)，使用 Vue 3、Vite 和 Three.js。页面样式在 [style.less](../web/src/style.less)，由 Vite 编译。首次打开和刷新时默认加载 GIANT PROPEL S 展示版。页首的下载按钮获取当前选择的 GLB，并使用原文件名保存。

## 启动与构建

在项目根目录使用 Node.js 22.12+ 或 20.19+ 运行。

```bash
npm --prefix web ci
npm --prefix web run dev
npm --prefix web run build
npm --prefix web run preview
```

开发地址默认为 [http://localhost:5173](http://localhost:5173)，生产预览默认为 [http://localhost:4173](http://localhost:4173)。正式部署时将 `web/dist/` 作为静态目录。构建产物使用相对资源 URL，支持部署到站点子目录。

## 局域网访问

当前可在同一局域网内打开 [http://192.168.15.31:4173/](http://192.168.15.31:4173/)。服务使用生产构建目录。Mac 保持联网且预览进程运行时，其他设备可访问。Wi-Fi 地址发生变化后，在项目根目录用当前地址重新启动。

```bash
npm --prefix web run preview -- --host "$(ipconfig getifaddr en0)" --port 4173 --strictPort
```

此命令使用本机 Wi-Fi 接口 `en0`。如果改用有线网络，将其替换为实际联网的接口名。

## 使用

| 品牌 | 型号 | 网页可选版本 |
| --- | --- | --- |
| GIANT | [PROPEL S](../models/giant/propel-s/model.json) | 原车紫银展示版、含底座的 190 mm 打印版 |
| Liv | [EnviLiv · 独角兽](../models/giant/enviliv-unicorn/model.json) | 珍珠白与拉丝银展示版 |

「品牌」会选择该品牌下的第一款车。「型号」按品牌分组，可直接跨品牌切换，品牌框会同步更新。切换车型时默认选中展示版，停止自动旋转并回到前斜视。独角兽无打印选项，尺码未确认，标题旁显示昵称。

- 桌面左键拖动旋转，滚轮缩放，右键拖动平移。聚焦画布后可用方向键平移。
- 触屏单指拖动旋转，双指捏合缩放，双指同向拖动平移。画布外可正常滚动页面。
- 四个预设为前斜视、传动侧、左侧及俯视。复位回到前斜视并停止自动旋转。视窗内有缩放和全屏按钮。浏览器拒绝或不支持原生全屏时，使用铺满当前视口的模式。

## 资源与验证

[车型读取逻辑](../web/src/models.js)通过 Vite 扫描 `models/*/*/model.json`，仅收录具有 `assets.display` 的车型。按各自清单的相对路径查找 `display/` 或 `print/` 下的 GLB，跳过空版本。缩略图采用车型目录的 `display/*/preview/01-drive.png` 或项目根目录的 `previews/01-drive.png`，由 `thumbnail` 指定。下载和预览使用同一个 URL。品牌取自 `brand`，型号由 `family`、已知尺码和昵称构成。

[页面](../web/src/App.vue)在换车时切换缩略图和下载目标。[查看器](../web/src/viewer.js)按前后轴定位点统一朝向，加载时取消上一个请求，丢弃迟到的解析结果。更换完成后释放旧网格和纹理。

| 验证环境 | 结果 |
| --- | --- |
| 双车型切换 | 桌面及移动模拟均验证品牌与型号双向切换、从打印版切入独角兽、切回展示版、刷新恢复默认车型。独角兽仅有展示版，失败重试与慢请求切回通过 |
| Chrome 159，1440 × 960 桌面 | 默认展示版、两版切换、鼠标旋转／缩放／平移、键盘平移、缩放按钮、四个预设、复位、自动旋转、原生全屏及退出均通过 |
| 同一浏览器的 iPhone 13 仿真，390 × 844 触控视口 | 通过实际触控事件验证单指旋转、双指缩放及双指平移，切换两版均通过。验证浏览器缺少原生全屏时的进出操作，并检查 320 px 下无页面横向溢出 |
| 加载与回退 | 模拟慢请求后快速切回展示版，旧请求未覆盖当前选择。模拟打印版网络故障后可重试。禁用 WebGL 时保留确认图和下载入口 |
| 生产构建及下载 | Vite 生产构建及子目录部署检查通过，三个浏览器下载文件的名称和 SHA-256 均与原 GLB 一致。普通桌面和触控流程无浏览器脚本错误或警告 |

PROPEL S 展示版约 29.4 MB，打印版约 10.8 MB，独角兽展示版约 7.96 MB。页面只请求所选版本，切换成功后释放上一版的纹理与网格。上述触控验证为浏览器仿真，手机实机帧率、移动网络加载时间及 Safari 实机兼容性待测。

交互 API 见 [Three.js OrbitControls](https://threejs.org/docs/pages/OrbitControls.html) 和 [Vite 静态资源指南](https://vite.dev/guide/assets)。

## GitHub Pages

[部署工作流](../.github/workflows/pages.yml)在 `main` 有提交时构建 `web/dist/` 并发布，也支持在 Actions 中手动运行。仓库 [Pages 设置](https://github.com/Sunday-web/bicycle-model/settings/pages)的发布来源为 GitHub Actions。使用相对资源路径，以便在 `/bicycle-model/` 加载模型与样式。

三份交付 ZIP 和拍摄参考素材保存在本地工作区，Git 由根目录的 `.gitignore` 排除这些文件。两款车的可编辑 BLEND、三份 GLB、打印 STL、发布所需预览图和网页工程随仓库提交。Pages 发布构建目录中的网页和网页预览资源。
