import os
from collections import deque
from PIL import Image, ImageFilter

SRC = r"E:\01_项目\xmu\帘镜\素材\图标\octopus-icon-01.png"
OUT = r"E:\01_项目\xmu\帘镜\素材\章鱼"
os.makedirs(OUT, exist_ok=True)

im = Image.open(SRC).convert("RGBA")
w, h = im.size
px = im.load()

is_bg = bytearray(w * h)
for y in range(h):
    row = y * w
    for x in range(w):
        r, g, b, _ = px[x, y]
        mx = max(r, g, b)
        mn = min(r, g, b)
        # 近白 / 低饱和的浅灰阴影都算背景候选
        if (mn >= 236) or (mx - mn <= 24 and mx >= 198):
            is_bg[row + x] = 1

# 从四边泛洪，只有与外界连通的背景才抹掉（眼白、高光这类内部白点会被保留）
seen = bytearray(w * h)
q = deque()
for x in range(w):
    for y in (0, h - 1):
        i = y * w + x
        if is_bg[i] and not seen[i]:
            seen[i] = 1
            q.append(i)
for y in range(h):
    for x in (0, w - 1):
        i = y * w + x
        if is_bg[i] and not seen[i]:
            seen[i] = 1
            q.append(i)

while q:
    i = q.popleft()
    y, x = divmod(i, w)
    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        if 0 <= nx < w and 0 <= ny < h:
            j = ny * w + nx
            if is_bg[j] and not seen[j]:
                seen[j] = 1
                q.append(j)

alpha = Image.new("L", (w, h), 255)
ap = alpha.load()
for y in range(h):
    row = y * w
    for x in range(w):
        if seen[row + x]:
            ap[x, y] = 0
alpha = alpha.filter(ImageFilter.GaussianBlur(1.1))

out = im.copy()
out.putalpha(alpha)

bbox = out.getbbox()
subj = out.crop(bbox)
sw, sh = subj.size
side = max(sw, sh)
cs = int(round(side * 1.08))
canvas = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
canvas.paste(subj, ((cs - sw) // 2, (cs - sh) // 2), subj)

canvas.resize((768, 768), Image.LANCZOS).save(os.path.join(OUT, "octopus-pet.png"))
canvas.resize((192, 192), Image.LANCZOS).save(os.path.join(OUT, "octopus-pet-192.png"))
canvas.resize((96, 96), Image.LANCZOS).save(os.path.join(OUT, "octopus-pet-96.png"))

# 对照预览：浅色 / 深色桌面
for name, col in [("_ui_bubble.png", (238, 244, 252)), ("_ui_crop.png", (32, 42, 56))]:
    bg = Image.new("RGBA", (96, 96), col + (255,))
    bg.alpha_composite(canvas.resize((96, 96), Image.LANCZOS))
    bg.convert("RGB").resize((384, 384), Image.LANCZOS).save(os.path.join(r"E:\01_项目\xmu\帘镜", name))

print("bbox", bbox, "canvas", canvas.size)
