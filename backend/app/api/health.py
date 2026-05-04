"""상세 헬스체크 엔드포인트."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.redis import get_redis
from app.models.property import CrawlLog
from sqlalchemy import select, func

router = APIRouter(tags=["system"])


@router.get("/api/health", summary="상세 헬스체크")
async def health_detail():
    result = {"status": "ok", "db": "unknown", "redis": "unknown", "last_crawl": {}}

    # DB 연결 확인
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        result["db"] = "connected"
    except Exception as e:
        result["db"] = f"error: {e}"
        result["status"] = "degraded"

    # Redis 연결 확인
    try:
        redis = await get_redis()
        await redis.ping()
        result["redis"] = "connected"
    except Exception as e:
        result["redis"] = f"error: {e}"
        result["status"] = "degraded"

    # 소스별 마지막 크롤링 시각
    try:
        async with AsyncSessionLocal() as session:
            for src in ("auction", "onbid", "naver"):
                q = (
                    select(CrawlLog.crawled_at, CrawlLog.status)
                    .where(CrawlLog.source == src)
                    .order_by(CrawlLog.crawled_at.desc())
                    .limit(1)
                )
                row = (await session.execute(q)).first()
                result["last_crawl"][src] = {
                    "crawled_at": row.crawled_at.isoformat() if row else None,
                    "status": row.status if row else None,
                }
    except Exception:
        pass

    return result
