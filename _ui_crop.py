import ctypes, sys
from ctypes import wintypes
from PIL import Image, ImageGrab

u32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    u32.SetProcessDPIAware()

# 找 Chrome 应用窗口（标题含“帘镜”）
hits = []


def cb(h, l):
    if not u32.IsWindowVisible(h):
        return True
    t = ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(h, t, 256)
    if "帘镜" in t.value:
        r = wintypes.RECT()
        u32.GetWindowRect(h, ctypes.byref(r))
        hits.append((t.value, (r.left, r.top, r.right, r.bottom)))
    return True


WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
u32.EnumWindows(WNDENUMPROC(cb), 0)
print(hits)

if len(sys.argv) > 3:
    x0, y0, x1, y1 = (int(v) for v in sys.argv[1:5])
    out = sys.argv[5] if len(sys.argv) > 5 else r"E:\01_项目\xmu\帘镜\_ui_crop.png"
    scale = float(sys.argv[6]) if len(sys.argv) > 6 else 3.0
    img = ImageGrab.grab().crop((x0, y0, x1, y1))
    img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img.save(out)
    print("saved", out, img.size)
