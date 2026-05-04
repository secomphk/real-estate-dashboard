"""카카오 로컬 API 기반 주소 → 좌표 변환 (Redis 캐시 TTL 30일)."""
from __future__ import annotations

import hashlib
import json
import logging
import os
from typing import Optional

import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

load_dotenv()
logger = logging.getLogger(__name__)

_KAKAO_URL = "https://dapi.kakao.com/v2/local/search/address.json"
_CACHE_TTL = 60 * 60 * 24 * 30  # 30일

_redis: aioredis.Redis | None = None


def _get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis


def _cache_key(address: str) -> str:
    digest = hashlib.sha256(address.encode()).hexdigest()[:16]
    return f"geo:{digest}"


async def geocode(address: str) -> tuple[Optional[float], Optional[float]]:
    """주소 → (lat, lng). 실패 시 (None, None)."""
    api_key = os.getenv("KAKAO_REST_API_KEY")
    if not api_key:
        logger.warning("KAKAO_REST_API_KEY 미설정 — 좌표 변환 불가")
        return None, None

    redis = _get_redis()
    cache_key = _cache_key(address)

    cached = await redis.get(cache_key)
    if cached:
        data = json.loads(cached)
        return data["lat"], data["lng"]

    result = await _call_kakao(address, api_key)

    # 도로명 실패 시 지번 주소로 재시도 (주소 뒤 쪽 단어 제거해 상위 주소로)
    if result is None and len(address.split()) > 2:
        short_addr = " ".join(address.split()[:-1])
        result = await _call_kakao(short_addr, api_key)

    if result:
        await redis.setex(cache_key, _CACHE_TTL, json.dumps({"lat": result[0], "lng": result[1]}))
        return result

    return None, None


async def _call_kakao(address: str, api_key: str) -> Optional[tuple[float, float]]:
    headers = {"Authorization": f"KakaoAK {api_key}"}
    params = {"query": address, "analyze_type": "similar", "size": 1}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(3),
                wait=wait_exponential(min=1, max=5),
                retry=retry_if_exception_type((httpx.HTTPError,)),
                reraise=True,
            ):
                with attempt:
                    resp = await client.get(_KAKAO_URL, headers=headers, params=params)
                    resp.raise_for_status()
                    docs = resp.json().get("documents", [])
                    if docs:
                        x = float(docs[0]["x"])  # lng
                        y = float(docs[0]["y"])  # lat
                        return y, x
        except Exception as exc:
            logger.debug("카카오 지오코딩 실패 [%s]: %s", address, exc)

    return None
