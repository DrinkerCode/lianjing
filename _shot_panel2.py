import ctypes, time
from ctypes import wintypes
from PIL import ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32 = ctypes.windll.user32

# 气泡窗口在 (0,414)，物理 120x120，点中心展开面板
user32.SetCursorPos(60, 474)
time.sleep(0.2)
user32.mouse_event(0x0002, 0, 0, 0, 0)
time.sleep(0.06)
user32.mouse_event(0x0004, 0, 0, 0, 0)
time.sleep(1.8)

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
    w, h = rect.right - rect.left, rect.bottom - rect.top
    print(title, rect.left, rect.top, w, h)
    if w > 300:
        im = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
        im.save(r"E:\01_项目\xmu\帘镜\_ui_panel.png")
        print("panel shot", im.size)
