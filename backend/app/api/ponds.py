"""/ponds CRUD 路由（T2.1）。參見 ARCHITECTURE.md §6.2。

# eager load 策略
- list（GET /ponds）：不 eager load 任何關聯。列表頁僅顯示 pond 自身欄位。
- detail（GET /ponds/{id}）：不 eager load。PondRead 不含關聯欄位。
- 之後 T2.3 GET /ponds/{id}/latest 才會載入 readings；T2.4 alerts 同。

# user 隔離（IDOR 防線）
所有 query 都加 `where(Pond.user_id == current_user.id)`，避免 user 跨界
存取 / 修改他人資源。即使是查不到也回 404（不是 403），不洩漏資源存在性。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Pond, User
from app.schemas import PondCreate, PondRead, PondUpdate

router = APIRouter(prefix="/ponds")


async def _get_user_pond_or_404(pond_id: int, current_user: User, db: AsyncSession) -> Pond:
    """共用 lookup：強制 user 隔離 + 統一 404 envelope。

    刻意對「不存在」與「他人資源」回應同樣 404，避免列舉攻擊
    （見 tests/api/test_ponds.py::test_get_pond_404_for_other_user_pond 註解）。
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


@router.get("", response_model=list[PondRead])
async def list_ponds(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Pond]:
    """列出當前 user 的所有池。不 eager load 任何關聯。"""
    result = await db.execute(select(Pond).where(Pond.user_id == current_user.id).order_by(Pond.id))
    return list(result.scalars().all())


@router.get("/{pond_id}", response_model=PondRead)
async def get_pond(
    pond_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Pond:
    """單池詳情。不 eager load 任何關聯。"""
    return await _get_user_pond_or_404(pond_id, current_user, db)


@router.post("", response_model=PondRead, status_code=status.HTTP_201_CREATED)
async def create_pond(
    payload: PondCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Pond:
    """建立新池。user_id 由 dependency 注入，client 不可指定。"""
    pond = Pond(**payload.model_dump(), user_id=current_user.id)
    db.add(pond)
    await db.commit()
    await db.refresh(pond)
    return pond


@router.patch("/{pond_id}", response_model=PondRead)
async def update_pond(
    pond_id: int,
    payload: PondUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Pond:
    """部分更新。stocked_at 由 schema 排除，client 傳會 422。"""
    pond = await _get_user_pond_or_404(pond_id, current_user, db)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(pond, field, value)
    await db.commit()
    await db.refresh(pond)
    return pond
