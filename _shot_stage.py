import subprocess, time, os, sys
import ctypes
from ctypes import wintypes
from PIL import ImageGrab

u32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    u32.SetProcessDPIAware()

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://127.0.0.1:1421/index.html"
PROFILE = os.path.join(os.environ["TEMP"], "lj_prev_" + str(int(time.time())))

query = sys.argv[1] if len(sys.argv) > 1 else ""
size = sys.argv[2] if len(sys.argv) > 2 else "1240,900"
out = sys.argv[3] if len(sys.argv) > 3 else r"E:\01_项目\xmu\帘镜\_ui_stage.png"
close_after = len(sys.argv) > 4 and sys.argv[4] == "close"

proc = subprocess.Popen([
    CHROME, f"--app={BASE}{query}", f"--user-data-dir={PROFILE}",
    f"--window-size={size}", "--window-position=120,60",
    "--no-first-run", "--no-default-browser-check", "--disable-extensions",
])
time.sleep(7)

found = []


def cb(h, l):
    if not u32.IsWindowVisible(h):
        return True
    t = ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(h, t, 256)
    if "帘镜" in t.value:
        r = wintypes.RECT()
        u32.GetWindowRect(h, ctypes.byref(r))
        found.append((h, (r.left, r.top, r.right, r.bottom)))
    return True


WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
u32.EnumWindows(WNDENUMPROC(cb), 0)
print("windows", found)

if found:
    hwnd, rect = found[-1]
    u32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)   # HWND_TOPMOST, 不抢焦点
    time.sleep(1.2)
    l, t, r, b = rect
    ImageGrab.grab().crop((l, t, r, b)).save(out)
    u32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)   # HWND_NOTOPMOST
    print("saved", out, (r - l, b - t))
    if close_after:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        print("closed")
