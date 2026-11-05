"""
管理端服务 (端口 8010)
"""
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
import jwt
import os
import sys
import uuid
from datetime import datetime, timedelta

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
import db

security = HTTPBearer()


def create_admin_token():
    expire = datetime.utcnow() + timedelta(hours=config.ADMIN_TOKEN_EXPIRE_HOURS)
    payload = {"role": "admin", "exp": expire}
    return jwt.encode(payload, config.SECRET_KEY, algorithm=config.ALGORITHM)


def verify_admin_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        if payload.get("role") != "admin":
            raise HTTPException(status_code=403, detail="无效权限")
        return True
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="无效的认证令牌")


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 确保 static 目录存在
admin_static = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(admin_static, exist_ok=True)
app.mount("/static", StaticFiles(directory=admin_static), name="static")


# ========== 登录 ==========
class AdminLogin(BaseModel):
    password: str


@app.post("/api/admin/login")
def admin_login(login: AdminLogin):
    print(f"[管理端] 登录尝试: {login.password[:3]}***")
    if login.password != config.ADMIN_PASSWORD:
        print(f"[管理端] 密码错误")
        raise HTTPException(status_code=401, detail="密码错误")
    token = create_admin_token()
    print(f"[管理端] 登录成功")
    return {"access_token": token, "token_type": "bearer"}


# ========== 表管理 ==========
@app.get("/api/admin/tables", dependencies=[Depends(verify_admin_token)])
def get_tables():
    tables = db.get_all_tables()
    print(f"[管理端] 获取表列表: {tables}")
    return {"tables": tables}


@app.get("/api/admin/table/{table_name}", dependencies=[Depends(verify_admin_token)])
def get_table_data(table_name: str, province_id: Optional[int] = None):
    tables = db.get_all_tables()
    if table_name not in tables:
        raise HTTPException(status_code=404, detail="表不存在")

    print(f"[管理端] 获取表数据: {table_name}, province_id={province_id}")

    # 如果是城市表且传了省份ID，则过滤
    if table_name == "cities" and province_id:
        data = db.get_cities_by_province(province_id)
        columns = db.get_table_columns(table_name)
        return {"data": data, "columns": columns}

    data = db.get_table_data(table_name)
    columns = db.get_table_columns(table_name)
    return {"data": data, "columns": columns}


# 更新记录
class UpdateRequest(BaseModel):
    data: Dict[str, Any]


@app.put("/api/admin/table/{table_name}/{record_id}", dependencies=[Depends(verify_admin_token)])
def update_record(table_name: str, record_id: int, req: UpdateRequest):
    tables = db.get_all_tables()
    if table_name not in tables:
        raise HTTPException(status_code=404, detail="表不存在")
    print(f"[管理端] 更新记录: {table_name}/{record_id}, data={req.data}")
    rows_affected = db.update_record(table_name, record_id, req.data)
    if rows_affected == 0:
        raise HTTPException(status_code=404, detail="记录不存在或未修改")
    return {"message": "更新成功"}


# 删除记录
@app.delete("/api/admin/table/{table_name}/{record_id}", dependencies=[Depends(verify_admin_token)])
def delete_record(table_name: str, record_id: int):
    tables = db.get_all_tables()
    if table_name not in tables:
        raise HTTPException(status_code=404, detail="表不存在")
    print(f"[管理端] 删除记录: {table_name}/{record_id}")
    rows_affected = db.delete_record(table_name, record_id)
    if rows_affected == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"message": "删除成功"}


# 新增记录
class InsertRequest(BaseModel):
    data: Dict[str, Any]


@app.post("/api/admin/table/{table_name}", dependencies=[Depends(verify_admin_token)])
def insert_record(table_name: str, req: InsertRequest):
    tables = db.get_all_tables()
    if table_name not in tables:
        raise HTTPException(status_code=404, detail="表不存在")
    print(f"[管理端] 新增记录: {table_name}, data={req.data}")
    new_id = db.insert_record(table_name, req.data)
    return {"message": "新增成功", "id": new_id}


# 上传客服微信二维码
@app.post("/api/admin/upload/wechat_qr/{agent_id}", dependencies=[Depends(verify_admin_token)])
def upload_wechat_qr(agent_id: int, file: UploadFile = File(...)):
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    print(f"[管理端] 上传微信二维码: agent_id={agent_id}, filename={file.filename}")

    # 保存到 static 目录
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'png'
    filename = f"wechat_qr_{agent_id}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join("static", filename)

    with open(filepath, "wb") as f:
        content = file.file.read()
        f.write(content)

    # 更新数据库
    db.update_record("agents", agent_id, {"wechat_qr": f"/static/{filename}"})
    print(f"[管理端] 二维码上传成功: /static/{filename}")
    return {"message": "上传成功", "url": f"/static/{filename}"}


# 前端页面
@app.get("/")
def root():
    print("[管理端] 访问首页")
    static_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    return FileResponse(os.path.join(static_path, "index.html"))


# ========== 在线人数配置 ==========
class OnlineConfigUpdate(BaseModel):
    online_min: Optional[int] = None
    online_max: Optional[int] = None
    online_count: Optional[int] = None


@app.get("/api/admin/online_config", dependencies=[Depends(verify_admin_token)])
def get_online_config():
    """获取在线人数配置"""
    print("[管理端] 获取在线人数配置")
    config = db.get_online_config()
    return {
        "online_min": int(config.get('online_min', {}).get('value', 1000)),
        "online_max": int(config.get('online_max', {}).get('value', 5000)),
        "online_count": int(config.get('online_count', {}).get('value', 3000))
    }


@app.put("/api/admin/online_config", dependencies=[Depends(verify_admin_token)])
def update_online_config(req: OnlineConfigUpdate):
    """更新在线人数配置"""
    print(f"[管理端] 更新在线人数配置: {req}")

    if req.online_min is not None:
        db.update_site_config('online_min', str(req.online_min))
    if req.online_max is not None:
        db.update_site_config('online_max', str(req.online_max))
    if req.online_count is not None:
        db.update_site_config('online_count', str(req.online_count))

    return {"message": "配置更新成功"}


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("🚀 启动管理端服务...")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8010, log_level="info")
