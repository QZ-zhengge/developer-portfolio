"""AI 配置路由：增删改查，API key 加密存储。"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException

from ..crypto import decrypt, encrypt
from ..database import get_conn
from ..deps import get_current_user
from ..models import AIConfigIn, AIConfigOut, AIConfigSummary

router = APIRouter(prefix="/api/ai-configs", tags=["ai-config"])


@router.get("", response_model=list[AIConfigSummary])
def list_configs(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, base_url, model, created_at FROM ai_configs WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("", response_model=AIConfigSummary, status_code=201)
def create_config(body: AIConfigIn, user: dict = Depends(get_current_user)):
    enc = encrypt(body.api_key)
    extra_json = json.dumps(body.extra) if body.extra else None
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO ai_configs (user_id, name, base_url, api_key_enc, model, extra) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], body.name, body.base_url, enc, body.model, extra_json),
        )
        cid = cur.lastrowid
        row = conn.execute(
            "SELECT id, name, base_url, model, created_at FROM ai_configs WHERE id = ?",
            (cid,),
        ).fetchone()
    return dict(row)


@router.get("/{config_id}", response_model=AIConfigOut)
def get_config(config_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM ai_configs WHERE id = ? AND user_id = ?",
            (config_id, user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="配置不存在")
    extra = json.loads(row["extra"]) if row["extra"] else None
    return AIConfigOut(
        id=row["id"],
        name=row["name"],
        base_url=row["base_url"],
        api_key=decrypt(row["api_key_enc"]),
        model=row["model"],
        extra=extra,
        created_at=row["created_at"],
    )


@router.put("/{config_id}", response_model=AIConfigSummary)
def update_config(config_id: int, body: AIConfigIn, user: dict = Depends(get_current_user)):
    enc = encrypt(body.api_key)
    extra_json = json.dumps(body.extra) if body.extra else None
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE ai_configs SET name=?, base_url=?, api_key_enc=?, model=?, extra=? "
            "WHERE id=? AND user_id=?",
            (body.name, body.base_url, enc, body.model, extra_json, config_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="配置不存在")
        row = conn.execute(
            "SELECT id, name, base_url, model, created_at FROM ai_configs WHERE id = ?",
            (config_id,),
        ).fetchone()
    return dict(row)


@router.delete("/{config_id}", status_code=204)
def delete_config(config_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM ai_configs WHERE id = ? AND user_id = ?",
            (config_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="配置不存在")
