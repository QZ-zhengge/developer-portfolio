"""管理路由模块"""
from fastapi import APIRouter, Depends, Query
from typing import Optional

from database import get_session, User, OperationLog
from schemas import LogEntry, UserResponse
from routers.auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["管理"])


@router.get("/logs", response_model=list[LogEntry])
async def get_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    operation: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """获取操作日志"""
    session = get_session()
    query = session.query(OperationLog).join(User, OperationLog.user_id == User.id, isouter=True)

    if operation:
        query = query.filter(OperationLog.operation == operation)

    logs = query.order_by(OperationLog.created_at.desc()).offset(offset).limit(limit).all()

    result = []
    for log in logs:
        username = session.query(User).filter(User.id == log.user_id).first().username if log.user_id else None
        result.append(LogEntry(
            id=log.id,
            username=username,
            operation=log.operation,
            file_name=log.file_name or "",
            file_path=log.file_path or "",
            ip_address=log.ip_address or "",
            created_at=log.created_at,
            status=log.status or ""
        ))

    session.close()
    return result


@router.get("/users", response_model=list[UserResponse])
async def get_users(
    current_user: User = Depends(get_current_user)
):
    """获取用户列表"""
    session = get_session()
    users = session.query(User).all()
    session.close()
    return [UserResponse.model_validate(u) for u in users]


@router.get("/stats")
async def get_stats(current_user: User = Depends(get_current_user)):
    """获取统计信息"""
    session = get_session()
    total_users = session.query(User).count()
    total_logs = session.query(OperationLog).count()
    session.close()
    return {
        "total_users": total_users,
        "total_operations": total_logs
    }