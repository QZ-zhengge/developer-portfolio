"""云盘文件路由：上传、下载、删除、容量统计。"""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..config import settings
from ..database import get_conn
from ..deps import get_current_user, get_user_used_bytes
from ..models import FileOut, QuotaOut

router = APIRouter(prefix="/api/files", tags=["files"])


def _user_dir(user_id: int) -> Path:
    d = settings.storage_root / str(user_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _classify(filename: str, mime: str | None) -> str:
    name = filename.lower()
    if mime and mime.startswith("image/"):
        return "image"
    if any(name.endswith(ext) for ext in (".md", ".txt", ".doc", ".docx", ".pdf")):
        return "document"
    if any(name.endswith(ext) for ext in (".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".go", ".rs", ".dart")):
        return "code"
    return "other"


@router.get("", response_model=list[FileOut])
def list_files(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, filename, size, mime_type, kind, created_at FROM files "
            "WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/quota", response_model=QuotaOut)
def quota(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        used = get_user_used_bytes(conn, user["id"])
    quota_bytes = int(user["quota_bytes"])
    return QuotaOut(
        quota_bytes=quota_bytes,
        used_bytes=used,
        free_bytes=max(0, quota_bytes - used),
    )


@router.post("", response_model=FileOut, status_code=201)
async def upload_file(user: dict = Depends(get_current_user), file: UploadFile = File(...)):
    contents = await file.read()
    size = len(contents)
    with get_conn() as conn:
        used = get_user_used_bytes(conn, user["id"])
    if used + size > int(user["quota_bytes"]):
        raise HTTPException(status_code=413, detail="超出配额，无法上传")

    stored_name = f"{uuid.uuid4().hex}_{file.filename}"
    target = _user_dir(user["id"]) / stored_name
    target.write_bytes(contents)

    mime = file.content_type
    kind = _classify(file.filename or "", mime)
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO files (user_id, filename, stored_name, size, mime_type, kind) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], file.filename or stored_name, stored_name, size, mime, kind),
        )
        fid = cur.lastrowid
        row = conn.execute(
            "SELECT id, filename, size, mime_type, kind, created_at FROM files WHERE id = ?",
            (fid,),
        ).fetchone()
    return dict(row)


@router.get("/{file_id}/download")
def download_file(file_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM files WHERE id = ? AND user_id = ?",
            (file_id, user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="文件不存在")
    path = _user_dir(user["id"]) / row["stored_name"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="文件已丢失")
    return FileResponse(path, filename=row["filename"])


@router.delete("/{file_id}", status_code=204)
def delete_file(file_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM files WHERE id = ? AND user_id = ?",
            (file_id, user["id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="文件不存在")
        conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
    path = _user_dir(user["id"]) / row["stored_name"]
    if path.exists():
        try:
            os.remove(path)
        except OSError:
            pass
