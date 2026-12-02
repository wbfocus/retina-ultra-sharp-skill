# 六大配图发虚与上传失效排雷清单

| 编号 | 典型症状 | 真实根因 | 根治做法 |
| :--- | :--- | :--- | :--- |
| **01** | 首页小卡片清楚，点进专栏/大图页就发糊 | 按小卡片尺寸（如 `960×420`）出图，但在全宽 `.page-cover`（`1170×373`）被浏览器拉伸至 **`0.82x` 欠采样** | 按目标最大容器宽度 × `2` 出图（`2400×880`），保证所有呈现位均 **`scale >= 2.0x`** |
| **02** | 原图传了 3000px+，前台却还是模糊/体积反而怪 | 触发 WordPress **Big Image Threshold（默认 `2560px`）**，WP 用 GD/Imagick 自动生成 `-scaled` 降采样图 | 上传 WP 的全宽横幅/头图长边统一锁在 **`2400px`（严格 `<= 2560px`）**，跳过 `-scaled` |
| **03** | 整图清晰但中间嵌的小白卡片/截图文字发糊 | 对嵌图卡片用了 **CSS 3D `perspective() rotateY()`**，GPU 在透视斜面上进行低阶双线性/mipmap 采样；或小窗强塞高密度位图 | 改用 **2D 轻倾（`rotate(±1.5deg)`）或纯正交卡片**，看板内部改写**原生 HTML+SVG**，渲染即真矢量 |
| **04** | 页面内用 `html2canvas` 截图不如 Playwright 清晰 | `html2canvas` 在 DPR=1 上先把画布光栅化再放大，边缘出现灰边与锯齿 | 统一由 headless Chromium Playwright 设定 `device_scale_factor=2` 或 `3` **直接重绘整页** |
| **05** | 渐变背景上的白字、小图标周围一圈麻点（蚊噪） | 使用 JPEG 有损压缩或 `< 90` 质量 WebP，4:2:0 色度下采样把锐利汉字边缘压糊 | 统一 **PNG 截图转无损 WebP（`lossless=True, quality=100, method=6`）** |
| **06** | REST API 批量传大图突然报错 `RemoteDisconnected` 或返回空白/HTML | 直接把原始 `image/webp` 二进制作为 POST body 发送，内容字节流中出现超过 800 个 `&`/`=` 触发**宝塔免费 WAF「参数太多」拦截**并短暂封禁 | 上传 REST 接口一律封装标准 **`multipart/form-data`**（带 boundary 文本头 + 1s+ 请求间隔 + `Connection: close`） |

