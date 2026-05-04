"""전역 예외 핸들러."""
from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger("api.error")


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error("DB 오류: %s  path=%s", exc, request.url.path, exc_info=True)
    return JSONResponse(
        status_code=503,
        content={"detail": "데이터베이스 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."},
    )


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("내부 오류: %s  path=%s", exc, request.url.path, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "서버 내부 오류가 발생했습니다."},
    )
