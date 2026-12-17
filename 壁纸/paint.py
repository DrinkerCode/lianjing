# -*- coding: utf-8 -*-
"""
帘镜 · 智能壁纸绘制
按屏幕物理分辨率生成一张壁纸（左侧今日待办 + 右侧专注 / 算力），数据取自本机 lianjing.db。

用法：
    python paint.py                      # 按主屏分辨率，输出到 壁纸/输出/
    python paint.py --w 2560 --h 1080    # 指定尺寸（超宽屏 / 竖屏）
    python paint.py --set                # 生成后直接设为桌面壁纸（会先备份原壁纸）
"""
import os
import math
import sqlite3
import datetime
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(ROOT)
def db_path():
    for base in (
        os.environ.get("APPDATA"),
        os.path.join(os.path.expanduser("~"), "AppData", "Roaming"),
    ):
        if not base:
            continue
        p = os.path.join(base, "com.huangyue.lianjing", "lianjing.db")
        if os.path.exists(p):
            return p
    return ""


DB = db_path()
OCTO = os.path.join(PROJ, "素材", "章鱼", "octopus-pet.png")
OUT_DIR = os.path.join(ROOT, "输出")

F_CN_B = r"C:\Windows\Fonts\msyhbd.ttc"
F_CN = r"C:\Windows\Fonts\msyh.ttc"
F_CN_L = r"C:\Windows\Fonts\msyhl.ttc"
F_MONO = r"C:\Windows\Fonts\consola.ttf"
F_MONO_B = r"C:\Windows\Fonts\consolab.ttf"

INK = (238, 246, 255)
INK_2 = (158, 192, 220)
INK_3 = (108, 148, 182)
CYAN = (112, 219, 234)
ACCENT = (124, 198, 255)
HIGH = (255, 158, 176)
MID = (126, 199, 255)
LOW = (150, 186, 214)

WEEK = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


# ───────────────────────────── 数据 ─────────────────────────────
def _dec(v):
    try:
        return v.decode("utf-8")
    except Exception:
        return str(v)


def load_data():
    d = {"todos": [], "done": 0, "total": 0, "archived": 0,
         "focus_min": 25, "focus_rounds": 0, "focus_today_min": 0,
         "gpu": None, "vram": None, "temp": None, "power": None,
         "runs": 0, "clips": 0, "notes": 0}
    if os.path.exists(DB):
        try:
            c = sqlite3.connect(DB)
            c.text_factory = _dec
            rows = list(c.execute(
                "select text, done, priority, created_at from todos where archived=0 "
                "order by done asc, case priority when 'high' then 0 when 'mid' then 1 else 2 end, sort asc, created_at asc"
            ))
            d["total"] = len(rows)
            d["done"] = sum(1 for r in rows if r[1])
            d["todos"] = [
                (r[0], bool(r[1]), r[2],
                 datetime.datetime.fromtimestamp((r[3] / 1000) if r[3] > 10_000_000_000 else r[3]).strftime("%H:%M") if r[3] else "")
                for r in rows[:6]
            ]
            d["archived"] = c.execute("select count(*) from todos where archived=1").fetchone()[0]
            tr = list(c.execute("select preset_min from timer_records order by started_at desc limit 1"))
            if tr:
                d["focus_min"] = int(tr[0][0] or 25)
            day0 = int(datetime.datetime.combine(datetime.date.today(), datetime.time.min).timestamp() * 1000)
            tday = c.execute(
                "select count(*), coalesce(sum(actual_sec),0) from timer_records where ended_at >= ?", (day0,)
            ).fetchone()
            d["focus_rounds"], d["focus_today_min"] = int(tday[0]), int(tday[1] // 60)
            d["runs"] = c.execute("select count(*) from runs").fetchone()[0]
            d["clips"] = c.execute("select count(*) from clips").fetchone()[0]
            d["notes"] = c.execute("select count(*) from notes").fetchone()[0]
        except Exception as e:
            print("db read skipped:", e)
    if not d["todos"]:
        d["todos"] = [
            ("跑通 ECM + GRU 基线，三项指标对齐", True, "high", "10:20"),
            ("导出 PI-DeepONet 消融的 MAE / RMSE 对比表", False, "high", "11:05"),
            ("组会 PPT 第 4 页换三分支掩码图", False, "mid", "13:20"),
            ("把 Visio 拓扑里的公式重新出一遍透明 PNG", False, "mid", "14:10"),
            ("读条件扩散在 RUL 上的采样步数消融", False, "low", "15:30"),
            ("给导师回邮件，附本周实验记录", False, "mid", "16:40"),
        ]
        d["total"], d["done"] = 8, 2
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, timeout=2.5, creationflags=0x08000000,
        )
        parts = [x.strip() for x in out.stdout.decode("utf-8", "ignore").strip().splitlines()[0].split(",")]
        u_, mu, mt = int(float(parts[0])), int(float(parts[1])), int(float(parts[2]))
        d["gpu"], d["vram"] = u_, (mu, mt)
        if len(parts) >= 5:
            d["temp"] = int(float(parts[3]))
            d["power"] = int(float(parts[4]))
    except Exception:
        pass
    return d


