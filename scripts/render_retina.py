#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨平台 2x+ Retina 超清无损配图渲染与安全上传工具。

核心特性：
1. Playwright 原生物理像素重绘（device_scale_factor >= 2），杜绝位图二次插值发虚；
2. 自动注入项目字体（HarmonyOS Sans SC / LXGW WenKai）+ 几何级抗锯齿，等待 document.fonts.ready；
3. PNG 缓冲区转数学无损 WebP（lossless=True, quality=100, method=6）或无损 PNG；
4. 自动校验 WordPress 2560px 阈值红线（防止触发 -scaled 降采样）；
5. 可选 `--upload-accunion` 通过标准 multipart/form-data 直传阿里云 OSS，绕过宝塔 WAF 二进制误报。
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import uuid
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

PRESETS: dict[str, tuple[int, int, int, str | None]] = {
    "accunion-slider": (1200, 400, 2, None),      # 2400x800 (2.05x on 1170px)
    "accunion-term": (1200, 440, 2, None),        # 2400x880 (2.05x on 1170x373 .page-cover)
    "accunion-card": (480, 260, 2, None),         # 960x520
    "accunion-banner": (1200, 240, 2, None),      # 2400x480
    "accunion-cover": (800, 600, 2, None),        # 1600x1200 (4:3 博客特色图)
    "x-cover": (1200, 480, 2, None),              # 2400x960 (5:2 X Articles 头图)
    "x-infographic": (1200, 675, 2, None),        # 2400x1350 (16:9 推文/长文配图)
    "gzh-card": (1280, 1000, 3, "#card"),         # #card 860px @ 3x = 2580px
    "gzh-cover": (900, 383, 2, None),             # 1800x766 (2.35:1)
    "zhihu-cover": (690, 280, 2, None),           # 1380x560 (2.46:1)
}


def find_repo_root(start: Path) -> Path | None:
    for p in [start, *start.parents]:
        if (p / ".agents").exists() or (p / ".git").exists():
            return p
    return None


def find_chrome_exe() -> str | None:
    env_path = os.environ.get("CHROME_PATH")
    if env_path and Path(env_path).exists():
        return env_path
    default_win = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if default_win.exists():
        return str(default_win)
    return None


def build_font_css(repo_root: Path | None) -> str:
    rules = [
        "* { -webkit-font-smoothing: antialiased !important; "
        "-moz-osx-font-smoothing: grayscale !important; "
        "text-rendering: geometricPrecision !important; }"
    ]
    if repo_root:
        fonts_dir = repo_root / "运营资料" / "素材库" / "字体"
        harmony = fonts_dir / "HarmonyOS_Sans_SC_Bold.ttf"
        wenkai = fonts_dir / "LxgwWenKai-Regular.ttf"
        if harmony.exists():
            rules.append(
                f'@font-face {{ font-family:"HarmonyOS Sans SC"; '
                f'src:url("{harmony.resolve().as_uri()}") format("truetype"); font-weight:700 900; }}'
            )
        if wenkai.exists():
            rules.append(
                f'@font-face {{ font-family:"LXGW WenKai"; '
                f'src:url("{wenkai.resolve().as_uri()}") format("truetype"); font-weight:400 700; }}'
            )
    return "\n".join(rules)


