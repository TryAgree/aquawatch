"""共用 FastAPI dependencies。

本模組集中所有 endpoint 共用的 dependency function，
讓 T5.x 真實認證實作時只需改 get_current_user 一處。
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User


async def get_current_user(
    db: AsyncSession = Depends(get_db),
) -> User:
    """回傳當前使用者。

    Demo 階段固定回傳 username='demo' 的 user（架構書 §5.2）。
    若該 user 不存在 → 503，附完整可複製貼上的修復指令。

    TODO(T5.x): 替換為真實 JWT/session 認證；屆時所有 endpoint 不需修改。
    """
    result = await db.execute(select(User).where(User.username == "demo"))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "DEMO_USER_NOT_SEEDED",
                "message": (
                    "Demo user not found. Run "
                    "`cd backend && uv run python -m app.reset_db` "
                    "to seed the database."
                ),
            },
        )
    return user
