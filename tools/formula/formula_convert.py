# -*- coding: utf-8 -*-
"""帘镜 · 公式出图模块的后端入口。

把 Word / MathType 里复制出来的公式（EMF 矢量）渲染成透明底 PNG，
落盘到「帘镜素材/公式」目录，同时写剪贴板（PNG + DIBV5 + 文件），
最后把一份 JSON 结果打印到 stdout 交给 Rust 侧解析。

    python formula_convert.py --dpi 600 --json
    python formula_convert.py --src 样本.png --json --no-clip
    python formula_convert.py --dpi 1200 --light-to-dark false --json

退出码：0 成功 / 1 没有可用公式 / 2 其它错误。
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# 输出目录跟着帘镜的素材区走，不再写回旧工具目录
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "素材", "公式"))


def emit(payload: dict, code: int = 0) -> int:
    text = json.dumps(payload, ensure_ascii=False)
    sys.stdout.write("<<<LJ>>>" + text + "<<<END>>>")
    sys.stdout.flush()
    return code


def data_url(img, dpi: float) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True, dpi=(dpi, dpi))
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def read_args(argv=None):
    ap = argparse.ArgumentParser(description="帘镜 · 公式转透明底 PNG")
    ap.add_argument("--dpi", type=float, default=600, help="渲染分辨率，默认 600")
    ap.add_argument("--src", help="直接处理一张现成图片，不读剪贴板")
    ap.add_argument("--out", help="输出 PNG 路径，默认写到 素材/公式 目录")
    ap.add_argument("--threshold", type=int, default=8, help="近背景像素判透明的阈值")
    ap.add_argument("--pad-mm", type=float, default=1.5, help="裁边后留白（毫米）")
    ap.add_argument("--light-to-dark", default="true",
                    help="浅色公式是否自动转黑，true/false")
    ap.add_argument("--no-clip", action="store_true", help="不写剪贴板")
    ap.add_argument("--json", action="store_true", help="只输出 JSON 结果")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = read_args(argv)
    started = time.time()
    light_to_dark = str(args.light_to_dark).lower() not in ("false", "0", "no")

    try:
        import formula_core as core
    except Exception as exc:  # noqa: BLE001 - 依赖缺失要给前端一句人话
        return emit({"ok": False, "note": "缺少依赖（Pillow / numpy）：%s" % exc}, 2)

    try:
        img, log, notes = core.convert(
            args.src, args.dpi, args.threshold, args.pad_mm,
            bg="auto", light_to_dark=light_to_dark,
        )
        os.makedirs(OUT_DIR, exist_ok=True)
        out_path = args.out or os.path.join(
            OUT_DIR, "公式_%s.png" % time.strftime("%Y%m%d_%H%M%S"))
        path = core.save_png(img, out_path, dpi=args.dpi)

        formats = []
        if not args.no_clip:
            try:
                formats = core.copy_to_clipboard(path, img, want_file=True)
            except Exception as exc:  # noqa: BLE001 - 剪贴板被占用很常见
                notes.append("剪贴板写入失败：%s（文件已保存，可直接插入）" % exc)

        return emit({
            "ok": True,
            "pngPath": path,
            "dataUrl": data_url(img, args.dpi),
            "width": img.width,
            "height": img.height,
            "dpi": args.dpi,
            "note": "；".join(notes),
            "log": log,
            "formats": formats,
            "ms": int((time.time() - started) * 1000),
            "size": os.path.getsize(path),
        })
    except core.ConvertError as exc:
        return emit({"ok": False, "note": str(exc)}, 1)
    except Exception as exc:  # noqa: BLE001 - CLI 兜底
        if not args.json:
            traceback.print_exc()
        return emit({"ok": False, "note": "%s: %s" % (type(exc).__name__, exc)}, 2)


if __name__ == "__main__":
    sys.exit(main())
