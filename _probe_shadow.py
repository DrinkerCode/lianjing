from PIL import Image

im = Image.open(r"E:\01_项目\xmu\帘镜\素材\图标\octopus-icon-01.png").convert("RGB")
w, h = im.size
px = im.load()
pts = [
    ("shadow-far", 1050, 1700),
    ("shadow-mid", 1024, 1640),
    ("belly", 1024, 1250),
    ("belly-low", 1024, 1420),
    ("arm", 700, 1500),
    ("bg", 200, 300),
]
for name, x, y in pts:
    r, g, b = px[x, y]
    print(f"{name:11s} ({x},{y}) rgb=({r},{g},{b}) b-r={b - r} max-min={max(r,g,b)-min(r,g,b)}")

for y in (1600, 1650, 1700):
    row = [px[x, y] for x in range(900, 1150, 25)]
    print(y, [(r, g, b) for r, g, b in row])
