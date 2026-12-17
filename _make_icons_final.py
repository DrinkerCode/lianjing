from collections import deque
from PIL import Image, ImageFilter

SRC = r"E:\01_项目\xmu\帘镜\素材\章鱼\octopus-pet.png"
ICONS = r"E:\01_项目\xmu\帘镜\app\src-tauri\icons"
PUB = r"E:\01_项目\xmu\帘镜\发布\帘镜 V0.1"
MAT = r"E:\01_项目\xmu\帘镜\素材\图标"

im = Image.open(SRC).convert("RGBA")
a = im.split()[-1]
a = a.point(lambda v: 0 if v < 26 else v)          # 抠图残留的低透明度噪点
a = a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))

# 只保留最大连通块（去掉漂浮的小水泡与碎屑）
w, h = im.size
px = a.load()
mask = bytearray(w * h)
for y in range(h):
    row = y * w
    for x in range(w):
        if px[x, y] > 200:
            mask[row + x] = 1
seen = bytearray(w * h)
best = []
for y in range(h):
    for x in range(w):
        i = y * w + x
        if mask[i] and not seen[i]:
            q = deque([i]); seen[i] = 1; comp = []
            while q:
                j = q.popleft(); comp.append(j)
                cx, cy = j % w, j // w
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        k = ny * w + nx
                        if mask[k] and not seen[k]:
                            seen[k] = 1; q.append(k)
            if len(comp) > len(best):
                best = comp
keep = bytearray(w * h)
for j in best:
    keep[j] = 1
na = Image.new("L", (w, h), 0)
npx = na.load()
for j in range(w * h):
    if keep[j]:
        npx[j % w, j // w] = a.getpixel((j % w, j // w))
im.putalpha(na)
bb = na.getbbox()
im = im.crop(bb)
print("body bbox", bb, "->", im.size)

# 方形画布，留 6% 呼吸边
W, H = im.size
s = max(W, H)
pad = int(s * 0.055)
canvas = Image.new("RGBA", (s + 2 * pad, s + 2 * pad), (0, 0, 0, 0))
canvas.paste(im, ((canvas.width - W) // 2, (canvas.height - H) // 2), im)
master = canvas
print("master", master.size)

master.save(rf"{MAT}\app-icon-1024.png" if False else rf"{MAT}\app-icon.png")
big = master.resize((1024, 1024), Image.LANCZOS)
big.save(rf"{MAT}\app-icon-1024.png")


def out(size, path):
    master.resize((size, size), Image.LANCZOS).save(path)


out(512, rf"{ICONS}\icon.png")
out(32, rf"{ICONS}\32x32.png")
out(64, rf"{ICONS}\64x64.png")
out(128, rf"{ICONS}\128x128.png")
out(256, rf"{ICONS}\128x128@2x.png")
out(32, rf"{ICONS}\tray-32.png")
out(64, rf"{ICONS}\tray-64.png")

sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
master.resize((256, 256), Image.LANCZOS).save(
    rf"{ICONS}\icon.ico", sizes=[(s, s) for s, _ in sizes]
)
master.resize((256, 256), Image.LANCZOS).save(
    rf"{PUB}\帘镜-章鱼.ico", sizes=[(s, s) for s, _ in sizes]
)
master.resize((512, 512), Image.LANCZOS).save(rf"{PUB}\帘镜-章鱼.png")

# 交付对照：浅色/深色任务栏里 16/24/32
prev = Image.new("RGBA", (640, 200), (0, 0, 0, 0))
prev.paste(Image.new("RGBA", (640, 100), (32, 40, 52, 255)), (0, 0))
prev.paste(Image.new("RGBA", (640, 100), (238, 244, 250, 255)), (0, 100))
for half in (0, 1):
    x = 24
    for s in (16, 24, 32, 48):
        for k in (1, 2, 3):
            v = master.resize((s * k, s * k), Image.LANCZOS)
            prev.paste(v, (x, 14 + half * 100 - (s * k - 32) // 2 + (0 if k == 1 else -8)), v)
        x += s * 3 + 90
prev.save(r"E:\01_项目\xmu\帘镜\_ui_tray_preview.png")
print("ok")
