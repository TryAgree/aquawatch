"""FastAPI 入口。參見 ARCHITECTURE.md §3.1、§6。

本檔僅暴露 GET /api/v1/health。
業務 router（ponds / readings / alerts / reports）於 Phase 2 起加入。
"""

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from pydantic import BaseModel

from app.config import settings
from app.database import engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """應用啟動 / 關閉時的初始化動作。"""
    # 設定 logging（依 settings.log_level）
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger.info("AquaWatch 啟動 (env=%s, log_level=%s)", settings.app_env, settings.log_level)

    # 觸發 SQLite 檔案建立（async engine 首次連線即會落檔）
    async with engine.begin():
        pass
    logger.info("DB 連線成功 (url=%s)", settings.database_url)

    yield

    # 關閉時釋放連線池
    await engine.dispose()
    logger.info("AquaWatch 結束")


app = FastAPI(
    title="AquaWatch API",
    # TODO(T6.1): 改用 importlib.metadata.version("aquawatch-backend") 同步 pyproject.toml
    version="0.1.0",
    lifespan=lifespan,
)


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
