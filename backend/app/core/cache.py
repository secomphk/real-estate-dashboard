"""Redis 캐시 데코레이터 & 헬퍼."""
from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable
from functools import wraps
from typing import Any

from app.core.redis import get_redis

logger = logging.getLogger(__name__)


def _make_key(prefix: str, *args: Any, **kwargs: Any) -> str:
    raw = f"{prefix}:{args}:{sorted(kwargs.items())}"
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"cache:{prefix}:{digest}"


async def cache_get(key: str) -> Any | None:
    redis = await get_redis()
    val = await redis.get(key)
    if val:
        return json.loads(val)
    return None


async def cache_set(key: str, value: Any, ttl: int) -> None:
    redis = await get_redis()
    await redis.setex(key, ttl, json.dumps(value, default=str, ensure_ascii=False))


async def cache_delete_pattern(pattern: str) -> None:
    redis = await get_redis()
    keys = await redis.keys(pattern)
    if keys:
        await redis.delete(*keys)


def cached(prefix: str, ttl: int):
    """비동기 함수에 Redis 캐시를 적용하는 데코레이터."""
    def decorator(fn: Callable):
        @wraps(fn)
        async def wrapper(*args, **kwargs):
            key = _make_key(prefix, *args, **kwargs)
            hit = await cache_get(key)
            if hit is not None:
                logger.debug("cache hit: %s", key)
                return hit
            result = await fn(*args, **kwargs)
            await cache_set(key, result, ttl)
            return result
        return wrapper
    return decorator
