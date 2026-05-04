"""지역 목록 API."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.core.cache import cache_get, cache_set
from app.models.property import Property
from app.schemas.stats import RegionTree

router = APIRouter(prefix="/api/regions", tags=["regions"])


@router.get("", response_model=list[RegionTree], summary="시도 → 시군구 트리 목록")
async def list_regions(session: AsyncSession = Depends(db_session)):
    """DB에 실제 존재하는 sido/sigungu 조합을 반환합니다. TTL 30분."""
    cache_key = "regions:tree"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    q = (
        select(Property.sido, Property.sigungu)
        .distinct()
        .order_by(Property.sido, Property.sigungu)
    )
    result = await session.execute(q)
    rows = result.all()

    tree: dict[str, list[str]] = {}
    for sido, sigungu in rows:
        tree.setdefault(sido, []).append(sigungu)

    resp = [RegionTree(sido=sido, sigungu_list=sgg) for sido, sgg in sorted(tree.items())]
    payload = [r.model_dump() for r in resp]
    await cache_set(cache_key, payload, 1800)
    return payload
