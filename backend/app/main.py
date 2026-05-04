"""FastAPI 애플리케이션 진입점."""
from __future__ import annotations

import logging
import logging.config

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    admin_router,
    health_router,
    properties_router,
    regions_router,
    stats_router,
    watchlist_router,
)
from app.core.config import get_settings
from app.core.redis import close_redis
from app.middleware.error_handler import generic_error_handler, sqlalchemy_error_handler
from app.middleware.logging import RequestLoggingMiddleware

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.environment == "development" else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)

app = FastAPI(
    title="부동산 대시보드 API",
    description=(
        "서울·경기 경매(법원), 공매(온비드), 네이버 부동산 매물을 통합 조회하는 REST API.\n\n"
        "**인증**: 관리자 엔드포인트는 `X-API-Key` 헤더 필요.\n"
        "**관심 매물**: `X-Session-Id` 헤더로 비로그인 세션 구분."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ── 미들웨어 (등록 순서: 마지막 추가가 가장 먼저 실행) ──────────────────── #
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 에러 핸들러 ──────────────────────────────────────────────────────────── #
app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
app.add_exception_handler(Exception, generic_error_handler)

# ── 라우터 ───────────────────────────────────────────────────────────────── #
app.include_router(health_router)
app.include_router(properties_router)
app.include_router(stats_router)
app.include_router(regions_router)
app.include_router(watchlist_router)
app.include_router(admin_router)


# ── 라이프사이클 ─────────────────────────────────────────────────────────── #
@app.on_event("shutdown")
async def shutdown_event() -> None:
    await close_redis()


# ── 헬스체크 ─────────────────────────────────────────────────────────────── #
@app.get("/health", tags=["system"], summary="헬스 체크")
async def health() -> dict:
    return {"status": "ok", "version": app.version, "environment": settings.environment}
