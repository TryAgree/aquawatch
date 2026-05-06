"""/alerts CRUD 路由（T2.4）。參見 ARCHITECTURE.md §6.2、§7。

# Endpoints
- GET  /alerts?status=&level=&pond_id=&since=  列警報
- POST /alerts/{id}/resolve                    標記已處理（idempotent）

# user 隔離（IDOR）
所有 query JOIN Pond 並過濾 Pond.user_id == current_user.id。
他人 alerts 一律 404，不洩漏存在性。

# eager load
AlertRead 不含關聯欄位 → 不 eager load。
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Alert, AlertLevel, Pond, User
from app.schemas import AlertRead

router = APIRouter(prefix="/alerts")


@router.get("", response_model=list[AlertRead])
async def list_alerts(
    status_filter: Literal["open", "all"] = Query(
        default="open",
        alias="status",
        description="open=只看未處理；all=含已 resolved",
    ),
    level: AlertLevel | None = Query(default=None, description="按等級過濾"),
    pond_id: int | None = Query(default=None, description="按池過濾；省略 = 所有池"),
    since: datetime | None = Query(
        default=None,
        description="只回 triggered_at >= since 的警報（ISO 8601 含時區）；用於前端輪詢取增量",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Alert]:
    """列出警報。JOIN Pond 守 user 隔離（IDOR）。"""
    stmt = select(Alert).join(Pond).where(Pond.user_id == current_user.id)

    if status_filter == "open":
        stmt = stmt.where(Alert.resolved_at.is_(None))
    if level is not None:
        stmt = stmt.where(Alert.level == level)
    if pond_id is not None:
        stmt = stmt.where(Alert.pond_id == pond_id)
    if since is not None:
        stmt = stmt.where(Alert.triggered_at >= since)

    stmt = stmt.order_by(Alert.triggered_at.desc())

    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/{alert_id}/resolve", response_model=AlertRead)
async def resolve_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Alert:
    """標記警報已處理。idempotent：已 resolved 直接回 200，不重設 resolved_at。

    user 隔離：他人 alerts 回 404（IDOR 防線）。
    """
    # JOIN Pond 守 user 隔離
    result = await db.execute(
        select(Alert).join(Pond).where(Alert.id == alert_id, Pond.user_id == current_user.id)
    )
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "ALERT_NOT_FOUND",
                "message": f"alert id={alert_id} not found",
            },
        )

    if alert.resolved_at is None:
        alert.resolved_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(alert)
    return alert
