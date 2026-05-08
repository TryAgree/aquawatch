"""FastAPI 入口。參見 ARCHITECTURE.md §3.1、§6。

T2.1 起掛載業務 router（ponds 為起點）。所有錯誤回應統一走
{"error": {"code": "...", "message": "..."}} envelope（架構書 §6.1）。
"""

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.alerts import router as alerts_router
from app.api.ponds import router as ponds_router
from app.api.readings import router as readings_router
from app.api.status import router as status_router
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Pond

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """應用啟動 / 關閉時的初始化動作。

    T6.4 升級：lifespan 內冪等地建立 schema + auto-seed demo data。
    Render free tier 無持久化磁碟，cold start 後 SQLite 重置；auto-seed 確保
    每位訪客看到一致的展示樣貌（A/B/C 三池 + 警報 baseline）。

    冪等性：
    - schema 用 `Base.metadata.create_all`（CREATE TABLE IF NOT EXISTS）
    - seed 先 `SELECT COUNT(*) FROM ponds`，> 0 跳過
    """
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger.info("AquaWatch 啟動 (env=%s, log_level=%s)", settings.app_env, settings.log_level)

    # 1. 冪等的 schema 建立（取代 alembic 在 production 跑）
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("DB 連線成功 + schema 已就緒 (url=%s)", settings.database_url)

    # 2. 冪等的 demo seed（生產環境 cold start 後自動重建展示資料）
    if settings.app_env == "prod":
        async with SessionLocal() as session:
            count_result = await session.execute(select(func.count()).select_from(Pond))
            pond_count = count_result.scalar_one()
            if pond_count == 0:
                logger.info("[lifespan] No ponds detected, running auto-seed...")
                # import 局部化：dev 環境若 simulator 缺失不影響 startup
                from app.seed_db import seed as run_seed

                result = await run_seed(session)
                logger.info(
                    "[lifespan] Auto-seed done: user=%s, ponds=%s, readings=%d",
                    result.user_id,
                    result.pond_ids,
                    result.readings_count,
                )
            else:
                logger.info("[lifespan] %d ponds exist, skipping seed", pond_count)

    yield

    await engine.dispose()
    logger.info("AquaWatch 結束")


app = FastAPI(
    title="AquaWatch API",
    # TODO(T6.1): 改用 importlib.metadata.version("aquawatch-backend") 同步 pyproject.toml
    version="0.1.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# CORS（T6.4）— 預設含 dev port，production 由 env var 覆寫成 vercel domain
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# 全域 Exception Handlers — 統一 error envelope（架構書 §6.1）
# 註冊順序必須在 include_router 之前，否則被覆蓋。
# 由 tests/api/test_ponds.py::test_validation_error_returns_envelope_format 守護。
# ---------------------------------------------------------------------------
def _envelope(code: str, message: str, **extra: Any) -> dict[str, Any]:
    """產生統一錯誤 envelope。"""
    body: dict[str, Any] = {"code": code, "message": message}
    body.update(extra)
    return {"error": body}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """改寫 HTTPException 為 envelope 格式。

    若 detail 已是 {"code","message"} 形態（業務碼自帶），直接包進 envelope；
    否則生出通用 code（HTTP_<status>）。
    """
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail and "message" in detail:
        body = {"error": detail}
    else:
        body = _envelope(
            code=f"HTTP_{exc.status_code}",
            message=str(detail) if detail is not None else "",
        )
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """改寫 Pydantic 驗證錯誤為 envelope，保留 details 供 dev 除錯。

    用 jsonable_encoder 處理 errors()：Pydantic v2 在 ValueError 場景下
    ctx 會含原始 exception 物件，預設 JSON encoder 無法序列化。
    """
    return JSONResponse(
        status_code=422,
        content=_envelope(
            code="VALIDATION_ERROR",
            message="Request payload failed validation",
            details=jsonable_encoder(exc.errors()),
        ),
    )


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(ponds_router, prefix="/api/v1", tags=["ponds"])
app.include_router(readings_router, prefix="/api/v1", tags=["readings"])
app.include_router(status_router, prefix="/api/v1", tags=["status"])
app.include_router(alerts_router, prefix="/api/v1", tags=["alerts"])


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    """/health 回應 schema。"""

    status: str
    version: str
    timestamp: str


@app.get("/api/v1/health", response_model=HealthResponse, tags=["health"])
async def health() -> HealthResponse:
    """健康檢查端點，供部署平台與監控用。"""
    return HealthResponse(
        status="ok",
        # TODO(T6.1): 與 app.version 一起改用 importlib.metadata 同步 pyproject.toml
        version="0.1.0",
        timestamp=datetime.now(UTC).isoformat(),
    )
