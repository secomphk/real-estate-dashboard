"""DB 저장 유틸리티 — asyncpg 직접 사용."""
from __future__ import annotations

import json
import logging
import os
from typing import Sequence

import asyncpg
from dotenv import load_dotenv

from schemas import CrawlLogSchema, PropertySchema

load_dotenv()
logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        dsn = os.environ["DATABASE_URL"].replace("+asyncpg", "")
        _pool = await asyncpg.create_pool(dsn, min_size=2, max_size=10)
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


async def upsert_properties(items: Sequence[PropertySchema]) -> int:
    """UPSERT (source, source_id) 기준으로 저장. 저장된 건수 반환."""
    if not items:
        return 0

    pool = await get_pool()
    sql = """
        INSERT INTO properties (
            id, source, source_id, property_type, trade_type,
            address, sido, sigungu, lat, lng,
            area_m2, floor, total_floor,
            price, appraisal, bid_count, bid_date,
            images, detail_url, raw_data,
            created_at, updated_at
        ) VALUES (
            $1, $2, $3, $4, $5,
            $6, $7, $8, $9, $10,
            $11, $12, $13,
            $14, $15, $16, $17,
            $18, $19, $20,
            $21, $22
        )
        ON CONFLICT (source, source_id) DO UPDATE SET
            property_type = EXCLUDED.property_type,
            trade_type    = EXCLUDED.trade_type,
            address       = EXCLUDED.address,
            lat           = EXCLUDED.lat,
            lng           = EXCLUDED.lng,
            area_m2       = EXCLUDED.area_m2,
            floor         = EXCLUDED.floor,
            total_floor   = EXCLUDED.total_floor,
            price         = EXCLUDED.price,
            appraisal     = EXCLUDED.appraisal,
            bid_count     = EXCLUDED.bid_count,
            bid_date      = EXCLUDED.bid_date,
            images        = EXCLUDED.images,
            detail_url    = EXCLUDED.detail_url,
            raw_data      = EXCLUDED.raw_data,
            updated_at    = NOW()
    """
    async with pool.acquire() as conn:
        records = [
            (
                p.id, p.source, p.source_id, p.property_type, p.trade_type,
                p.address, p.sido, p.sigungu, p.lat, p.lng,
                p.area_m2, p.floor, p.total_floor,
                p.price, p.appraisal, p.bid_count, p.bid_date,
                json.dumps(p.images, ensure_ascii=False),
                p.detail_url,
                json.dumps(p.raw_data, ensure_ascii=False),
                p.created_at, p.updated_at,
            )
            for p in items
        ]
        await conn.executemany(sql, records)

    logger.info("upsert %d건 완료", len(items))
    return len(items)


async def insert_crawl_log(log: CrawlLogSchema) -> None:
    pool = await get_pool()
    sql = """
        INSERT INTO crawl_logs (source, status, count, error_msg, crawled_at)
        VALUES ($1, $2, $3, $4, $5)
    """
    async with pool.acquire() as conn:
        await conn.execute(
            sql, log.source, log.status, log.count, log.error_msg, log.crawled_at
        )
