"""
app/static/index_html.py - 旧模块兼容层

此文件已废弃，内容已迁移到 frontend/public/welcome.html
"""
HTML = open(
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "public", "welcome.html"),
    "r", encoding="utf-8"
).read()
