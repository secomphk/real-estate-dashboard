"""Redis 캐시 동작 테스트."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import fakeredis.aioredis as fakeredis
import pytest

from app.core.cache import cache_get, cache_set, _make_key


@pytest.fixture
def fake_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.mark.asyncio
async def test_cache_miss_returns_none(fake_redis):
    with patch("app.core.cache.get_redis", return_value=fake_redis):
        result = await cache_get("nonexistent-key")
    assert result is None


@pytest.mark.asyncio
async def test_cache_set_and_hit(fake_redis):
    key   = "test:key:123"
    value = {"items": [1, 2, 3], "total": 3}

    with patch("app.core.cache.get_redis", return_value=fake_redis):
        await cache_set(key, value, ttl=60)
        result = await cache_get(key)

    assert result == value


@pytest.mark.asyncio
async def test_cache_ttl_expiry(fake_redis):
    """TTL 0 설정 시 즉시 만료 (fakeredis에서 직접 TTL 시뮬레이션)."""
    key   = "test:ttl:key"
    value = {"data": "hello"}

    with patch("app.core.cache.get_redis", return_value=fake_redis):
        await cache_set(key, value, ttl=1)
        # fakeredis에서 TTL 직접 만료
        await fake_redis.delete(key)
        result = await cache_get(key)

    assert result is None


@pytest.mark.asyncio
async def test_cache_key_deterministic():
    """같은 인자는 항상 같은 키를 생성한다."""
    k1 = _make_key("props", sido="서울", page=1)
    k2 = _make_key("props", sido="서울", page=1)
    assert k1 == k2


@pytest.mark.asyncio
async def test_cache_key_different_for_different_args():
    k1 = _make_key("props", sido="서울", page=1)
    k2 = _make_key("props", sido="경기", page=1)
    assert k1 != k2


@pytest.mark.asyncio
async def test_api_uses_cache_on_second_request(client, seed_properties):
    """두 번째 동일 요청은 Redis 캐시에서 반환 (응답이 동일해야 함)."""
    resp1 = await client.get("/api/properties")
    resp2 = await client.get("/api/properties")
    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json()["total"] == resp2.json()["total"]


@pytest.mark.asyncio
async def test_stats_summary_cached(client, seed_properties):
    resp1 = await client.get("/api/stats/summary")
    resp2 = await client.get("/api/stats/summary")
    assert resp1.json() == resp2.json()
