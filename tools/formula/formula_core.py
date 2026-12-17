# -*- coding: utf-8 -*-
"""Word 公式 -> 透明底 PNG 的核心逻辑（迁移自旧工具 visio公式助手）。

流程：
  1. 调 ClipFormulaToVisio.exe --flat，把剪贴板里的 Word 公式（EMF 矢量图）
     以高分辨率渲染成「白底 PNG」（矢量渲染交给 GDI+，Python 干不了这活）
  2. 用 Pillow/numpy 把白底抠成透明（反预乘，保留抗锯齿边缘）
  3. 存成 PNG 文件，并把 PNG / CF_DIBV5 / CF_HDROP(文件) 一起放进剪贴板，
     这样 Visio 里既能 Ctrl+V，也能「插入 -> 图片」，透明通道都不丢
"""

from __future__ import annotations

import ctypes
import os
import struct
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, "ClipFormulaToVisio.exe")
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "素材", "公式"))

CREATE_NO_WINDOW = 0x08000000


class ConvertError(RuntimeError):
    """给用户看的错误，消息本身就是提示语。"""


# --------------------------------------------------------------------------
# 1. 调 exe 渲染白底图
# --------------------------------------------------------------------------
def render_flat(dpi: float = 600, bg: str = "white", full: bool = True) -> tuple[str, str]:
    if not os.path.isfile(EXE):
        raise ConvertError("同目录下找不到 ClipFormulaToVisio.exe")
    flat = os.path.join(tempfile.gettempdir(), "cfv_flat_%d_%s.png" % (os.getpid(), bg))
    if os.path.exists(flat):
        try:
            os.remove(flat)
        except OSError:
            pass
    cmd = [EXE, "--dpi", str(dpi), "--flat", "--bg", bg, "--out", flat]
    if full:
        cmd.append("--full")
    proc = subprocess.run(cmd, capture_output=True, creationflags=CREATE_NO_WINDOW)
    log = (proc.stdout + proc.stderr).decode("cp936", "replace").strip()
    if proc.returncode != 0 or not os.path.exists(flat):
        raise ConvertError(_friendly(log) or "渲染失败（exe 退出码 %d）" % proc.returncode)
    return flat, log


def _friendly(log: str) -> str:
    """从 exe 的输出里挑出最有用的一句提示。"""
    for line in log.splitlines():
        s = line.strip()
        if s.startswith(("错误", "剪贴板里没有", "请回到 Word", "已从剪贴板")):
            return s
    return ""


# --------------------------------------------------------------------------
# 2. 背景 -> 透明
# --------------------------------------------------------------------------
def matte_flat(img: Image.Image, bg: str = "white", threshold: int = 8) -> Image.Image:
    """把"纯色背景 + 前景字形"的图抠成透明 RGBA。

    背景色不同，alpha 的算法也不同（observed = a*F + (1-a)*bg）：
        白底：alpha = 255 - min(R,G,B)   —— 黑字 255，白底 0
        黑底：alpha = max(R,G,B)         —— 白字 255，黑底 0
    再把颜色按 alpha 反预乘回去，抗锯齿边缘不发灰、彩色公式不被压黑。

    为什么需要黑底：如果公式本身是白色字，白底上它和背景一样，信息就已经丢了
    （白底渲染出来是一片纯白），只有换成黑底才能把字形分离出来。
    """
    rgb_img = img.convert("RGB")
    rgb = np.asarray(rgb_img).astype(np.int16)
    if rgb.dtype != np.int16:
        rgb = rgb.astype(np.int16)

    if bg == "black":
        alpha = rgb.max(axis=2).astype(np.float32)
        bg_level = 0.0
    else:
        alpha = (255 - rgb.min(axis=2)).astype(np.float32)
        bg_level = 255.0

    arr = np.asarray(img.convert("RGBA"))
    if arr.dtype != np.uint8:
        arr = (arr >> 8).astype(np.uint8)
    a_src = arr[..., 3].astype(np.float32)
    if float(a_src.min()) < 255:
        # 输入本来就带透明（例如用户直接喂了一张透明 PNG），取交集避免二次抠图
        alpha = np.minimum(alpha, a_src)

    alpha = np.where(alpha <= threshold, 0.0, alpha)
    af = alpha / 255.0
    af_safe = np.maximum(af, 1e-3)[..., None]
    unmatted = np.clip((rgb.astype(np.float32) - (1.0 - af_safe) * bg_level) / af_safe, 0, 255)

    out = np.zeros((alpha.shape[0], alpha.shape[1], 4), dtype=np.uint8)
    # 透明像素的 RGB 写成白色：不认 alpha 的程序会显示白底，而不是黑底
    out[..., :3] = np.where((alpha == 0)[..., None], 255, unmatted).astype(np.uint8)
    out[..., 3] = alpha.astype(np.uint8)
    return Image.fromarray(out)


def analyze_lightness(img: Image.Image) -> tuple[float, float]:
    """只看比较实的像素（alpha > 100），返回 (平均亮度, 平均饱和度)。"""
    arr = np.asarray(img)
    alpha = arr[..., 3]
    mask = alpha > 100
    if not mask.any():
        return 0.0, 0.0
    rgb = arr[..., :3][mask].astype(np.int16)
    luma = float(rgb.mean())
    sat = float((rgb.max(axis=1) - rgb.min(axis=1)).mean())
    return luma, sat


