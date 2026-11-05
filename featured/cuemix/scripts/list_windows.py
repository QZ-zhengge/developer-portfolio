# 列出所有可见顶层窗口标题 + CueMix 进程状态
import ctypes
import subprocess

u = ctypes.windll.user32
u.SetProcessDPIAware()

titles = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(hwnd, _):
    if u.IsWindowVisible(hwnd):
        n = u.GetWindowTextLengthW(hwnd)
        if n > 0:
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, buf, n + 1)
            titles.append((hwnd, buf.value))
    return True

u.EnumWindows(cb, None)
for hwnd, t in titles:
    print(hwnd, repr(t))

print("---- process ----")
out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CueMix.exe"], capture_output=True, text=True)
print(out.stdout[-500:])
