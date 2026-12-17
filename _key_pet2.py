import os
from collections import deque
from PIL import Image, ImageFilter

SRC = r"E:\01_项目\xmu\帘镜\素材\章鱼\octopus-pet-v2.png"
OUT = r"E:\01_项目\xmu\帘镜\素材\章鱼"

im = Image.open(SRC).convert("RGBA")
w, h = im.size
px = im.load()

# 只要“接近纯白”的像素才算背景候选；手臂上那圈白描边会保留下来当高光
cand = bytearray(w * h)
for y in range(h):
    row = y * w
    for x in range(w):
        r, g, b, _ = px[x, y]
        mx = max(r, g, b)
        mn = min(r, g, b)
        if mn >= 244 and (mx - mn) <= 6:
            cand[row + x] = 1

seen = bytearray(w * h)
q = deque()
for x in range(w):
    for y in (0, h - 1):
        i = y * w + x
        if cand[i] and not seen[i]:
            seen[i] = 1
            q.append(i)
for y in range(h):
    for x in (0, w - 1):
        i = y * w + x
        if cand[i] and not seen[i]:
            seen[i] = 1
            q.append(i)

while q:
    i = q.popleft()
    y, x = divmod(i, w)
    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if 0 <= nx < w and 0 <= ny < h:
            j = ny * w + nx
            if cand[j] and not seen[j]:
                seen[j] = 1
                q.append(j)

alpha = Image.new("L", (w, h), 255)
ap = alpha.load()
for y in range(h):
    row = y * w
    for x in range(w):
        if seen[row + x]:
            ap[x, y] = 0

# 边缘再做一次“与白的距离”羽化，避免硬锯齿
alpha = alpha.filter(ImageFilter.GaussianBlur(1.4))

out = im.copy()
out.putalpha(alpha)
bbox = out.getbbox()
subj = out.crop(bbox)
sw, sh = subj.size
side = max(sw, sh)
cs = int(round(side * 1.06))
canvas = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
canvas.paste(subj, ((cs - sw) // 2, (cs - sh) // 2), subj)

canvas.resize((768, 768), Image.LANCZOS).save(os.path.join(OUT, "octopus-pet.png"))
canvas.resize((192, 192), Image.LANCZOS).save(os.path.join(OUT, "octopus-pet-192.png"))

for name, col in [("_ui_bubble.png", (238, 244, 252)), ("_ui_crop.png", (32, 42, 56))]:
    bg = Image.new("RGBA", (128, 128), col + (255,))
    bg.alpha_composite(canvas.resize((112, 112), Image.LANCZOS), (8, 8))
    bg.convert("RGB").resize((384, 384), Image.LANCZOS).save(os.path.join(r"E:\01_项目\xmu\帘镜", name))

print("bbox", bbox, "canvas", canvas.size)