def observed_stats(flat_img: Image.Image, matted_img: Image.Image) -> tuple[float, float]:
    """在原始渲染图（背景未去掉）上，看字形区域本身的亮度和饱和度。

    这比看抠图结果准：白字在白底上抠出来是"白+半透明"，中灰字也是"白+半透明"，
    但从原始渲染图能直接区分——白字是 255，中灰是 150。
    """
    alpha = np.asarray(matted_img)[..., 3]
    mask = alpha > 40
    if not mask.any():
        return 0.0, 0.0
    rgb = np.asarray(flat_img.convert("RGB")).astype(np.int16)[mask]
    luma = float(rgb.mean())
    sat = float((rgb.max(axis=1) - rgb.min(axis=1)).mean())
    return luma, sat


def flatten_to_black(img: Image.Image) -> Image.Image:
    """把整张图压成纯黑 + 原 alpha，并把 alpha 拉满。"""
    arr = np.asarray(img).copy()
    alpha = arr[..., 3]
    arr[..., :3] = 0
    peak = int(alpha.max())
    if 0 < peak < 255:
        # 浅色字形分离出来的 alpha 天然偏小，归一化后才是实心黑字
        arr[..., 3] = np.clip(alpha.astype(np.float32) * (255.0 / peak), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def trim_transparent(img: Image.Image, pad_px: int = 0) -> Image.Image:
    """裁掉四周全透明的空白（pad_px 是裁完后再留的像素边距）。"""
    alpha = np.asarray(img)[..., 3]
    ys, xs = np.nonzero(alpha > 0)
    if xs.size == 0:
        raise ConvertError("图里没有任何不透明内容")
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    box = (
        max(0, x0 - pad_px),
        max(0, y0 - pad_px),
        min(img.width, x1 + 1 + pad_px),
        min(img.height, y1 + 1 + pad_px),
    )
    return img.crop(box)


# --------------------------------------------------------------------------
# 3. 保存
# --------------------------------------------------------------------------
def save_png(img: Image.Image, out_path: str | None = None, dpi: float | None = None) -> str:
    if not out_path:
        os.makedirs(OUT_DIR, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(OUT_DIR, "公式_%s.png" % stamp)
        n = 1
        while os.path.exists(out_path):
            out_path = os.path.join(OUT_DIR, "公式_%s_%d.png" % (stamp, n))
            n += 1
    else:
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
    kwargs = {}
    if dpi:
        kwargs["dpi"] = (dpi, dpi)
    img.save(out_path, "PNG", optimize=True, **kwargs)
    return out_path


def convert(src: str | None = None, dpi: float = 600, threshold: int = 8,
            pad_mm: float = 1.5,
            bg: str = "auto", light_to_dark: bool = True
            ) -> tuple[Image.Image, str, list[str]]:
    """完整转换，返回 (图像, 渲染日志, 需要提示给用户的话)。

    bg="auto" 的逻辑：
      1. 先按白底渲染一次，看内容够不够（深色字形、彩色字形都走这条）
      2. 如果白底上几乎看不出东西（公式本身是白色/浅色），再按黑底渲染一次，
         两次结果合并：偏深的笔画取自白底、偏浅的笔画取自黑底
      3. 合并后若以浅色笔画为主，说明整条公式是白字 → 统一转黑，
         否则贴到 Visio 白页上等于什么都没贴
    """
    notes: list[str] = []
    base = "black" if bg == "black" else "white"
    used_dark_bg = False

    if src:
        img = Image.open(src)
        log = "读取图片：%s" % os.path.abspath(src)
        out = matte_flat(img, base, threshold)
        observed_luma, observed_sat = analyze_lightness(out)
    else:
        flat_w, log = render_flat(dpi, base)
        img_w = Image.open(flat_w)
        out = matte_flat(img_w, base, threshold)

        if bg == "auto":
            alpha_arr = np.asarray(out)[..., 3]
            strong = int((alpha_arr > 40).sum())
            enough = max(120, int(img_w.width * img_w.height * 0.005))
            # 白底抠图在数学上是自洽的（浅黄会变成"半透明橙"，贴白页显示正确），
            # 只有一种情况会彻底丢信息：白字在白底上 alpha 几乎是 0。
            # 这时再拿黑底渲染一次，两边合并取 alpha 大的那半边。
            if strong < enough:
                flat_b, log_b = render_flat(dpi, "black")
                img_b = Image.open(flat_b)
                out_b = matte_flat(img_b, "black", threshold)
                out, shallow_share = merge_backgrounds(out, out_b)
                if shallow_share > 0.5:
                    used_dark_bg = True
                    log = log_b

        # 记录"公式原本画在白底上是什么样"，用来判断是不是白字
        observed_luma, observed_sat = observed_stats(img_w, out)

    # 裁掉透明空白，按 pad_mm 留白（与之前 exe 内置的 1.5mm 一致）
    pad_px = int(round(dpi / 25.4 * pad_mm)) if pad_mm and pad_mm > 0 else 0
    out = trim_transparent(out, pad_px)

    luma, sat = observed_luma, observed_sat
    note = ""
    if light_to_dark and luma >= 235 and sat <= 30:
        # 真正接近白色的字形才转黑：贴到 Visio 白页上，保持白色等于什么都没贴
        out = flatten_to_black(out)
        note = "白色公式，已自动转成黑色" if used_dark_bg else "颜色过浅，已自动转成黑色"
    elif luma >= 200:
        note = "颜色偏浅，在白底上可能不够清楚"
    if note:
        notes.append(note)
    return out, log, notes


def merge_backgrounds(deep: Image.Image, shallow: Image.Image) -> tuple[Image.Image, float]:
    """合并两次渲染的抠图结果：一个像素要么偏深（白底才看得见），要么偏浅（黑底才看得见）。

    返回 (合并图, 浅色笔画占比)。占比 > 0.5 说明公式主体是浅色的。
    """
    if deep.size != shallow.size:
        shallow = shallow.resize(deep.size, Image.NEAREST)
    a_deep = np.asarray(deep)
    a_shallow = np.asarray(shallow)
    take = a_shallow[..., 3] > a_deep[..., 3]
    merged = np.where(take[..., None], a_shallow, a_deep)
    deep_area = int((a_deep[..., 3] > 127).sum())
    shallow_area = int((a_shallow[..., 3] > 127).sum())
    total = deep_area + shallow_area
    share = (shallow_area / total) if total else 0.0
    return Image.fromarray(merged.astype(np.uint8)), share


# --------------------------------------------------------------------------
# 4. 剪贴板（PNG + CF_DIBV5 + CF_HDROP）
# --------------------------------------------------------------------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GMEM_MOVEABLE = 0x0002
CF_HDROP = 15
CF_DIBV5 = 17

user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.CloseClipboard.restype = wintypes.BOOL
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
user32.RegisterClipboardFormatW.restype = wintypes.UINT
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.restype = wintypes.HGLOBAL


def build_dibv5(img: Image.Image) -> bytes:
    """CF_DIBV5：BITMAPV5HEADER(124) + BGRA 自底向上像素 + alpha mask。"""
    rgba = np.asarray(img.convert("RGBA"))
    h, w = rgba.shape[:2]
    bgra = rgba[..., [2, 1, 0, 3]].copy()
    transparent = bgra[..., 3] <= 4
    bgra[transparent] = (255, 255, 255, 0)   # 透明像素写白，兼容不认 alpha 的程序
    bgra = np.flipud(bgra)

    header = struct.pack("<IiiHHIIiiII", 124, w, h, 1, 32, 3, w * h * 4, 3780, 3780, 0, 0)
    masks = struct.pack("<IIII", 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    cstype = struct.pack("<I", 0x73524742)          # LCS_sRGB
    tail = b"\x00" * (124 - len(header) - len(masks) - len(cstype))
    return header + masks + cstype + tail + bgra.tobytes()


def build_dropfiles(paths: list[str]) -> bytes:
    """CF_HDROP：DROPFILES + UTF-16 文件列表（双 NUL 结尾）。"""
    payload = ("".join(p + "\x00" for p in paths) + "\x00").encode("utf-16-le")
    return struct.pack("<IiiII", 20, 0, 0, 0, 1) + payload


def _hgalloc(data: bytes) -> int:
    h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not h:
        raise ConvertError("内存分配失败（剪贴板数据太大？）")
    ptr = kernel32.GlobalLock(h)
    if not ptr:
        kernel32.GlobalFree(h)
        raise ConvertError("锁定内存失败")
    ctypes.memmove(ptr, data, len(data))
    kernel32.GlobalUnlock(h)
    return h


def _put(fmt: int, data: bytes) -> None:
    h = _hgalloc(data)
    if not user32.SetClipboardData(fmt, h):
        kernel32.GlobalFree(h)
        raise ConvertError("写入剪贴板失败（格式 %d）" % fmt)


def copy_to_clipboard(png_path: str, img: Image.Image | None = None,
                      want_png: bool = True, want_dibv5: bool = True,
                      want_file: bool = True) -> list[str]:
    """把结果放进剪贴板，返回实际写入的格式名列表。"""
    if img is None:
        img = Image.open(png_path).convert("RGBA")
    with open(png_path, "rb") as f:
        png_bytes = f.read()

    written: list[str] = []
    if not user32.OpenClipboard(None):
        raise ConvertError("剪贴板正被其它程序占用，请稍后再点一次")
    try:
        if not user32.EmptyClipboard():
            raise ConvertError("清空剪贴板失败")
        if want_png:
            fmt_png = user32.RegisterClipboardFormatW("PNG")
            _put(fmt_png, png_bytes)
            written.append("PNG")
        if want_dibv5:
            _put(CF_DIBV5, build_dibv5(img))
            written.append("DIBV5(带透明)")
        if want_file:
            _put(CF_HDROP, build_dropfiles([os.path.abspath(png_path)]))
            written.append("文件")
    finally:
        user32.CloseClipboard()
    return written
