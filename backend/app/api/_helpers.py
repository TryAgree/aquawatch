"""API router 共用 helper（內部用，前綴 _ 表 private）。"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Pond, User


async def get_user_pond_or_404(pond_id: int, current_user: User, db: AsyncSession) -> Pond:
    """共用 lookup：強制 user 隔離 + 統一 404 envelope。

    刻意對「不存在」與「他人資源」回應同樣 404，避免列舉攻擊
    （IDOR 防線；OWASP API Security #1 對策）。
    """
    result = await db.execute(
        select(Pond).where(Pond.id == pond_id, Pond.user_id == current_user.id)
    )
    pond = result.scalar_one_or_none()
    if pond is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "POND_NOT_FOUND", "message": f"pond id={pond_id} not found"},
        )
    return pond
