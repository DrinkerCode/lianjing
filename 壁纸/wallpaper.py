# -*- coding: utf-8 -*-
"""
帘镜 · 智能壁纸  —— 生成 + 备份 + 一键替换 + 还原

用法：
    python 壁纸\\wallpaper.py                  # 按主屏分辨率生成、备份原壁纸、设为当前壁纸
    python 壁纸\\wallpaper.py --gen-only       # 只生成 PNG，不动桌面
    python 壁纸\\wallpaper.py --size 2560x1440 # 指定尺寸生成并设置
    python 壁纸\\wallpaper.py --restore        # 还原成之前备份的原壁纸（含壁纸样式）
    python 壁纸\\wallpaper.py --status         # 查看当前壁纸与备份情况

原理：Paint 脚本画一张静态 PNG → 复制原壁纸做备份 → 调
user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER) 通知桌面刷新。
纯图片替换，不注入任何进程，不改动其它系统设置。
"""
import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PAINT = os.path.join(HERE, "paint.py")
OUT_DIR = os.path.join(HERE, "输出")
BK_DIR = os.path.join(HERE, "备份")
BK_JSON = os.path.join(BK_DIR, "backup.json")
LOG = os.path.join(HERE, "wallpaper.log")

SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDWININICHANGE = 0x02


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


# ───────────── 注册表 ─────────────
def reg_read(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def reg_kind(path, name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, name)[1]
    except OSError:
        return None


def reg_write(path, name, value, kind=None):
    """沿用原值的类型写入（WallpaperStyle/TileWallpaper 在不同机器上可能是 REG_SZ 或 REG_DWORD）。"""
    import winreg
    if kind is None:
        kind = reg_kind(path, name)
    if kind is None:
        kind = winreg.REG_SZ if isinstance(value, str) else winreg.REG_DWORD
    if kind == winreg.REG_SZ and not isinstance(value, str):
        value = str(value)
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, kind, value)


DESK = r"Control Panel\Desktop"


def current_wallpaper():
    return reg_read(DESK, "WallPaper")


def screen_size():
    """主屏物理分辨率（取 DPI 感知后的真实像素）。"""
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        return (ctypes.windll.user32.GetSystemMetrics(0),
                ctypes.windll.user32.GetSystemMetrics(1))
    except Exception:
        return (1920, 1080)


def apply_wallpaper(png, style="10"):
    """把 png 设为桌面壁纸；style=10 填充 / 6 适应 / 2 拉伸 / 0 居中。"""
    if not os.path.isfile(png):
        raise FileNotFoundError(png)
    path = os.path.abspath(png)
    # 壁纸样式：填充，不留黑边、不变形（图已按屏幕比例画好）
    reg_write(DESK, "WallpaperStyle", int(style))
    reg_write(DESK, "TileWallpaper", 0)
    ok = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, ctypes.c_wchar_p(path),
        SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE)
    if not ok:
        raise ctypes.WinError()
    log("已设置壁纸：%s" % path)


# ───────────── 备份 / 还原 ─────────────
def backup_once():
    """只在第一次替换前备份原壁纸；重复运行不覆盖旧备份。"""
    os.makedirs(BK_DIR, exist_ok=True)
    if os.path.isfile(BK_JSON):
        with open(BK_JSON, encoding="utf-8") as f:
            old = json.load(f)
        log("已有备份，跳过：%s" % old.get("file"))
        return old

    src = current_wallpaper()
    rec = {
        "wallpaper": src,
        "style": reg_read(DESK, "WallpaperStyle"),
        "tile": reg_read(DESK, "TileWallpaper"),
        "file": None,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if src and os.path.isfile(src):
        ext = os.path.splitext(src)[1] or ".png"
        dst = os.path.join(BK_DIR, "原壁纸" + ext)
        try:
            shutil.copy2(src, dst)
            rec["file"] = dst
            log("原壁纸已备份：%s" % dst)
        except OSError as e:
            log("备份失败（继续执行）：%s" % e)
    with open(BK_JSON, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    return rec


def restore():
    if not os.path.isfile(BK_JSON):
        log("没有备份记录，无法还原。")
        return 1
    with open(BK_JSON, encoding="utf-8") as f:
        rec = json.load(f)
    src = rec.get("file") or rec.get("wallpaper")
    if not src or not os.path.isfile(src):
        log("备份文件不存在：%s" % src)
        return 1
    if rec.get("style") is not None:
        reg_write(DESK, "WallpaperStyle", int(rec["style"]))
    if rec.get("tile") is not None:
        reg_write(DESK, "TileWallpaper", int(rec["tile"]))
    apply_wallpaper(src, style=rec.get("style") or "10")
    log("已还原为原壁纸：%s" % src)
    return 0


# ───────────── 生成 ─────────────
def py_exe():
    """守护进程由 pythonw 启动时 sys.executable 是 pythonw，画图子进程改用同目录 python.exe。"""
    exe = sys.executable or "python.exe"
    if os.path.basename(exe).lower().startswith("pythonw"):
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.isfile(cand):
            return cand
    return exe


def gen(w, h):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "帘镜壁纸-%dx%d.png" % (w, h))
    log("绘制 %dx%d …" % (w, h))
    r = subprocess.run([py_exe(), PAINT, "--w", str(w), "--h", str(h), "--out", out],
                       cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0:
        log(r.stdout.strip())
        log(r.stderr.strip())
        raise RuntimeError("绘制失败")
    log("已生成：%s" % out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", help="如 1920x1080，默认主屏分辨率")
    ap.add_argument("--gen-only", action="store_true", help="只生成 PNG")
    ap.add_argument("--restore", action="store_true", help="还原原壁纸")
    ap.add_argument("--status", action="store_true", help="查看当前状态")
    ap.add_argument("--style", default="10", help="壁纸样式 10 填充/6 适应/2 拉伸")
    a = ap.parse_args()

    if a.status:
        w, h = screen_size()
        print("主屏：%dx%d" % (w, h))
        print("当前壁纸：%s" % current_wallpaper())
        if os.path.isfile(BK_JSON):
            with open(BK_JSON, encoding="utf-8") as f:
                print("备份：%s" % json.dumps(json.load(f), ensure_ascii=False))
        else:
            print("备份：无（尚未替换过）")
        return 0

    if a.restore:
        return restore()

    if a.size:
        w, h = [int(v) for v in a.size.lower().replace("*", "x").split("x")]
    else:
        w, h = screen_size()

    png = gen(w, h)
    if a.gen_only:
        log("仅生成，未改动桌面。")
        return 0

    backup_once()
    apply_wallpaper(png, style=a.style)
    log("完成。还原命令：python 壁纸\\wallpaper.py --restore")
    return 0


if __name__ == "__main__":
    sys.exit(main())
