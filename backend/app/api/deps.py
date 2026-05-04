"""FastAPI 의존성 주입."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.redis import get_redis


async def db_session(session: AsyncSession = Depends(get_db)) -> AsyncSession:
    return session


async def verify_admin_key(x_api_key: str = Header(..., alias="X-API-Key")) -> None:
    settings = get_settings()
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API key")
