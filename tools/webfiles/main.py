"""私有云盘 - FastAPI 主入口"""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from database import init_db, create_database_if_not_exists
from routers import auth, files, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    try:
        create_database_if_not_exists()
        init_db()
        print("数据库初始化完成")
    except Exception as e:
        print(f"数据库初始化失败: {e}")

    from services.file_service import get_root_directory
    root_dir = get_root_directory()
    Path(root_dir).mkdir(parents=True, exist_ok=True)
    print(f"存储目录: {root_dir}")

    # 自动创建 init_admin 账户（如果不存在）
    from database import get_session, User
    import bcrypt
    session = get_session()
    existing = session.query(User).filter(User.username == "admin").first()
    if not existing:
        init_admin = User(
            username="admin",
            password_hash=bcrypt.hashpw("admin".encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            role="init_admin"
        )
        session.add(init_admin)
        session.commit()
        print("初始化账户 admin/init_admin 已自动创建")
    session.close()

    yield  # 应用运行中

    # 关闭时（如果需要清理资源可在此处处理）
    print("应用关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="私有云盘",
    description="私有云文件管理工具",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(files.router)
app.include_router(admin.router)


@app.get("/", response_class=HTMLResponse)
async def root():
    """根路径返回登录页"""
    with open("templates/login.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/index", response_class=HTMLResponse)
async def index():
    """文件管理页面"""
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/static/{path:path}")
async def static_files(request: Request, path: str):
    """静态文件"""
    static_path = Path("static") / path
    if static_path.exists() and static_path.is_file():
        return FileResponse(str(static_path))
    raise HTTPException(status_code=404, detail="文件未找到")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)