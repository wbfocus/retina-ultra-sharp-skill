---
name: 全平台超清配图-Retina渲染
description: >-
  通用「HTML/CSS/SVG 网页代码写图 + 无头浏览器（Playwright / Puppeteer / Chromium）截图出图」Retina 2x/3x 超清锐利渲染与防发虚引擎。凡是在任何场景下通过写网页代码渲染生成图片、图表（ECharts / SVG / Mermaid / Canvas）、信息图、海报、数据看板、PPT配图、UI 截屏、X / 博客 / 公众号 / 知乎封面与横幅，或排查截图发虚、文字锯齿、位图拉伸、WordPress `-scaled` 降采样、CSS 3D 糊边时，一律默认调用此技能，确保输出图片刀刻般锐利清晰不发虚。
---

# 通用网页代码制图 · 2x/3x Retina 无损超清渲染引擎

**核心定位**：只要你准备用「写 HTML/CSS/SVG/图表代码 + 无头浏览器截图」的方式来生产任何图片——无论是数据可视化看板（ECharts / Chart.js / SVG）、产品架构图、宣传海报、UI 截屏、长图文还是 X / 博客 / 公众号 / 知乎配图——本技能都能确保成图达到 **2x/3x Retina 物理像素原生清晰度，零插值发虚、零字体毛边、数学无损直出**。

详细平台尺寸与排雷清单：
- 各平台黄金宽高比与物理分辨率规范：[references/platform-specs.md](references/platform-specs.md)
- 六大发虚根因与防踩坑对照表：[references/anti-blur-checklist.md](references/anti-blur-checklist.md)

---

## 一、核心铁律（零妥协）

1. **物理像素原生重绘，严禁位图插值放大**：一律由 Playwright 设定 `device_scale_factor >= 2`（小屏信息图卡片可设 `3`）在超大物理画布上直接光栅化文本与 SVG，禁止生成小图后用 Pillow `resize` 或靠浏览器 CSS 硬拉。
2. **输出像素密度 `scale >= 2.0x`**：最终输出宽/高必须达到前端最大展示容器宽度的 **2 倍以上**（例如 1170px 全宽容器至少输出 **`2400px`**）。
3. **WordPress 2560px 红线（防 `-scaled`）**：发往 WordPress 媒体库的横幅/头图/封面，**长边严格控制在 `<= 2400px`（`<= 2560px`）**，防止 WP 自动触发 Big Image Threshold 生成 `-scaled` 二次压缩副本。
4. **数学无损 WebP 优先**：渲染走 PNG 无损缓冲转 `WEBP (lossless=True, quality=100, method=6)`，文字/矢量图零蚊噪、零色度下采样；含大面积实拍照片导致体积超限时，再按 `Q98 → Q96 → Q94` 阶梯降档（`subsampling=0`），绝不使用 `< 90` 有损压缩压字图。
5. **禁绝 CSS 3D 透视模糊**：图内嵌卡片/看板一律采用平面或轻量 2D 旋转（如 `rotate(-2deg)`）+ 原生 HTML/SVG 矢量组件，**严禁对包含文字的截图容器使用 `perspective(...) rotateY(...)` CSS 3D 变换**，避免 GPU 双线性/mipmap 糊边。
6. **字体与平滑门禁**：渲染脚本必须注入项目标准字体（`HarmonyOS_Sans_SC_Bold.ttf` + `LxgwWenKai-Regular.ttf`）、开启 `-webkit-font-smoothing: antialiased; text-rendering: geometricPrecision;`，并强制 `await document.fonts.ready`。
7. **防 WAF 二进制直传**：向托管在宝塔面板的 WordPress 上传较大 WebP/PNG 时，**必须使用 `multipart/form-data`**，禁止原始二进制体 POST，避免触发宝塔 WAF「参数太多（>800）」误杀。

---

## 二、标准 4 步执行闭环

### 1. 选定平台目标规格
先查阅 [references/platform-specs.md](references/platform-specs.md)，确认目标平台对应的 CSS 视口宽高、`device_scale_factor` 与避让留白区（例如子比分类页 `.page-cover` 底部左下方会叠加白色标题和简介，需留出暗色遮罩与安全高度）。

### 2. 一键渲染 2x+ Retina 无损成品
调用脚本 [scripts/render_retina.py](scripts/render_retina.py) 完成 HTML/SVG 到超清无损 WebP/PNG 的原生重绘：

```powershell
# 示例 A：渲染 2400x880（1200x440 @ 2x）官网专栏头图（自动安全上限 <= 2560px）
python scripts/render_retina.py card.html -o term_cover.webp --width 1200 --height 440 --scale 2

# 示例 B：渲染 860px 卡片 @ 3x（= 2580px，适配公众号/X长文信息图），按 #card 选择器裁切
python scripts/render_retina.py card.html -o info.webp --width 1280 --height 960 --selector "#card" --scale 3

# 示例 C：渲染官网配图并通过 multipart/form-data 直传 WordPress/OSS 图床
python scripts/render_retina.py banner.html -o banner.webp --width 1200 --height 400 --scale 2 --upload-accunion
```

### 3. 肉眼验图门禁（强制）
输出图落盘后，**必须立即用 `read_file` 打开检查**，确认：
- 汉字、英文数字与 SVG 线条刀刻般锐利、无毛边；
- 无文字折行溢出、无叠加遮挡、无 CSS 3D 重采样发糊；
- 最终像素尺寸 `natW` 未超 WP 2560px 红线（Web 目标场景）。

### 4. 上线页面清晰度巡检（Web 场景必跑）
图片挂载到官网、博客或专栏页面后，运行 [scripts/audit_page_clarity.py](scripts/audit_page_clarity.py) 实测真实浏览器渲染的 `dispW×dispH`、`natW×natH`、`scale = natW/dispW` 与 CSS `filter`：

```powershell
python scripts/audit_page_clarity.py --url "https://example.com/" "https://example.com/category/skills" --min-scale 2.0
```

凡出现以下任一项即判定 **未通过验收**，须排查并重出：
- 展示宽度 `dispW > 80` 且 `scale < 2.0x`（被拉伸或缩略图不够清晰）；
- 图链包含 `-scaled`、`150x150` 等异常降采样；
- `filter != none`（除轮播切换瞬态外）。

