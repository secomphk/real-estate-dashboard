"""통계 API — KPI 요약, 가격 추이, 낙찰가율."""
from __future__ import annotations

from datetime import date, timedelta, timezone
from datetime import datetime as dt

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, case, extract, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.core.cache import _make_key, cache_get, cache_set
from app.core.config import get_settings
from app.models.property import CrawlLog, Property
from app.schemas.stats import BidRatioItem, PriceTrendItem, RegionTree, SourceCount, SummaryResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])
settings = get_settings()


@router.get("/summary", response_model=SummaryResponse, summary="대시보드 KPI 요약")
async def summary(session: AsyncSession = Depends(db_session)):
    cache_key = "stats:summary"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    # 소스별 건수
    count_q = select(Property.source, func.count().label("cnt")).group_by(Property.source)
    count_r = await session.execute(count_q)
    count_map = {row.source: row.cnt for row in count_r}

    # 감정가 대비 최저가 평균 (경매/공매)
    ratio_q = select(
        func.avg(
            (Property.price.cast("float") / func.nullif(Property.appraisal, 0)) * 100
        )
    ).where(
        and_(
            Property.trade_type.in_(["경매", "공매"]),
            Property.price.isnot(None),
            Property.appraisal.isnot(None),
            Property.appraisal > 0,
        )
    )
    ratio_r = await session.execute(ratio_q)
    avg_ratio = ratio_r.scalar()

    # 이번 주 경매 예정 건수 (오늘 ~ 7일 후)
    today = date.today()
    upcoming_q = select(func.count()).where(
        and_(
            Property.bid_date >= today,
            Property.bid_date <= today + timedelta(days=7),
            Property.trade_type.in_(["경매", "공매"]),
        )
    )
    upcoming_r = await session.execute(upcoming_q)
    upcoming = upcoming_r.scalar_one()

    # 오늘 신규 등록
    today_start = dt.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    new_q = select(func.count()).where(Property.created_at >= today_start)
    new_r = await session.execute(new_q)
    new_today = new_r.scalar_one()

    # 마지막 크롤링 시각
    last_q = select(func.max(CrawlLog.crawled_at))
    last_r = await session.execute(last_q)
    last_updated = last_r.scalar()

    resp = SummaryResponse(
        total_count=SourceCount(
            auction=count_map.get("auction", 0),
            onbid=count_map.get("onbid", 0),
            naver=count_map.get("naver", 0),
        ),
        avg_bid_ratio=round(avg_ratio, 1) if avg_ratio else None,
        upcoming_auctions=upcoming,
        new_today=new_today,
        last_updated=last_updated,
    )
    payload = resp.model_dump(mode="json")
    await cache_set(cache_key, payload, settings.cache_ttl_stats)
    return payload


@router.get("/price-trend", response_model=list[PriceTrendItem], summary="지역별 평균 가격 추이")
async def price_trend(
    sido: str | None = Query(None),
    sigungu: str | None = Query(None),
    property_type: str | None = Query(None),
    months: int = Query(12, ge=1, le=36),
    session: AsyncSession = Depends(db_session),
):
    cache_key = _make_key("stats_trend", sido, sigungu, property_type, months)
    cached = await cache_get(cache_key)
    if cached:
        return cached

    conds = [
        Property.price.isnot(None),
        Property.created_at >= func.now() - text(f"interval '{months} months'"),
    ]
    if sido and sido != "all":
        conds.append(Property.sido == sido)
    if sigungu:
        conds.append(Property.sigungu == sigungu)
    if property_type:
        conds.append(Property.property_type == property_type)

    q = (
        select(
            func.to_char(Property.created_at, "YYYY-MM").label("month"),
            func.avg(Property.price).cast("bigint").label("avg_price"),
            func.count().label("count"),
        )
        .where(and_(*conds))
        .group_by(text("month"))
        .order_by(text("month"))
    )
    result = await session.execute(q)
    rows = [
        PriceTrendItem(month=r.month, avg_price=r.avg_price, count=r.count)
        for r in result
    ]
    payload = [r.model_dump() for r in rows]
    await cache_set(cache_key, payload, settings.cache_ttl_stats)
    return payload


@router.get("/bid-ratio", response_model=list[BidRatioItem], summary="낙찰가율 분포 (경매)")
async def bid_ratio(session: AsyncSession = Depends(db_session)):
    cache_key = "stats:bid_ratio"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    # 10% 단위 버킷 분류
    ratio_expr = (Property.price.cast("float") / func.nullif(Property.appraisal, 0) * 100)
    bucket_expr = func.floor(ratio_expr / 10) * 10

    q = (
        select(
            bucket_expr.label("bucket"),
            func.count().label("count"),
        )
        .where(
            and_(
                Property.trade_type.in_(["경매", "공매"]),
                Property.price.isnot(None),
                Property.appraisal.isnot(None),
                Property.appraisal > 0,
                ratio_expr.between(0, 150),
            )
        )
        .group_by(text("bucket"))
        .order_by(text("bucket"))
    )
    result = await session.execute(q)
    rows = [
        BidRatioItem(range=f"{int(r.bucket)}~{int(r.bucket)+10}%", count=r.count)
        for r in result
    ]
    payload = [r.model_dump() for r in rows]
    await cache_set(cache_key, payload, settings.cache_ttl_stats)
    return payload
