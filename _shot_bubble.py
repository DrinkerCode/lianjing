import ctypes, time
from PIL import Image, ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
time.sleep(0.4)

L, T = 1173, 678
im = ImageGrab.grab(bbox=(L, T, L + 140, T + 140), all_screens=True)
im.save(r"E:\01_项目\xmu\帘镜\_raw_bubble.png")
im.resize((560, 560), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_ui_bubble.png")
print(im.size)
