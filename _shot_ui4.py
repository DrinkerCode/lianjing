import ctypes, time
from ctypes import wintypes
from PIL import ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
u = ctypes.windll.user32


def click(x, y):
    u.SetCursorPos(x, y)
    time.sleep(0.16)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.05)
    u.mouse_event(0x0004, 0, 0, 0, 0)


WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def windows():
    found = []

    @WNDENUMPROC
    def cb(hwnd, _):
        if not u.IsWindowVisible(hwnd):
            return True
        n = u.GetWindowTextLengthW(hwnd)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, b, n + 1)
            if "帘镜" in b.value:
                r = wintypes.RECT()
                u.GetWindowRect(hwnd, ctypes.byref(r))
                found.append((b.value, r.left, r.top, r.right, r.bottom))
        return True

    u.EnumWindows(cb, 0)
    return found


wins = windows()
b = [w for w in wins if "气泡" in w[0]][0]
click((b[1] + b[3]) // 2, (b[2] + b[4]) // 2)
time.sleep(1.6)

wins = windows()
p = [w for w in wins if "气泡" not in w[0]][0]
print("panel", p)
ImageGrab.grab(bbox=p[1:], all_screens=True).save(r"E:\01_项目\xmu\帘镜\_ui_panel.png")

# 齿轮：面板内 x≈402/450，y≈40/650
click(p[1] + 385, p[2] + 42)
time.sleep(0.9)
ImageGrab.grab(bbox=p[1:], all_screens=True).save(r"E:\01_项目\xmu\帘镜\_ui_settings.png")
print("ok")
