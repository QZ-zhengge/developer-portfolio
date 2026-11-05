"""文件操作路由模块"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Request
from fastapi.responses import FileResponse
from typing import Optional
from pathlib import Path
import os

from database import get_session, User, OperationLog
from schemas import FileListResponse, FileInfo, UploadResponse, DeleteResponse
from services.file_service import list_directory, upload_file, download_file, delete_item, get_file_info, create_folder
from routers.auth import get_current_user

router = APIRouter(prefix="/api/files", tags=["文件操作"])


def log_operation(user_id: int, operation: str, file_name: str, file_path: str, ip_address: str, status: str = "success"):
    """记录操作日志"""
    session = get_session()
    log = OperationLog(
        user_id=user_id,
        operation=operation,
        file_name=file_name,
        file_path=file_path,
        ip_address=ip_address,
        status=status
    )
    session.add(log)
    session.commit()
    session.close()


@router.get("", response_model=FileListResponse)
async def get_files(
    path: str = "",
    current_user: User = Depends(get_current_user)
):
    """获取目录文件列表"""
    try:
        relative_path, parent_path, items = list_directory(path)
        return FileListResponse(
            current_path=relative_path,
            parent_path=parent_path,
            items=[FileInfo(**item) for item in items],
            total_count=len(items)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/upload", response_model=UploadResponse)
async def upload(
    path: str = Form(""),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    request: Request = None
):
    """上传文件"""
    success, message = upload_file(path, file, current_user.username)

    ip_address = request.client.host if request else "unknown"
    log_operation(current_user.id, "upload", file.filename, path, ip_address, "success" if success else "fail")

    if success:
        return UploadResponse(success=True, message=message, file_name=file.filename, file_path=path)
    else:
        raise HTTPException(status_code=400, detail=message)


@router.get("/download/{path:path}")
async def download(
    path: str,
    current_user: User = Depends(get_current_user),
    request: Request = None
):
    """下载文件"""
    try:
        full_path, file_name = download_file(path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    ip_address = request.client.host if request else "unknown"
    log_operation(current_user.id, "download", file_name, path, ip_address)

    return FileResponse(
        path=full_path,
        filename=file_name,
        media_type="application/octet-stream"
    )


@router.delete("/{path:path}", response_model=DeleteResponse)
async def delete(
    path: str,
    current_user: User = Depends(get_current_user),
    request: Request = None
):
    """删除文件或文件夹"""
    success, message = delete_item(path)

    ip_address = request.client.host if request else "unknown"
    file_name = Path(path).name
    log_operation(current_user.id, "delete", file_name, path, ip_address, "success" if success else "fail")

    if success:
        return DeleteResponse(success=True, message=message)
    else:
        raise HTTPException(status_code=400, detail=message)


@router.get("/info/{path:path}")
async def info(
    path: str,
    current_user: User = Depends(get_current_user)
):
    """获取文件信息"""
    try:
        return get_file_info(path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/folder")
async def create_new_folder(
    path: str = Form(""),
    folder_name: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    """创建文件夹"""
    success, message = create_folder(path, folder_name)

    if success:
        return {"success": True, "message": message}
    else:
        raise HTTPException(status_code=400, detail=message)