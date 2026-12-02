#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全站页面配图 Retina 清晰度自动审计脚本。

用于上线前/上线后扫描任意网页：
- 自动滚动全页触发懒加载（支持 --mobile 390x844 模拟移动端）；
- 采集每张可视图片的 dispW×dispH、natW×natH、像素倍率 scale = natW/dispW、CSS filter；
- 检出欠采样/发虚图片（scale < min_scale）、WP '-scaled' 自动降采样及意外模糊滤镜；
- 存在不合规图片时返回非零退出码（配合 --min-scale）。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def find_chrome_exe() -> str | None:
    env_path = os.environ.get("CHROME_PATH")
    if env_path and Path(env_path).exists():
        return env_path
    default_win = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if default_win.exists():
        return str(default_win)
    return None


def audit_urls(
    urls: list[str],
    width: int = 1440,
    height: int = 900,
    min_scale: float = 2.0,
    min_disp_w: int = 80,
    ignore_substrings: tuple[str, ...] = ("avatar", "thumbnail.svg", "qr", "ercode"),
) -> int:
    chrome_exe = find_chrome_exe()
    failures = 0

    with sync_playwright() as p:
        launch_kw = {"headless": True}
        if chrome_exe:
            launch_kw["executable_path"] = chrome_exe
        browser = p.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": width, "height": height}, ignore_https_errors=True)
        page = ctx.new_page()

        for url in urls:
            print(f"\n=== AUDIT {url} ({width}x{height}) ===")
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(2500)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1200)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(600)

            imgs = page.evaluate(
                """(minDispW) => {
                return Array.from(document.querySelectorAll('img')).map(img => {
                    const r = img.getBoundingClientRect();
                    const cs = getComputedStyle(img);
                    let hidden = cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') === 0 || r.right <= 0 || r.left >= window.innerWidth;
                    for (let el = img; el; el = el.parentElement) {
                        const pcs = getComputedStyle(el);
                        if (pcs.display === 'none' || pcs.visibility === 'hidden' || parseFloat(pcs.opacity || '1') === 0) {
                            hidden = true;
                            break;
                        }
                    }
                    return {
                        src: img.currentSrc || img.src || img.getAttribute('data-src') || '',
                        pCls: img.parentElement ? (img.parentElement.className || '') : '',
                        natW: img.naturalWidth,
                        natH: img.naturalHeight,
                        dispW: Math.round(r.width),
                        dispH: Math.round(r.height),
                        filter: cs.filter,
                        hidden,
                    };
                }).filter(x => !x.hidden && x.dispW > minDispW && x.src);
            }""",
                min_disp_w,
            )

            seen = set()
            for im in imgs:
                src = im["src"]
                low = src.lower()
                if any(k in low for k in ignore_substrings):
                    continue
                key = (im["dispW"], im["dispH"], src)
                if key in seen:
                    continue
                seen.add(key)

                scale = round(im["natW"] / im["dispW"], 2) if im["dispW"] else 0.0
                fname = src.split("/")[-1].split("?")[0]
                issues = []
                if im["natW"] == 0:
                    issues.append("UNLOADED")
                elif scale < min_scale:
                    issues.append(f"LOW_SCALE<{min_scale}x")
                if "-scaled" in low:
                    issues.append("WP_SCALED")
                if im["filter"] not in ("none", ""):
                    issues.append(f"FILTER={im['filter']}")

                status = "FAIL" if issues else "PASS"
                if issues:
                    failures += 1
                tag = f" [{' '.join(issues)}]" if issues else ""
                print(
                    f"  [{status}]{tag} disp={im['dispW']}x{im['dispH']} "
                    f"nat={im['natW']}x{im['natH']} (scale={scale}x) filter={im['filter']} | {fname}"
                )

        ctx.close()
        browser.close()

    print(f"\nAudit complete: {failures} issue(s) found (threshold >= {min_scale}x).")
    return 2 if failures > 0 else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="全站图片 Retina 清晰度在线巡检脚本")
    ap.add_argument("--url", nargs="+", required=True, help="一个或多个待检测网页 URL")
    ap.add_argument("--mobile", action="store_true", help="使用 390x844 手机端视口检测")
    ap.add_argument("--min-scale", type=float, default=2.0, help="最低 Retina 像素倍率，默认 2.0")
    ap.add_argument("--min-disp-w", type=int, default=80, help="忽略小图标的最小展示宽度，默认 80px")
    args = ap.parse_args()

    w, h = (390, 844) if args.mobile else (1440, 900)
    return audit_urls(args.url, width=w, height=h, min_scale=args.min_scale, min_disp_w=args.min_disp_w)


if __name__ == "__main__":
    raise SystemExit(main())
