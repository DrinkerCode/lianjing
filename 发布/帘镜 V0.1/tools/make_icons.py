# -*- coding: utf-8 -*-
"""生成帘镜的应用图标（无渐变、无 emoji，只用古风纯色）。

图形语言：宣纸底 + 朱砂细边框 + 三道垂帘 + 一点石绿。
尺寸：1024 母版 → 降采样到 256 / 128 / 64 / 32，并由 256 生成 icon.ico。
"""

from __future__ import annotations

import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "app", "src-tauri", "icons"))

PAPER = (242, 235, 221, 255)     # 宣纸 #F2EBDD
ZHU = (163, 53, 42, 255)         # 朱砂 #A3352A
DAI = (47, 72, 88, 255)          # 黛青 #2F4858
SHI = (75, 115, 96, 255)         # 石绿 #4B7360


def draw_master(size: int = 1024) -> Image.Image:
    img = Image.new("RGBA", (size, size), PAPER)
    d = ImageDraw.Draw(img)
    s = size

    # 外框：朱砂，1/32 边距，线宽 3/128
    margin = s // 16
    width = max(2, s // 128)
    d.rectangle([margin, margin, s - margin, s - margin], outline=ZHU, width=width)

    # 帘的三道竖笔：长短不一，像半卷的竹帘
    x1, x2, x3 = int(s * 0.36), int(s * 0.50), int(s * 0.64)
    top = int(s * 0.27)
    bottom_a = int(s * 0.63)
    bottom_b = int(s * 0.73)
    stroke = max(2, s // 96)
    d.line([(x1, top), (x1, bottom_b)], fill=ZHU, width=stroke)
    d.line([(x2, top), (x2, bottom_a)], fill=ZHU, width=stroke)
    d.line([(x3, top), (x3, bottom_b)], fill=ZHU, width=stroke)

    # 帘顶的横杆：黛青，短于三道竖笔的跨度
    d.line([(x1 - s // 40, top), (x3 + s // 40, top)], fill=DAI, width=stroke)

    # 右下一点石绿：留给「镜」的那笔反光
    r = s // 26
    cx, cy = int(s * 0.73), int(s * 0.82)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SHI)
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    # 每个尺寸都按原生分辨率重画，避免 1024 降采样后线条发灰
    for name, px in [
        ("32x32.png", 32),
        ("64x64.png", 64),
        ("128x128.png", 128),
        ("128x128@2x.png", 256),
        ("icon.png", 512),
    ]:
        draw_master(px).save(os.path.join(OUT, name))

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    draw_master(256).save(os.path.join(OUT, "icon.ico"), sizes=ico_sizes)
    print("icons ->", OUT)


if __name__ == "__main__":
    main()
