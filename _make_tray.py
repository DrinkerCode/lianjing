import sys
from PIL import Image, ImageDraw, ImageFilter

SRC = r"E:\01_项目\xmu\帘镜\素材\章鱼\octopus-pet.png"
OUT = r"E:\01_项目\xmu\帘镜\app\src-tauri\icons"

im = Image.open(SRC).convert("RGBA")
print("src", im.size)
bbox = im.split()[-1].getbbox()
print("alpha bbox", bbox)

# 头部：取 bbox 上部 72%（含眼睛与部分触手），左右留边
x0, y0, x1, y1 = bbox
w, h = x1 - x0, y1 - y0
head_h = int(h * 0.74)
head = im.crop((x0, y0, x1, y0 + head_h))

# 方形画布 + 内边距
hw, hh = head.size
side = max(hw, hh)
pad = int(side * 0.06)
canvas = Image.new("RGBA", (side + pad * 2, side + pad * 2), (0, 0, 0, 0))
canvas.paste(head, ((canvas.width - hw) // 2, (canvas.height - hh) // 2), head)

# 白色描边：把 alpha 膨胀，垫一层白
a = canvas.split()[-1]
dil = a.filter(ImageFilter.MaxFilter(9))
white = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
white.putalpha(dil.point(lambda v: 255 if v > 40 else 0))
out = Image.alpha_composite(white, canvas)

for s in (16, 24, 32, 64, 128):
    r = out.resize((s, s), Image.LANCZOS)
    r.save(rf"{OUT}\tray-{s}.png")
    # 预览版（放深色底）
out.resize((256, 256), Image.LANCZOS).save(r"C:\Users\Administrator\AppData\Local\Temp\lj_tray_preview.png")

# 深/浅底对照
prev = Image.new("RGBA", (700, 260), (0, 0, 0, 0))
d = ImageDraw.Draw(prev)
d.rectangle([0, 0, 340, 260], fill=(32, 40, 52, 255))
d.rectangle([350, 0, 700, 260], fill=(236, 243, 250, 255))
for i, s in enumerate((16, 24, 32, 64)):
    big = out.resize((s, s), Image.LANCZOS).resize((s * 4, s * 4), Image.NEAREST)
    prev.paste(big, (20 + i * 80, 40), big)
    prev.paste(big, (370 + i * 80, 40), big)
prev.save(r"E:\01_项目\xmu\帘镜\_ui_tray_preview.png")
print("ok")
