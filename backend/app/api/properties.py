"""매물 목록 / 상세 / 지도 API."""
from __future__ import annotations

import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.query_builder import build_conditions, paginated_query
from app.core.cache import cache_get, cache_set, _make_key
from app.core.config import get_settings
from app.models.property import Property
from app.schemas.property import (
    PropertyDetailResponse,
    PropertyFilter,
    PropertyListResponse,
    PropertyMapItem,
    PropertyResponse,
)

router = APIRouter(prefix="/api/properties", tags=["properties"])
settings = get_settings()


def _filter_from_query(
    source: str | None = Query(None),
    sido: str | None = Query(None),
    sigungu: str | None = Query(None),
    property_type: str | None = Query(None),
    trade_type: str | None = Query(None),
    price_min: int | None = Query(None, ge=0),
    price_max: int | None = Query(None, ge=0),
    area_min: float | None = Query(None, ge=0),
    area_max: float | None = Query(None, ge=0),
    bid_date_from: str | None = Query(None),
    bid_date_to: str | None = Query(None),
    sort: str = Query("date_desc"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    lat_min: float | None = Query(None),
    lat_max: float | None = Query(None),
    lng_min: float | None = Query(None),
    lng_max: float | None = Query(None),
) -> PropertyFilter:
    from datetime import date as dt
    def _d(s: str | None):
        if not s:
            return None
        try:
            return dt.fromisoformat(s)
        except ValueError:
            return None

    return PropertyFilter(
        source=source, sido=sido, sigungu=sigungu,
        property_type=property_type, trade_type=trade_type,
        price_min=price_min, price_max=price_max,
        area_min=area_min, area_max=area_max,
        bid_date_from=_d(bid_date_from), bid_date_to=_d(bid_date_to),
        sort=sort, page=page, size=size,
        lat_min=lat_min, lat_max=lat_max, lng_min=lng_min, lng_max=lng_max,
    )


@router.get("", response_model=PropertyListResponse, summary="매물 목록 조회")
async def list_properties(
    f: PropertyFilter = Depends(_filter_from_query),
    session: AsyncSession = Depends(db_session),
):
    """필터 + 페이지네이션으로 매물 목록을 반환합니다. Redis TTL 10분."""
    cache_key = _make_key("props_list", **f.model_dump())
    cached = await cache_get(cache_key)
    if cached:
        return cached

    total, items = await paginated_query(session, f)
    resp = PropertyListResponse(
        total=total,
        page=f.page,
        size=f.size,
        items=[PropertyResponse.model_validate(p) for p in items],
    )
    payload = resp.model_dump(mode="json")
    await cache_set(cache_key, payload, settings.cache_ttl_list)
    return payload


@router.get("/map", response_model=list[PropertyMapItem], summary="지도용 좌표 목록")
async def map_properties(
    f: PropertyFilter = Depends(_filter_from_query),
    session: AsyncSession = Depends(db_session),
):
    """좌표가 있는 매물만 경량 포맷으로 반환합니다. Redis TTL 5분."""
    cache_key = _make_key("props_map", **f.model_dump())
    cached = await cache_get(cache_key)
    if cached:
        return cached

    conds = build_conditions(f)
    conds.append(Property.lat.isnot(None))
    conds.append(Property.lng.isnot(None))

    q = (
        select(Property)
        .where(and_(*conds))
        .order_by(Property.updated_at.desc())
        .limit(2000)   # 지도 최대 2000핀
    )
    result = await session.execute(q)
    items = [PropertyMapItem.model_validate(p) for p in result.scalars()]
    payload = [i.model_dump(mode="json") for i in items]
    await cache_set(cache_key, payload, settings.cache_ttl_map)
    return payload


@router.get("/{property_id}", response_model=PropertyDetailResponse, summary="매물 상세 조회")
async def get_property(
    property_id: UUID,
    session: AsyncSession = Depends(db_session),
):
    """매물 단건 상세 조회 (raw_data 포함)."""
    cache_key = _make_key("prop_detail", property_id)
    cached = await cache_get(cache_key)
    if cached:
        return cached

    result = await session.execute(select(Property).where(Property.id == property_id))
    prop = result.scalar_one_or_none()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="매물을 찾을 수 없습니다.")

    resp = PropertyDetailResponse.model_validate(prop)
    payload = resp.model_dump(mode="json")
    await cache_set(cache_key, payload, settings.cache_ttl_list)
    return payload
