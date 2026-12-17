import ctypes, time
from PIL import Image, ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32 = ctypes.windll.user32

x, y = 1243, 748
user32.SetCursorPos(x, y)
time.sleep(0.15)
user32.mouse_event(0x0002, 0, 0, 0, 0)
time.sleep(0.05)
user32.mouse_event(0x0004, 0, 0, 0, 0)
time.sleep(1.6)

im = ImageGrab.grab(all_screens=True)
# panel 360x520 logical @1.25 = 450x650, anchored around the bubble
im.crop((1120, 40, 1660, 760)).save(r"E:\01_项目\xmu\帘镜\_raw_panel.png")
im.crop((1120, 40, 1660, 760)).resize((540, 720), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_ui_panel.png")
print(im.size)
