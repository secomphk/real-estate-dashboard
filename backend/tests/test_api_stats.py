"""통계 API 테스트."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_summary_shape(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/summary")
    assert resp.status_code == 200
    body = resp.json()

    # 필수 필드
    assert "total_count" in body
    assert "upcoming_auctions" in body
    assert "new_today" in body
    assert isinstance(body["total_count"]["auction"], int)
    assert isinstance(body["total_count"]["onbid"], int)
    assert isinstance(body["total_count"]["naver"], int)


@pytest.mark.asyncio
async def test_summary_source_counts(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/summary")
    body = resp.json()
    tc = body["total_count"]
    # conftest seed: auction 2, onbid 2, naver 2
    assert tc["auction"] == 2
    assert tc["onbid"]   == 2
    assert tc["naver"]   == 2


@pytest.mark.asyncio
async def test_summary_avg_bid_ratio_range(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/summary")
    body = resp.json()
    ratio = body.get("avg_bid_ratio")
    if ratio is not None:
        assert 0 < ratio < 200, f"낙찰가율 이상값: {ratio}"


@pytest.mark.asyncio
async def test_price_trend_format(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/price-trend", params={"sido": "서울", "months": 12})
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    for item in items:
        assert "month"     in item
        assert "avg_price" in item
        assert "count"     in item
        # month 포맷 "YYYY-MM"
        assert len(item["month"]) == 7
        assert item["month"][4] == "-"
        assert item["avg_price"] > 0
        assert item["count"] > 0


@pytest.mark.asyncio
async def test_bid_ratio_format(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/bid-ratio")
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    for item in items:
        assert "range" in item
        assert "count" in item
        assert "%" in item["range"]
        assert item["count"] > 0


@pytest.mark.asyncio
async def test_price_trend_empty_for_unknown_region(client: AsyncClient, seed_properties):
    resp = await client.get("/api/stats/price-trend", params={"sigungu": "존재하지않는시군구"})
    assert resp.status_code == 200
    assert resp.json() == []
