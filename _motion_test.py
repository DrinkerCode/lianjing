import ctypes, time
from PIL import Image, ImageChops, ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
L, T, R, B = 1463, 545, 1583, 665

a = ImageGrab.grab(bbox=(L, T, R, B), all_screens=True)
time.sleep(0.9)
b = ImageGrab.grab(bbox=(L, T, R, B), all_screens=True)

diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
bbox = diff.getbbox()
stat = sum(diff.convert("L").point(lambda v: v > 6).getdata())
print("diff bbox:", bbox, "changed px:", stat)
a.resize((360, 360), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_frame_a.png")
b.resize((360, 360), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_frame_b.png")
