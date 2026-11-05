"""
apps/admin_app/router.py - 管理端路由定义
"""
from __future__ import annotations

import os
import uuid
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import HTMLResponse

from core import verify_admin, get_sync_conn, static_dir
from core.security import bearer
from apps.admin_app.models import (
    AdminLoginReq, TableUpdateReq, TableInsertReq, OnlineConfigReq,
    AdminTokenResp, TablesResp, TableDataResp, OnlineConfigResp,
    AdminsResp, MessageResp, InsertResp,
)
from apps.admin_app import service as svc

router = APIRouter(tags=["管理端"])


# ── 页面 ─────────────────────────────────────────────────────────────────────────
@router.get("/admin", response_class=HTMLResponse)
def admin_page():
    """管理端页面"""
    path = os.path.join(static_dir(), "admin_app", "index.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# ── 登录 ─────────────────────────────────────────────────────────────────────
@router.post("/api/admin/login", response_model=AdminTokenResp)
def admin_login(req: AdminLoginReq):
    """管理员登录"""
    result = svc.admin_login(req.username, req.password)
    if not result:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return AdminTokenResp(**result)


# ── 表管理 ────────────────────────────────────────────────────────────────────
@router.get("/api/admin/tables", response_model=TablesResp)
def list_tables(admin=Depends(verify_admin)):
    """获取所有表名"""
    tables = svc.get_all_tables()
    return TablesResp(tables=tables)


@router.get("/api/admin/table/{table}", response_model=TableDataResp)
def get_table(
    table: str,
    province_id: int = Query(None),
    admin=Depends(verify_admin),
):
    """获取表数据"""
    tables = svc.get_all_tables()
    if table not in tables:
        raise HTTPException(status_code=404, detail="表不存在")

    data = svc.get_table_data(table, province_id)
    columns = svc.get_table_columns(table)
    return TableDataResp(data=data, columns=columns)


@router.post("/api/admin/table/{table}", response_model=InsertResp)
def insert_row(table: str, req: TableInsertReq, admin=Depends(verify_admin)):
    """新增记录"""
    tables = svc.get_all_tables()
    if table not in tables:
        raise HTTPException(status_code=404, detail="表不存在")

    new_id = svc.insert_record(table, req.data)
    return InsertResp(message="新增成功", id=new_id)


@router.put("/api/admin/table/{table}/{rid}", response_model=MessageResp)
def update_row(
    table: str,
    rid: int,
    req: TableUpdateReq,
    admin=Depends(verify_admin),
):
    """更新记录"""
    tables = svc.get_all_tables()
    if table not in tables:
        raise HTTPException(status_code=404, detail="表不存在")

    rows = svc.update_record(table, rid, req.data)
    if rows == 0:
        raise HTTPException(status_code=404, detail="记录不存在或未修改")
    return MessageResp(message="更新成功")


@router.delete("/api/admin/table/{table}/{rid}", response_model=MessageResp)
def delete_row(table: str, rid: int, admin=Depends(verify_admin)):
    """删除记录"""
    tables = svc.get_all_tables()
    if table not in tables:
        raise HTTPException(status_code=404, detail="表不存在")

    rows = svc.delete_record(table, rid)
    if rows == 0:
        raise HTTPException(status_code=404, detail="记录不存在")
    return MessageResp(message="删除成功")


# ── 上传 ─────────────────────────────────────────────────────────────────────
@router.post("/api/admin/upload/agent_qr/{agent_id}")
def upload_agent_qr(agent_id: int, file: UploadFile = File(...), admin=Depends(verify_admin)):
    """上传客服微信二维码"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "png"
    filename = f"agent_qr_{agent_id}_{uuid.uuid4().hex[:8]}.{ext}"

    from core import uploads_dir
    path = os.path.join(uploads_dir(), filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "wb") as fp:
        fp.write(file.file.read())

    # 写入数据库
    svc.update_record("agents", agent_id, {"wechat_qr": f"/uploads/{filename}"})
    return {"message": "上传成功", "url": f"/uploads/{filename}"}


# ── 在线人数配置 ─────────────────────────────────────────────────────────────
@router.get("/api/admin/online_config", response_model=OnlineConfigResp)
def get_online_config(admin=Depends(verify_admin)):
    """获取在线人数配置"""
    cfg = svc.get_online_config()
    return OnlineConfigResp(**cfg)


@router.put("/api/admin/online_config", response_model=MessageResp)
def set_online_config(req: OnlineConfigReq, admin=Depends(verify_admin)):
    """更新在线人数配置"""
    if req.online_min is not None:
        svc.update_site_config("online_min", str(req.online_min))
    if req.online_max is not None:
        svc.update_site_config("online_max", str(req.online_max))
    if req.online_count is not None:
        svc.update_site_config("online_count", str(req.online_count))
    return MessageResp(message="配置更新成功")


# ── 管理员账户 ────────────────────────────────────────────────────────────────
@router.get("/api/admin/admins", response_model=AdminsResp)
def list_admins(admin=Depends(verify_admin)):
    """获取管理员列表"""
    admins = svc.get_admins()
    return AdminsResp(admins=admins)


@router.post("/api/admin/admins", response_model=InsertResp)
def create_admin_account(req: TableInsertReq, admin=Depends(verify_admin)):
    """创建管理员账户"""
    data = req.data.copy()
    if "password" not in data:
        raise HTTPException(status_code=400, detail="密码不能为空")
    new_id = svc.create_admin(data["username"], data["password"])
    return InsertResp(message="创建成功", id=new_id)


@router.delete("/api/admin/admins/{aid}", response_model=MessageResp)
def delete_admin_account(aid: int, admin=Depends(verify_admin)):
    """删除管理员账户"""
    rows = svc.delete_admin(aid)
    if rows == 0:
        raise HTTPException(status_code=404, detail="管理员不存在")
    return MessageResp(message="删除成功")


# ── 用户协议 ───────────────────────────────────────────────────────────────
@router.post("/api/admin/agreement")
async def upload_agreement(file: UploadFile = File(...), admin=Depends(verify_admin)):
    """上传用户协议（支持 .txt 和 .docx）"""
    name = file.filename or ""
    if name.endswith(".txt"):
        content = (await file.read()).decode("utf-8")
    elif name.endswith((".docx", ".doc")):
        import io
        from docx import Document
        content = "\n".join(
            p.text for p in Document(io.BytesIO(await file.read())).paragraphs
            if p.text.strip()
        )
    else:
        raise HTTPException(status_code=400, detail="仅支持 .txt / .docx 文件")

    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM agreement LIMIT 1")
            row = cur.fetchone()
            if row:
                cur.execute(
                    "UPDATE agreement SET content = %s WHERE id = %s",
                    (content, row["id"]),
                )
            else:
                cur.execute("INSERT INTO agreement (content) VALUES (%s)", (content,))
            conn.commit()
    finally:
        conn.close()

    return {"message": "协议更新成功"}
