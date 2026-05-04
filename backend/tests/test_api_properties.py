"""매물 API 통합 테스트."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_properties_returns_200(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties")
    assert resp.status_code == 200
    body = resp.json()
    assert "total" in body
    assert "items" in body
    assert "page"  in body
    assert "size"  in body


@pytest.mark.asyncio
async def test_list_properties_pagination(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"size": 2, "page": 1})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) <= 2
    assert body["page"] == 1
    assert body["size"] == 2
    assert body["total"] == 6


@pytest.mark.asyncio
async def test_filter_by_source_auction_only(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"source": "auction"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(p["source"] == "auction" for p in items)
    assert all(p["source"] != "naver" for p in items)


@pytest.mark.asyncio
async def test_filter_by_source_naver_only(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"source": "naver"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(p["source"] == "naver" for p in items)


@pytest.mark.asyncio
async def test_filter_by_sido_seoul(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"sido": "서울"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(p["sido"] == "서울" for p in items)
    assert all(p["sido"] != "경기" for p in items)


@pytest.mark.asyncio
async def test_filter_by_price_range(client: AsyncClient, seed_properties):
    # 최소 2억(만원 단위: 20000), 최대 6억(60000)
    resp = await client.get("/api/properties", params={"price_min": 20_000, "price_max": 60_000})
    assert resp.status_code == 200
    items = resp.json()["items"]
    for p in items:
        if p["price"] is not None:
            assert 200_000_0000 <= p["price"] <= 600_000_0000


@pytest.mark.asyncio
async def test_filter_by_sigungu(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"sigungu": "강남구"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(p["sigungu"] == "강남구" for p in items)


@pytest.mark.asyncio
async def test_sort_price_asc(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"sort": "price_asc"})
    assert resp.status_code == 200
    prices = [p["price"] for p in resp.json()["items"] if p["price"] is not None]
    assert prices == sorted(prices)


@pytest.mark.asyncio
async def test_property_detail_found(client: AsyncClient, seed_properties):
    prop_id = str(seed_properties[0].id)
    resp = await client.get(f"/api/properties/{prop_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == prop_id
    assert "raw_data" in body


@pytest.mark.asyncio
async def test_property_detail_not_found(client: AsyncClient, seed_properties):
    import uuid
    resp = await client.get(f"/api/properties/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_map_pins_only_with_coords(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties/map")
    assert resp.status_code == 200
    pins = resp.json()
    for pin in pins:
        assert pin["lat"] is not None
        assert pin["lng"] is not None
        assert "source" in pin
        assert "property_type" in pin


@pytest.mark.asyncio
async def test_page_size_max_100(client: AsyncClient, seed_properties):
    resp = await client.get("/api/properties", params={"size": 999})
    assert resp.status_code == 422   # Pydantic validation error


@pytest.mark.asyncio
async def test_regions_endpoint(client: AsyncClient, seed_properties):
    resp = await client.get("/api/regions")
    assert resp.status_code == 200
    regions = resp.json()
    assert isinstance(regions, list)
    for r in regions:
        assert "sido" in r
        assert "sigungu_list" in r
        assert isinstance(r["sigungu_list"], list)
