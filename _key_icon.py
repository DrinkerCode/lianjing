import os, math
from PIL import Image

SRC = r"E:\01_项目\xmu\帘镜\素材\图标\octopus-icon-01.png"
im = Image.open(SRC).convert("RGB")
w, h = im.size
px = im.load()

alpha_img = Image.new("L", (w, h))
ap = alpha_img.load()
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        mn = min(r, g, b)
        a = (238 - mn) / 46.0
        if a < 0:
            a = 0.0
        elif a > 1:
            a = 1.0
        ap[x, y] = int(a * 255)

out = im.convert("RGBA")
out.putalpha(alpha_img)
bbox = out.getbbox()
out = out.crop(bbox)
sw, sh = out.size
side = max(sw, sh)
pad = 0.05
cs = int(round(side * (1 + pad * 2)))
canvas = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
canvas.paste(out, ((cs - sw) // 2, (cs - sh) // 2), out)

canvas.resize((1024, 1024), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\素材\图标\octopus-icon.png")

bg = Image.new("RGBA", (1024, 1024), (231, 242, 255, 255))
bg.alpha_composite(canvas.resize((1024, 1024), Image.LANCZOS))
bg.convert("RGB").resize((360, 360), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_ui_crop.png")
print("ok", out.size)
