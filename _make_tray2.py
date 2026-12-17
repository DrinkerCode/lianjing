from PIL import Image, ImageFilter, ImageDraw

SRC = r"E:\01_项目\xmu\帘镜\素材\章鱼\octopus-pet.png"
im = Image.open(SRC).convert("RGBA")
a = im.split()[-1]
print("size", im.size, "bbox", a.getbbox())

# 去掉抠图残留的小白点：形态学开运算（先膨胀再腐蚀）
a2 = a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
im.putalpha(a2)
bbox = a2.getbbox()
im = im.crop(bbox)
print("cropped", im.size)

W, H = im.size
# 1) 全身（去掉左侧水泡：从身体左缘开始裁）
body_x0 = int(W * 0.26)
full = im.crop((body_x0, 0, W, H))
# 2) 头脸（上部 66%）
head = im.crop((body_x0, 0, W, int(H * 0.66)))
# 3) 头脸+一点触手（上部 80%）
head2 = im.crop((body_x0, 0, W, int(H * 0.80)))


def square(img, pad=0.05):
    w, h = img.size
    s = max(w, h)
    p = int(s * pad)
    c = Image.new("RGBA", (s + 2 * p, s + 2 * p), (0, 0, 0, 0))
    c.paste(img, ((c.width - w) // 2, (c.height - h) // 2), img)
    return c


def glow(img, radius=9, color=(74, 158, 240), alpha=90):
    """在身体外加一圈它自己的蓝色柔光，浅色任务栏也能立住"""
    a = img.split()[-1]
    d = a.filter(ImageFilter.MaxFilter(radius)).filter(ImageFilter.GaussianBlur(radius * 0.8))
    layer = Image.new("RGBA", img.size, color + (0,))
    layer.putalpha(d.point(lambda v: int(v * alpha / 255)))
    return Image.alpha_composite(layer, img)


variants = {
    "full": square(full, 0.04),
    "full_glow": square(glow(full)), 
    "head": square(head, 0.04),
    "head_glow": square(glow(head)),
    "head2_glow": square(glow(head2)),
}

# 对照图：深/浅底 × 16/24/32/64
labels = list(variants.keys())
cell = 150
prev = Image.new("RGBA", (cell * len(labels) + 40, 4 * 170 + 60), (0, 0, 0, 0))
d = ImageDraw.Draw(prev)
d.rectangle([0, 0, prev.width, prev.height // 2], fill=(30, 38, 50, 255))
d.rectangle([0, prev.height // 2, prev.width, prev.height], fill=(238, 244, 250, 255))
for ci, name in enumerate(labels):
    for ri, s in enumerate((16, 24, 32)):
        for half in (0, 1):
            for k in range(1, 4):
                v = variants[name].resize((s * k, s * k), Image.LANCZOS)
                x = 30 + ci * cell + (k - 1) * s * 2 + (0 if k < 3 else 0)
                y = 20 + half * (prev.height // 2) + ri * 46
                prev.paste(v, (x, y), v)
prev.save(r"E:\01_项目\xmu\帘镜\_ui_tray_preview.png")

for name, img in variants.items():
    for s in (32,):
        img.resize((s, s), Image.LANCZOS).save(rf"E:\01_项目\xmu\帘镜\_tray_{name}_{s}.png")
print("done", {k: v.size for k, v in variants.items()})
