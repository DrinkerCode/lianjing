import ctypes, time
from ctypes import wintypes
from PIL import Image, ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32 = ctypes.windll.user32

# 点一下气泡中心，让面板展开
user32.SetCursorPos(1523, 605)
time.sleep(0.2)
user32.mouse_event(0x0002, 0, 0, 0, 0)
time.sleep(0.05)
user32.mouse_event(0x0004, 0, 0, 0, 0)
time.sleep(1.6)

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
    if "面板" in title:
        im = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
        im.save(r"E:\01_项目\xmu\帘镜\_raw_panel.png")
        im.save(r"E:\01_项目\xmu\帘镜\_ui_panel.png")
        print("panel shot", im.size)
