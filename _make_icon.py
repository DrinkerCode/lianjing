import os
from PIL import Image, ImageDraw, ImageFilter

SRC = r"E:\01_项目\xmu\帘镜\素材\图标\octopus-icon-01.png"
OUT_DIR = r"E:\01_项目\xmu\帘镜\素材\图标"
ICON_DIR = r"E:\01_项目\xmu\帘镜\app\src-tauri\icons"

raw = Image.open(SRC).convert("RGB")

# subject bbox: anything clearly not near-white
g = raw.convert("L").point(lambda v: 0 if v > 244 else 255)
bbox = g.getbbox()
subject = raw.crop(bbox)
sw, sh = subject.size

side = max(sw, sh)
canvas_side = int(round(side * 1.10))
tile = Image.new("RGB", (canvas_side, canvas_side), (255, 255, 255))
tile.paste(subject, ((canvas_side - sw) // 2, (canvas_side - sh) // 2))

# rounded-square mask
S = 1024
tile = tile.resize((S, S), Image.LANCZOS)
r = int(S * 0.19)
mask = Image.new("L", (S * 4, S * 4), 0)
d = ImageDraw.Draw(mask)
d.rounded_rectangle([0, 0, S * 4 - 1, S * 4 - 1], radius=r * 4, fill=255)
mask = mask.resize((S, S), Image.LANCZOS)

icon = Image.new("RGBA", (S, S), (0, 0, 0, 0))
icon.paste(tile, (0, 0), mask)

# thin blue inner ring so the white tile reads on a white desktop
ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
dr = ImageDraw.Draw(ring)
dr.rounded_rectangle([2, 2, S - 3, S - 3], radius=r, outline=(196, 222, 250, 255), width=3)
icon = Image.alpha_composite(icon, ring)

icon.save(os.path.join(OUT_DIR, "octopus-icon.png"))
icon.save(os.path.join(OUT_DIR, "octopus-icon-1024.png"))

ico_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
icon.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT_DIR, "octopus-icon.ico"), sizes=ico_sizes)


def save(size, name):
    icon.resize((size, size), Image.LANCZOS).save(os.path.join(ICON_DIR, name), optimize=True)


save(32, "32x32.png")
save(64, "64x64.png")
save(128, "128x128.png")
save(256, "128x128@2x.png")
save(512, "icon.png")
icon.resize((256, 256), Image.LANCZOS).save(os.path.join(ICON_DIR, "icon.ico"), sizes=ico_sizes)

# preview on two backgrounds
for name, col in [("_ui_crop.png", (231, 242, 255)), ("_ui_crop2.png", (32, 44, 58))]:
    bg = Image.new("RGBA", (S, S), col + (255,))
    bg.alpha_composite(icon)
    bg.convert("RGB").resize((300, 300), Image.LANCZOS).save(os.path.join(r"E:\01_项目\xmu\帘镜", name))

print("bbox", bbox, "subject", subject.size)
