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
    ServicePdfReq, AgreementPdfReq,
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

    content = file.file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 5MB")
    with open(path, "wb") as fp:
        fp.write(content)

    # 写入数据库
    svc.update_record("agents", agent_id, {"wechat_qr": f"/uploads/{filename}"})
    return {"message": "上传成功", "url": f"/uploads/{filename}"}


@router.post("/api/admin/upload/agent_photo/{agent_id}")
def upload_agent_photo(agent_id: int, file: UploadFile = File(...), admin=Depends(verify_admin)):
    """上传真客服展示图片（保存到 uploads/agents/{agent_id}/ 目录）"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "jpg"
    filename = f"photo_{uuid.uuid4().hex[:8]}.{ext}"

    from core import uploads_dir
    agent_dir = os.path.join(uploads_dir(), "agents", str(agent_id))
    os.makedirs(agent_dir, exist_ok=True)
    path = os.path.join(agent_dir, filename)

    content = file.file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 10MB")
    with open(path, "wb") as fp:
        fp.write(content)

    url = f"/uploads/agents/{agent_id}/{filename}"
    svc.update_record("agents", agent_id, {"photo": url})
    return {"message": "上传成功", "url": url}


@router.post("/api/admin/upload/fake_agent_photo/{agent_id}")
def upload_fake_agent_photo(agent_id: int, file: UploadFile = File(...), admin=Depends(verify_admin)):
    """上传假客服展示图片（保存到 uploads/fake_agents/{agent_id}/ 目录）"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图片文件")

    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "jpg"
    filename = f"photo_{uuid.uuid4().hex[:8]}.{ext}"

    from core import uploads_dir
    agent_dir = os.path.join(uploads_dir(), "fake_agents", str(agent_id))
    os.makedirs(agent_dir, exist_ok=True)
    path = os.path.join(agent_dir, filename)

    content = file.file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 10MB")
    with open(path, "wb") as fp:
        fp.write(content)

    url = f"/uploads/fake_agents/{agent_id}/{filename}"
    svc.update_record("fake_agents", agent_id, {"photo": url})
    return {"message": "上传成功", "url": url}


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


# ── 服务介绍 PDF ────────────────────────────────────────────────────────────
@router.get("/api/admin/service_pdf", response_model=ServicePdfReq)
def get_service_pdf(admin=Depends(verify_admin)):
    """获取服务介绍 PDF 配置"""
    result = svc.get_service_pdf()
    return ServicePdfReq(url=result.get("url", ""), title=result.get("title", "服务详情"))


@router.put("/api/admin/service_pdf", response_model=MessageResp)
def update_service_pdf(req: ServicePdfReq, admin=Depends(verify_admin)):
    """保存服务介绍 PDF 链接（上传由文件接口负责，本接口仅保存 URL 和标题）"""
    svc.save_service_pdf(req.url, req.title)
    return MessageResp(message="PDF 配置保存成功")


@router.post("/api/admin/upload/service_pdf")
def upload_service_pdf(
    file: UploadFile = File(...),
    admin=Depends(verify_admin),
):
    """上传服务介绍 PDF 文件，返回访问 URL"""
    from core import uploads_dir

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    filename = f"service_pdf_{uuid.uuid4().hex[:8]}.pdf"
    path = os.path.join(uploads_dir(), filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    content = file.file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小不能超过 20MB")
    with open(path, "wb") as fp:
        fp.write(content)

    url = f"/uploads/{filename}"
    svc.save_service_pdf(url, file.filename or "服务详情")
    return {"message": "上传成功", "url": url, "title": file.filename}



# ── 用户协议 PDF ────────────────────────────────────────────────────
@router.get("/api/admin/agreement_pdf")
def get_agreement_pdf(admin=Depends(verify_admin)):
    """获取用户协议 PDF 配置"""
    result = svc.get_agreement_pdf()
    return AgreementPdfReq(url=result.get("url", ""), title=result.get("title", "用户协议"))


@router.put("/api/admin/agreement_pdf")
def update_agreement_pdf(req: AgreementPdfReq, admin=Depends(verify_admin)):
    """更新用户协议 PDF（清除或手动设置 URL）"""
    svc.save_agreement_pdf(req.url, req.title)
    return MessageResp(message="协议 PDF 配置保存成功")


@router.post("/api/admin/upload/agreement_pdf")
def upload_agreement_pdf(
    file: UploadFile = File(...),
    admin=Depends(verify_admin),
):
    """上传用户协议 PDF 文件，返回访问 URL"""
    from core import uploads_dir

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    filename = f"agreement_pdf_{uuid.uuid4().hex[:8]}.pdf"
    path = os.path.join(uploads_dir(), filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    content = file.file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小不能超过 20MB")
    with open(path, "wb") as fp:
        fp.write(content)

    url = f"/uploads/{filename}"
    svc.save_agreement_pdf(url, file.filename or "用户协议")
    return {"message": "上传成功", "url": url, "title": file.filename}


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
