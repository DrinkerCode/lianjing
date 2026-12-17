# -*- coding: utf-8 -*-
"""把 dist/ 的产物内联成单文件 HTML，便于直接双击预览。

不改动工程本身：只有预览文件会把 CSS / JS / 三张公式样本内联进去。
"""
from __future__ import annotations

import base64
import mimetypes
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"
DIST = APP / "dist"
OUT = Path(__file__).resolve().parents[1] / "帘镜-界面预览.html"


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> None:
    html = (DIST / "index.html").read_text(encoding="utf-8")

    css_links = re.findall(r'<link rel="stylesheet"[^>]*href="([^"]+)"[^>]*>', html)
    css = ""
    for href in css_links:
        css += (DIST / href.lstrip("./")).read_text(encoding="utf-8") + "\n"
    html = re.sub(r'<link rel="stylesheet"[^>]*>', "", html)
    html = html.replace("</head>", f"<style>\n{css}</style>\n</head>")

    scripts = re.findall(r'<script type="module"[^>]*src="([^"]+)"[^>]*></script>', html)
    js = ""
    for src in scripts:
        js += (DIST / src.lstrip("./")).read_text(encoding="utf-8") + "\n"
    html = re.sub(r'<script type="module"[^>]*src="[^"]+"[^>]*></script>', "", html)

    # 预览态把三张公式样片内联，避免 file:// 相对路径失效
    for name in ("f1", "f2", "f3"):
        p = DIST / "samples" / f"{name}.png"
        if p.exists():
            js = js.replace(f"samples/{name}.png", data_uri(p))

    html = html.replace("</body>", f"<script type=\"module\">\n{js}</script>\n</body>")
    OUT.write_text(html, encoding="utf-8")
    print(f"written: {OUT}  ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