# ───────────────────────────── 绘笔 ─────────────────────────────
def font(path, size):
    return ImageFont.truetype(path, max(6, int(size)))


def text(d, xy, s, f, fill, spacing=0.0, anchor="ls"):
    if spacing <= 0:
        d.text(xy, s, font=f, fill=fill, anchor=anchor)
        return
    # 逐字加字距时，锚点要自己算：先把总宽扣掉，否则右对齐 / 居中会溢出
    total = sum(d.textlength(ch, font=f) for ch in s) + spacing * max(0, len(s) - 1)
    x, y = xy
    if anchor[0] == "r":
        x -= total
    elif anchor[0] == "m":
        x -= total / 2
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += d.textlength(ch, font=f) + spacing


def tw(d, s, f, spacing=0.0):
    if spacing <= 0:
        return d.textlength(s, font=f)
    return sum(d.textlength(ch, font=f) for ch in s) + spacing * max(0, len(s) - 1)


def vgrad(w, h, stops):
    ys = np.linspace(0, 1, h)
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], dtype=float)
    out = np.zeros((h, w, 3), dtype=float)
    for i in range(3):
        out[:, :, i] = np.interp(ys, pos, cols[:, i])[:, None]
    return out


def radial(size, center, radius, color, strength=1.0, power=2.2):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    fall = np.clip(1 - dist, 0, 1) ** power * strength
    layer = np.zeros((h, w, 3), dtype=float)
    for i in range(3):
        layer[:, :, i] = fall * color[i]
    return layer


def rounded_mask(size, box, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def glass(base, box, radius, alpha=12, border=(255, 255, 255, 30), shadow=True):
    """磨砂玻璃卡：投影 + 半透明白 + 细描边 + 顶部高光（全部走 alpha 混合）"""
    if shadow:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            (box[0] + int(radius * .1), box[1] + int(radius * .45),
             box[2] + int(radius * .1), box[3] + int(radius * .45)),
            radius=radius, fill=(3, 12, 24, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(radius * .8))
        base.alpha_composite(sh)

    mask = rounded_mask(base.size, box, radius)
    layer = Image.new("RGBA", base.size, (255, 255, 255, 255))
    layer.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    base.alpha_composite(layer)

    gh = int((box[3] - box[1]) * .34)
    hl = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(hl)
    for y in range(gh):
        a = int(22 * (1 - y / gh) ** 2.6)
        if a:
            gd.line([(0, box[1] + y), (base.size[0], box[1] + y)], fill=(255, 255, 255, a))
    hl.putalpha(Image.composite(hl.split()[-1], Image.new("L", base.size, 0), mask))
    base.alpha_composite(hl)

    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=radius, outline=border,
                                        width=max(1, int(radius * .04)))
    base.alpha_composite(ov)
    return base


