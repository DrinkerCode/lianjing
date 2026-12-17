import ctypes
from ctypes import wintypes
from PIL import Image, ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)

user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

found = []


@WNDENUMPROC
def cb(hwnd, _):
    if not user32.IsWindowVisible(hwnd):
        return True
    n = user32.GetWindowTextLengthW(hwnd)
    if n:
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if "帘镜" in buf.value:
            found.append((hwnd, buf.value))
    return True


user32.EnumWindows(cb, 0)

rect = wintypes.RECT()
for hwnd, title in found:
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    print(title, rect.left, rect.top, rect.right, rect.bottom)
    if "气泡" in title:
        im = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
        im.save(r"E:\01_项目\xmu\帘镜\_raw_bubble.png")
        im.resize((im.width * 4, im.height * 4), Image.LANCZOS).save(r"E:\01_项目\xmu\帘镜\_ui_bubble.png")
        print("shot", im.size)
