"""공통 WHERE 절 빌더 — PropertyFilter → SQLAlchemy conditions."""
from __future__ import annotations

from datetime import timedelta, timezone
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.property import Property
from app.schemas.property import PropertyFilter, SortType


_SORT_MAP: dict[SortType, Any] = {
    "price_asc": Property.price.asc().nulls_last(),
    "price_desc": Property.price.desc().nulls_last(),
    "date_desc": Property.updated_at.desc(),
    "bid_count_desc": Property.bid_count.desc(),
}


def build_conditions(f: PropertyFilter) -> list:
    conds = []

    if f.source and f.source != "all":
        conds.append(Property.source == f.source)

    if f.sido and f.sido != "all":
        conds.append(Property.sido == f.sido)

    if f.sigungu:
        conds.append(Property.sigungu == f.sigungu)

    if f.property_type:
        conds.append(Property.property_type == f.property_type)

    if f.trade_type:
        conds.append(Property.trade_type == f.trade_type)

    # 가격 (만원 → 원)
    if f.price_min is not None:
        conds.append(Property.price >= f.price_min * 10_000)
    if f.price_max is not None:
        conds.append(Property.price <= f.price_max * 10_000)

    if f.area_min is not None:
        conds.append(Property.area_m2 >= f.area_min)
    if f.area_max is not None:
        conds.append(Property.area_m2 <= f.area_max)

    if f.bid_date_from:
        conds.append(Property.bid_date >= f.bid_date_from)
    if f.bid_date_to:
        conds.append(Property.bid_date <= f.bid_date_to)

    # 지도 bbox
    if f.lat_min is not None:
        conds.append(Property.lat >= f.lat_min)
    if f.lat_max is not None:
        conds.append(Property.lat <= f.lat_max)
    if f.lng_min is not None:
        conds.append(Property.lng >= f.lng_min)
    if f.lng_max is not None:
        conds.append(Property.lng <= f.lng_max)

    return conds


async def paginated_query(
    session: AsyncSession,
    f: PropertyFilter,
) -> tuple[int, list[Property]]:
    """총 건수 + 페이지 결과 반환."""
    conds = build_conditions(f)
    where = and_(*conds) if conds else True

    total_q = select(func.count()).select_from(Property).where(where)
    total_r = await session.execute(total_q)
    total: int = total_r.scalar_one()

    order = _SORT_MAP.get(f.sort, Property.updated_at.desc())
    offset = (f.page - 1) * f.size

    data_q = (
        select(Property)
        .where(where)
        .order_by(order)
        .offset(offset)
        .limit(f.size)
    )
    result = await session.execute(data_q)
    items = list(result.scalars().all())

    return total, items
