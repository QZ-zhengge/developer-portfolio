# 全屏截图（PIL 的 ImageGrab 在 Windows 上直接可用）
from PIL import ImageGrab
import sys

img = ImageGrab.grab()
img.save(r"C:\Users\developer\AppData\Local\Temp\cuemix_screen.png")
print("saved", img.size)
