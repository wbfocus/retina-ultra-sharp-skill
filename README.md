# 通用网页代码制图 · 2x/3x Retina 无损超清渲染 Skill (`retina-ultra-sharp-skill`)

> **适用任何「写 HTML/CSS/SVG/图表代码 + 无头浏览器截图生成图片」的场景**——无论是数据看板（ECharts / SVG / Canvas / Mermaid）、PPT/报告配图、产品海报、UI 截屏，还是 X / WordPress / 公众号 / 知乎封面与横幅——装上它，让每一次浏览器出图都**刀刻般锐利清晰、绝不发虚**。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776ab.svg)](requirements.txt)

---

## 成果实测对比（Before / After）

### 1. 专栏头图：0.82x 欠采样发虚 vs 2.05x Retina 无损 WebP

![0.82x 欠采样发虚 vs 2.05x Retina 无损对比](assets/01-banner-before-vs-after.webp)

### 2. 官网首屏实战效果：`2400×800` 轮播 + `960×520` 导航彩图卡

![2x Retina 官网首屏实机渲染效果](assets/02-homepage-retina-after.png)

### 3. 博客封面极简大字规范效果：`2400×1350` 无损 WebP

> 仅保留「超大主标题 + 单句胶囊副标题」，确保在信息流缩略图与手机端依然 1 秒看清。

![极简大字博客封面示例](assets/03-cover-minimal-giant-title.webp)

---

## 为什么绝大多数网页截图和 AI 生成配图都会“发虚”？

我们在多平台真实站点重构与自媒体运维中，排查总结出了 6 大高频发虚元凶：

1. **小图硬拉（`< 1.0x` 欠采样）**：按首页 `240×100` 小卡片出 `960×420` 的图，却在专栏页 `.page-cover`（`1170×373`）被浏览器拉到 **`0.82x`**，高分屏直接糊成一片；
2. **踩中 WordPress `2560px` 压缩红线**：原图宽超过 `2560px` 时，WP 会自动切出 `-scaled` 降采样副本；
3. **CSS 3D `perspective() rotateY()` 重采样模糊**：对包含小字的截图卡片套用 CSS 3D 透视变换，导致 GPU 在斜面上低阶双线性糊边；
4. **先出小位图再放大**：类似 `html2canvas` 在 `DPR=1` 光栅化后放大，字边产生半透明灰边；
5. **JPEG 有损蚊噪**：4:2:0 色度下采样涂抹渐变底上的锐利汉字边缘；
6. **宝塔 WAF 误拦截大体积二进制直传**：直接用原始 `image/webp` 作为 POST body 上传 REST API，文件内出现超过 800 个 `&` / `=` 字节触发「POST 参数数量超过 800」拦截。

---

## 核心能力与文件结构

```text
retina-ultra-sharp-skill/
├── SKILL.md                          # Agent Skill 核心工作流与 7 条清晰度铁律
├── README.md                         # 开源使用说明
├── LICENSE                           # MIT 开源协议
├── requirements.txt                  # Python 依赖（playwright + Pillow）
├── references/
│   ├── platform-specs.md             # X / WordPress / 公众号 / 知乎 尺寸与构图避让表
│   └── anti-blur-checklist.md        # 六大发虚与上传失效排雷清单
└── scripts/
    ├── render_retina.py              # HTML/SVG -> Playwright 2x/3x 原生重绘转无损 WebP/PNG
    └── audit_page_clarity.py         # 在线页面清晰度巡检门禁（检测 scale < 2.0x / -scaled / filter）
```

---

## 快速安装

### 1. 作为 Agent Skill 安装到项目或全局

直接克隆到你的项目 `.agents/skills/`（Antigravity）或 `.cursor/skills/` / `~/.claude/skills/` 目录即可自动发现激活：

```bash
git clone https://github.com/wbfocus/retina-ultra-sharp-skill.git .agents/skills/全平台超清配图-Retina渲染
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

---

## 命令行快速使用

### 1. 渲染 2x+ Retina 无损配图（`render_retina.py`）

```bash
# 使用预设规格（支持 accunion-slider / accunion-term / accunion-cover / x-cover / x-infographic / gzh-card / gzh-cover / zhihu-cover 等 10 种预设）
python scripts/render_retina.py banner.html -o banner.webp --preset accunion-term

# 自定义逻辑视口宽高 × device_scale_factor
python scripts/render_retina.py card.html -o out.webp --width 1200 --height 675 --scale 2

# 仅截取页面内指定元素（如公众号 #card 860px @ 3x = 2580px 宽）
python scripts/render_retina.py card.html -o info.webp --width 1280 --height 1000 --selector "#card" --scale 3
```

### 2. 在线页面清晰度自动巡检（`audit_page_clarity.py`）

```bash
# 桌面端（1440×900）检查所有可视图片是否满足 >= 2.0x Retina 像素密度
python scripts/audit_page_clarity.py --url "https://example.com/" --min-scale 2.0

# 手机端（390×844）模拟检查
python scripts/audit_page_clarity.py --url "https://example.com/" --mobile --min-scale 2.0
```

若发现任意可视图片存在 `scale < 2.0x`、`-scaled` 降采样或异常 `filter`，脚本将打印详细定位并以非零状态码退出，方便接入发布前 CI / 自检门禁。

---

## 博客封面设计极简原则

结合信息流缩略图与移动端真实阅读体验，推荐所有博客/专栏封面遵循：
- **只留「超大主标题 + 1 句核心小标题」**，严禁堆砌清单卡片、作者日期小字长条或过多角标；
- 主标题占满视觉重心（如 `2400×1350` 画布下 `90px+` 粗体），保证在 `261×182` 小缩略图里也能 1 秒看清。

---

## License

[MIT](LICENSE)
