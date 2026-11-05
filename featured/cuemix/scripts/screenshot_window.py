# 把 CueMix 窗口置前并单独截取该窗口
import ctypes
import time
from PIL import ImageGrab

u = ctypes.windll.user32
u.SetProcessDPIAware()

TITLE = "CueMix 耳返工作台"
h = u.FindWindowW(None, TITLE)
if not h:
    print("window not found")
    raise SystemExit(1)

# SW_RESTORE 再置前，防止窗口处于最小化
u.ShowWindow(h, 9)
u.SetForegroundWindow(h)
time.sleep(0.8)

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

r = RECT()
u.GetWindowRect(h, ctypes.byref(r))
w, ht = r.right - r.left, r.bottom - r.top
print("rect", r.left, r.top, w, ht)

img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
img.save(r"C:\Users\developer\AppData\Local\Temp\cuemix_win.png")
print("saved", img.size)