def render_html_retina(
    html_path: Path,
    out_path: Path,
    width: int,
    height: int,
    scale: int = 2,
    selector: str | None = None,
    fmt: str = "webp",
    max_kb: int = 0,
    keep_alpha: bool = False,
) -> tuple[Path, tuple[int, int]]:
    repo_root = find_repo_root(Path(__file__).resolve())
    font_css = build_font_css(repo_root)
    chrome_exe = find_chrome_exe()

    with sync_playwright() as p:
        launch_kw = {"headless": True}
        if chrome_exe:
            launch_kw["executable_path"] = chrome_exe
        browser = p.chromium.launch(**launch_kw)
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=scale,
        )
        page = ctx.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.add_style_tag(content=font_css)
        page.wait_for_timeout(300)
        try:
            page.evaluate("() => document.fonts.ready")
        except Exception:
            pass
        page.wait_for_timeout(200)

        if selector:
            loc = page.locator(selector)
            target = loc.first if loc.count() > 0 else page.locator("body")
            png_bytes = target.screenshot(type="png")
        else:
            png_bytes = page.screenshot(type="png")
        ctx.close()
        browser.close()

    im = Image.open(io.BytesIO(png_bytes))
    im = im.convert("RGBA" if keep_alpha else "RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fmt_lower = fmt.lower()
    if fmt_lower == "png":
        im.save(out_path, format="PNG", optimize=True)
        mode = f"{scale}x-lossless-png"
    else:
        im.save(out_path, format="WEBP", lossless=True, quality=100, method=6)
        mode = f"{scale}x-lossless-webp"
        if max_kb > 0 and out_path.stat().st_size > max_kb * 1024:
            for q in (98, 96, 94, 92):
                im.save(out_path, format="WEBP", lossless=False, quality=q, method=6)
                mode = f"{scale}x-webp-q{q}"
                if out_path.stat().st_size <= max_kb * 1024:
                    break

    kb = round(out_path.stat().st_size / 1024, 1)
    print(f"OK {out_path.name}: {im.size[0]}x{im.size[1]} ({mode}, {kb} KB)")
    if max(im.size) > 2560:
        print(
            f"WARN: max dimension {max(im.size)}px > 2560px; WordPress may auto-generate a '-scaled' downsampled copy unless threshold is disabled.",
            file=sys.stderr,
        )
    return out_path, im.size


def upload_accunion_multipart(file_path: Path) -> str:
    repo_root = find_repo_root(Path(__file__).resolve())
    if not repo_root:
        raise RuntimeError("Cannot locate repository root containing 自动化工具/AccUnion博客发布/wp_publish.py")
    acc_dir = repo_root / "自动化工具" / "AccUnion博客发布"
    if not (acc_dir / "wp_publish.py").exists():
        raise FileNotFoundError(f"Missing wp_publish.py under {acc_dir}")
    sys.path.insert(0, str(acc_dir))
    import wp_publish as wp  # type: ignore

    base, headers = wp.client()
    suffix = file_path.suffix.lower().lstrip(".")
    ct = "image/png" if suffix == "png" else "image/webp"
    bnd = "----RetinaBoundary" + uuid.uuid4().hex[:16]
    head = (
        f"--{bnd}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\r\n'
        f"Content-Type: {ct}\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{bnd}--\r\n".encode("utf-8")
    body = head + file_path.read_bytes() + tail

    req_headers = {
        "Authorization": headers["Authorization"],
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0",
        "Content-Type": f"multipart/form-data; boundary={bnd}",
        "Connection": "close",
    }
    st, res = wp.request_bytes("POST", f"{base}/wp-json/wp/v2/media", req_headers, body)
    if not isinstance(res, dict) or not res.get("source_url"):
        raise RuntimeError(f"Upload failed (status={st}): {str(res)[:400]}")
    print(f"UPLOADED id={res.get('id')} -> {res['source_url']}")
    return res["source_url"]


def main() -> int:
    ap = argparse.ArgumentParser(description="全平台 2x+ Retina 无损超清渲染工具")
    ap.add_argument("html", help="输入 HTML 文件路径")
    ap.add_argument("-o", "--output", required=True, help="输出图片路径 (.webp 或 .png)")
    ap.add_argument("--preset", choices=sorted(PRESETS.keys()), help="使用预设平台规格（会被显式宽高覆盖）")
    ap.add_argument("--width", type=int, help="逻辑视口宽度 (CSS px)")
    ap.add_argument("--height", type=int, help="逻辑视口高度 (CSS px)")
    ap.add_argument("--scale", type=int, help="device_scale_factor (默认 2)")
    ap.add_argument("--selector", help="只截取指定 CSS 选择器容器（如 #card）")
    ap.add_argument("--format", choices=["webp", "png"], default="webp", help="输出格式，默认 lossless webp")
    ap.add_argument("--max-kb", type=int, default=0, help="体积上限 KB（0 表示强制纯无损不降质）")
    ap.add_argument("--alpha", action="store_true", help="保留透明通道 RGBA（默认转 RGB 减小体积）")
    ap.add_argument("--upload-accunion", action="store_true", help="通过 multipart/form-data 直传 AccUnion OSS")
    args = ap.parse_args()

    w, h, sc, sel = 1200, 440, 2, None
    if args.preset:
        w, h, sc, sel = PRESETS[args.preset]
    if args.width:
        w = args.width
    if args.height:
        h = args.height
    if args.scale:
        sc = args.scale
    if args.selector:
        sel = args.selector

    out_path, _ = render_html_retina(
        Path(args.html),
        Path(args.output),
        width=w,
        height=h,
        scale=sc,
        selector=sel,
        fmt=args.format,
        max_kb=args.max_kb,
        keep_alpha=args.alpha,
    )
    if args.upload_accunion:
        upload_accunion_multipart(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