def octo(side, s):
    im = Image.open(OCTO).convert("RGBA")
    im = im.crop(im.split()[-1].getbbox())
    hh = int(side * im.size[1] / im.size[0])
    im = im.resize((int(side), hh), Image.LANCZOS)
    canvas = Image.new("RGBA", (int(side * 1.55), int(hh * 1.55)), (0, 0, 0, 0))
    g = im.split()[-1].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(16 * s))
    gl = Image.new("RGBA", im.size, (86, 170, 250, 0))
    gl.putalpha(g.point(lambda v: int(v * .22)))
    off = ((canvas.size[0] - im.size[0]) // 2, (canvas.size[1] - hh) // 2)
    canvas.alpha_composite(gl, off)
    canvas.alpha_composite(im, off)
    return canvas, off


def ellipsize(d, s, f, max_w):
    if d.textlength(s, font=f) <= max_w:
        return s
    while s and d.textlength(s + "…", font=f) > max_w:
        s = s[:-1]
    return s + "…"


def hline(d, x0, x1, y, alpha=26, wpx=1):
    d.line([(x0, y), (x1, y)], fill=(255, 255, 255, alpha), width=wpx)


def strike(d, x, y, s, f, alpha=120):
    w = d.textlength(s, font=f)
    asc, desc = f.getmetrics()
    cy = y + (asc - desc) / 2 - asc * 0.08
    d.line([(x, cy), (x + w, cy)], fill=(126, 170, 204, alpha), width=max(1, int(f.size / 16)))


# ───────────────────────────── 主绘制 ─────────────────────────────
def paint(W, H, data, out_path):
    SS = 2
    w, h = W * SS, H * SS
    s = min(w / 1920, h / 1080)          # 统一尺度
    img_w, img_h = 1920, 1080
    portrait = H > W

    # 背景：夜色海水 + 三处光晕 + 水波细纹 + 极轻噪点
    bg = vgrad(w, h, [(0, (5, 14, 26)), (.34, (9, 31, 52)), (.66, (12, 44, 71)), (1, (16, 55, 86))])
    bg += radial((w, h), (int(w * .16), int(-h * .06)), int(h * 1.1), (44, 118, 190), 1.1)
    bg += radial((w, h), (int(w * .92), int(h * 1.05)), int(h * .85), (26, 96, 150), .75)
    bg += radial((w, h), (int(w * .52), int(h * .42)), int(h * .7), (14, 52, 86), .55)
    yy, xx = np.mgrid[0:h, 0:w]
    for k, (amp, freq, ph, al) in enumerate([(2.2, 1.0, .2, .05), (4.0, .62, 1.5, .04), (6.5, .4, 2.7, .03)]):
        wave = np.sin(xx / (w / (freq * 5.5)) + ph + yy / (h * .2)) * (amp * s)
        band = np.exp(-((yy - h * (.14 + .12 * k) - wave) ** 2) / (2 * (4.6 * s) ** 2))
        bg += band[:, :, None] * (np.array([214, 236, 255]) * al)
    bg += np.random.default_rng(9).normal(0, 2.0, (h, w, 1))
    base = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(base)

    # ── 布局（以 1920×1080 为设计基准，全部 *s）
    G = lambda v: int(v * s)
    mx, my = G(72), G(88)
    card_w = G(1040)
    rows_n = min(5 if portrait else 6, max(1, len(data["todos"])))
    row_h = G(72)
    foot_h = G(56)
    pad = G(44)
    side = G(146)

    # 先把头部量出来，卡片高度跟着内容走，避免文字压线
    head_pad = G(46)
    oc, off = octo(side, s)
    brand_h = G(34) + G(30) + G(30)      # 品牌 + 拉丁 + 日期
    head_h = head_pad + max(oc.size[1], side * .55 + brand_h) + G(26)
    card_h = head_h + G(26) + G(34) + row_h * rows_n + foot_h
    card = (mx, my, mx + card_w, my + card_h)

    glass(base, card, G(26), alpha=12, border=(255, 255, 255, 32))
    # 左侧一条品牌发丝线
    fx = card[0] + G(1)
    d.rounded_rectangle((fx, card[1] + G(26), fx + G(2), card[3] - G(26)),
                        radius=G(1), fill=(120, 205, 255, 140))

    # 章鱼
    ox = card[0] + pad + G(2)
    oy = card[1] + head_pad
    base.alpha_composite(oc, (ox, oy))

    # 品牌块：以章鱼头部的视觉中心为锚
    mid_y = oy + off[1] + side * .40
    bx = ox + side + G(34)
    text(d, (bx, mid_y - G(6)), "帘镜", font(F_CN_B, G(46)), INK, spacing=G(4), anchor="ls")
    text(d, (bx + G(2), mid_y + G(24)), "L A N J I N G", font(F_MONO, G(15)), (120, 166, 202),
         spacing=G(2.2), anchor="ls")
    today = datetime.date.today()
    text(d, (bx + G(10), mid_y + G(52)),
         f"{today.year} · {today.month:02d} · {today.day:02d}   {WEEK[today.weekday()]}",
         font(F_CN_L, G(15)), (104, 144, 180), spacing=G(1.2), anchor="ls")

    # 完成度环（右上角）
    total = max(1, data["total"])
    pct = data["done"] / total
    cx, cy = card[2] - G(104), card[1] + head_pad + G(52)
    R = G(44)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(255, 255, 255, 30), width=max(1, G(3.4)))
    if pct > 0:
        d.arc((cx - R, cy - R, cx + R, cy + R), -90, -90 + 360 * pct,
              fill=CYAN + (235,), width=max(1, G(3.4)))
    text(d, (cx - G(5), cy - G(3)), f"{int(round(pct * 100))}", font(F_MONO_B, G(32)), INK, anchor="mm")
    text(d, (cx + G(24), cy - G(10)), "%", font(F_MONO, G(13)), (140, 184, 218), anchor="mm")
    text(d, (cx, cy + R + G(16)), f"完成 {data['done']}/{total}", font(F_CN_L, G(14)),
         (136, 174, 206), anchor="mm")

    # 分隔线 + 章节标题
    ly = card[1] + head_h
    hline(d, card[0] + pad, card[2] - pad, ly, alpha=24)
    ty = ly + G(34)
    text(d, (card[0] + pad, ty), "今 日 待 办", font(F_CN_L, G(15)), (128, 174, 210),
         spacing=G(3), anchor="ls")
    # 右上角小注：归档数
    text(d, (card[2] - pad, ty), f"归档 {data['archived']}", font(F_CN_L, G(13)),
         (96, 134, 168), spacing=G(.8), anchor="rs")

    # 待办行
    ty += G(40)
    box_w = card[2] - card[0] - pad * 2
    f_todo = font(F_CN, G(21))
    f_time = font(F_MONO, G(13))
    for i, item in enumerate(data["todos"][:rows_n]):
        txt, done, prio, when = item
        cy_ = ty + i * row_h
        row_alpha = 120 if done else 255
        # 优先级发丝条
        pc = {"high": HIGH, "mid": MID, "low": LOW}.get(prio, LOW)
        d.rounded_rectangle((card[0] + pad, cy_ - G(9), card[0] + pad + G(2.4), cy_ + G(9)),
                            radius=G(1.4), fill=pc + ((72 if done else 190),))
        # 勾选圈
        ccx = card[0] + pad + G(26)
        r = G(8.6)
        if done:
            d.ellipse((ccx - r, cy_ - r, ccx + r, cy_ + r), fill=CYAN + (230,))
            d.line([(ccx - r * .42, cy_ + r * .02), (ccx - r * .08, cy_ + r * .38),
                    (ccx + r * .48, cy_ - r * .36)], fill=(8, 38, 58, 255), width=max(2, G(2)))
        else:
            d.ellipse((ccx - r, cy_ - r, ccx + r, cy_ + r), outline=(255, 255, 255, 92),
                      width=max(1, int(G(1.5))))
        # 文案
        tx = ccx + G(19)
        max_w = box_w - G(42) - G(58)
        s_txt = ellipsize(d, txt, f_todo, max_w)
        text(d, (tx, cy_), s_txt, f_todo, (146, 182, 212) if done else INK, spacing=G(.3), anchor="lm")
        if done:
            strike(d, tx, cy_, s_txt, f_todo, 130)
        if when:
            text(d, (card[2] - pad, cy_), when, f_time, (86, 124, 158), anchor="rm")

    # 卡底一行
    fy = card[3] - G(26)
    hline(d, card[0] + pad, card[2] - pad, fy - G(16), alpha=18)
    done_rate = int(round(pct * 100))
    text(d, (card[0] + pad, fy + G(2)), "今日节奏", font(F_CN_L, G(13)), (104, 142, 176),
         spacing=G(2), anchor="ls")
    text(d, (card[2] - pad, fy + G(2)), f"{data['done']} / {total}  ·  {done_rate}%",
         font(F_MONO, G(13)), (150, 190, 222), spacing=G(1), anchor="rs")

    # ── 右侧：专注 / 算力
    if not portrait:
        rx = card[2] + G(30)
        rw = w - mx - rx
        if rw > G(250):
            ch = (card_h - G(26)) // 2
            c1 = (rx, card[1], w - mx, card[1] + ch)
            c2 = (rx, c1[3] + G(26), w - mx, card[3])
            glass(base, c1, G(26))
            glass(base, c2, G(26))

            lbl_f = font(F_CN_L, G(14))
            big_f = font(F_MONO_B, G(42))
            unit_f = font(F_CN_L, G(13))
            num_f = font(F_MONO_B, G(19))
            cap_f = font(F_CN_L, G(12))
            pad_r = G(38)
            col_w = (c1[2] - c1[0] - pad_r * 2) / 3

            # ── 专注
            text(d, (c1[0] + pad_r, c1[1] + G(34)), "专 注", lbl_f, (126, 172, 208), spacing=G(2.6), anchor="ls")
            mins, secs = divmod((data["focus_min"] or 25) * 60, 60)
            text(d, (c1[0] + pad_r, c1[1] + G(96)), f"{mins:02d}:{secs:02d}", big_f, INK, anchor="ls")
            text(d, (c1[0] + pad_r + G(126), c1[1] + G(92)), "分钟 · 番茄", unit_f, (130, 168, 200), anchor="ls")

            mid1 = c1[1] + int(ch * .54)
            hline(d, c1[0] + pad_r, c1[2] - pad_r, mid1 - G(26), alpha=16)
            for k, (val, cap) in enumerate([
                (str(data["focus_rounds"]), "今日轮次"),
                (str(data["focus_today_min"]), "累计分钟"),
                ("120", "目标分钟"),
            ]):
                x = c1[0] + pad_r + col_w * k
                text(d, (x, mid1), val, num_f, (226, 240, 252), anchor="ls")
                text(d, (x, mid1 + G(20)), cap, cap_f, (104, 144, 180), spacing=G(1.4), anchor="ls")

            bar_y = mid1 + G(40)
            hline(d, c1[0] + pad_r, c1[2] - pad_r, bar_y + G(1), alpha=22)
            frac1 = min(1.0, (data["focus_today_min"] or 0) / 120)
            if frac1 > 0:
                d.rounded_rectangle(
                    (c1[0] + pad_r, bar_y, c1[0] + pad_r + int(col_w * 3 * frac1), bar_y + G(3)),
                    radius=G(2), fill=CYAN + (230,))

            # ── 算力
            text(d, (c2[0] + pad_r, c2[1] + G(34)), "算 力", lbl_f, (126, 172, 208), spacing=G(2.6), anchor="ls")
            gs = f"{data['gpu']}" if data["gpu"] is not None else "--"
            text(d, (c2[0] + pad_r, c2[1] + G(96)), gs, big_f, INK, anchor="ls")
            text(d, (c2[0] + pad_r + G(76), c2[1] + G(92)), "% GPU", unit_f, (130, 168, 200), anchor="ls")

            mid2 = c2[1] + int(ch * .54)
            hline(d, c2[0] + pad_r, c2[2] - pad_r, mid2 - G(26), alpha=16)
            vram = data["vram"]
            for k, (val, cap) in enumerate([
                (f"{data['temp']}°" if data["temp"] is not None else "--", "温度"),
                (f"{data['power']}W" if data["power"] is not None else "--", "功耗"),
                (f"{vram[0]/1024:.1f}/{vram[1]/1024:.0f}G" if vram else "--", "显存"),
            ]):
                x = c2[0] + pad_r + col_w * k
                text(d, (x, mid2), val, num_f, (226, 240, 252), anchor="ls")
                text(d, (x, mid2 + G(20)), cap, cap_f, (104, 144, 180), spacing=G(1.4), anchor="ls")

            bar_y2 = mid2 + G(40)
            for cc in (c1, c2):
                cw, coff = octo(G(74), s)
                wm_al = cw.copy()
                wm_al.putalpha(cw.split()[-1].point(lambda v: int(v * .13)))
                px = int(cc[2] - G(32) - cw.size[0] + coff[0])
                py = int(cc[3] - G(16) - cw.size[1] + coff[1])
                base.alpha_composite(wm_al, (px, py))
            hline(d, c2[0] + pad_r, c2[2] - pad_r, bar_y2 + G(1), alpha=22)
            frac2 = min(1.0, vram[0] / max(1, vram[1])) if vram else 0
            if frac2 > 0:
                d.rounded_rectangle(
                    (c2[0] + pad_r, bar_y2, c2[0] + pad_r + int(col_w * 3 * frac2), bar_y2 + G(3)),
                    radius=G(2), fill=ACCENT + (220,))

    # ── 页脚
    foot_y = h - G(42)
    text(d, (mx + G(2), foot_y), "ALT + SHIFT + SPACE", font(F_MONO, G(13)), (104, 144, 180),
         spacing=G(1.6), anchor="ls")
    text(d, (mx + G(186), foot_y), "唤起帘镜", font(F_CN_L, G(13)), (92, 132, 168),
         spacing=G(1.4), anchor="ls")
    text(d, (int(w * .46), foot_y),
         f"实验台账 {data['runs']}   ·   剪贴板 {data['clips']}   ·   便签 {data['notes']}",
         font(F_CN_L, G(13)), (108, 148, 184), spacing=G(1.0), anchor="ls")
    text(d, (w - mx, foot_y), datetime.datetime.now().strftime("%H:%M"),
         font(F_MONO, G(13)), (84, 124, 160), spacing=G(1), anchor="rs")

    out = base.resize((W, H), Image.LANCZOS).convert("RGB")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path)
    return out_path


def screen_size():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        u = ctypes.windll.user32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    except Exception:
        return 1920, 1080


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=0)
    ap.add_argument("--h", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    W, H = (a.w, a.h) if a.w and a.h else screen_size()
    data = load_data()
    name = a.out or os.path.join(OUT_DIR, f"帘镜壁纸-{W}x{H}.png")
    print(paint(W, H, data, name), f"{W}x{H}")


if __name__ == "__main__":
    main()
