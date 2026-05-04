"""크롤링 스케줄러 — APScheduler AsyncIOScheduler.

스케줄:
  - 경매(공공API)  : 매일 05:50  ← 공공데이터포털 인증키 사용
  - 경매(HTML)    : 매일 06:00  ← HTML 파싱 보조
  - 공매          : 매일 06:30
  - 실거래가(국토부) : 매일 07:00  ← 공공데이터포털 인증키 사용
  - 네이버        : 06:00 / 12:00 / 18:00 / 00:00
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

from scrapers import AuctionScraper, NaverScraper, OnbidScraper
from scrapers.openapi import AuctionApiScraper, MolitRealPriceScraper
from utils.db import close_pool, insert_crawl_log, upsert_properties
from utils.notify import track_failure, track_success

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("scheduler")

HAS_PUBLIC_KEY = bool(os.getenv("PUBLIC_DATA_API_KEY_ENC"))


# ── 공통 실행 래퍼 ─────────────────────────────────────────────────────── #

async def _run_job(scraper_cls, **kwargs) -> None:
    scraper = scraper_cls()
    log = await scraper.run(**kwargs)
    await insert_crawl_log(log)
    if log.status == "failed":
        await track_failure(log.source, log.error_msg or "unknown")
    else:
        await track_success(log.source, log.count)


# ── 개별 작업 ──────────────────────────────────────────────────────────── #

async def job_auction_api() -> None:
    """공공데이터포털 법원경매 API (공식 JSON)."""
    if not HAS_PUBLIC_KEY:
        return
    logger.info("▶ 경매 공공API 크롤링 시작")
    await _run_job(AuctionApiScraper)


async def job_auction() -> None:
    """법원경매 HTML 파싱 (보조)."""
    logger.info("▶ 경매 HTML 크롤링 시작")
    await _run_job(AuctionScraper)


async def job_onbid() -> None:
    logger.info("▶ 공매 크롤링 시작")
    await _run_job(OnbidScraper)


async def job_molit() -> None:
    """국토부 실거래가 OpenAPI."""
    if not HAS_PUBLIC_KEY:
        return
    logger.info("▶ 국토부 실거래가 크롤링 시작")
    await _run_job(MolitRealPriceScraper, months=2)


async def job_naver() -> None:
    logger.info("▶ 네이버 부동산 크롤링 시작")
    await _run_job(NaverScraper)


# ── 엔트리포인트 ──────────────────────────────────────────────────────── #

async def main() -> None:
    scheduler = AsyncIOScheduler(timezone="Asia/Seoul")

    if HAS_PUBLIC_KEY:
        # 공공API 경매: 매일 05:50
        scheduler.add_job(
            job_auction_api,
            CronTrigger(hour=5, minute=50, timezone="Asia/Seoul"),
            id="auction_api", name="법원경매(공공API)", replace_existing=True,
        )
        # 국토부 실거래가: 매일 07:00
        scheduler.add_job(
            job_molit,
            CronTrigger(hour=7, minute=0, timezone="Asia/Seoul"),
            id="molit", name="국토부실거래가", replace_existing=True,
        )

    # 경매 HTML: 매일 06:00
    scheduler.add_job(
        job_auction,
        CronTrigger(hour=6, minute=0, timezone="Asia/Seoul"),
        id="auction", name="법원경매(HTML)", replace_existing=True,
    )
    # 공매: 매일 06:30
    scheduler.add_job(
        job_onbid,
        CronTrigger(hour=6, minute=30, timezone="Asia/Seoul"),
        id="onbid", name="온비드공매", replace_existing=True,
    )
    # 네이버: 6시간마다
    scheduler.add_job(
        job_naver,
        CronTrigger(hour="0,6,12,18", minute=0, timezone="Asia/Seoul"),
        id="naver", name="네이버부동산", replace_existing=True,
    )

    scheduler.start()
    logger.info(
        "스케줄러 기동 완료\n"
        "  경매(공공API)   → 매일 05:50 %s\n"
        "  경매(HTML)     → 매일 06:00\n"
        "  공매           → 매일 06:30\n"
        "  국토부 실거래가 → 매일 07:00 %s\n"
        "  네이버         → 00:00/06:00/12:00/18:00",
        "✅" if HAS_PUBLIC_KEY else "⏭ (키 미설정)",
        "✅" if HAS_PUBLIC_KEY else "⏭ (키 미설정)",
    )

    # 기동 시 즉시 1회 실행
    if os.getenv("RUN_ON_START", "true").lower() == "true":
        logger.info("기동 시 즉시 실행")
        jobs = [job_auction(), job_onbid(), job_naver()]
        if HAS_PUBLIC_KEY:
            jobs += [job_auction_api(), job_molit()]
        await asyncio.gather(*jobs, return_exceptions=True)

    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown(wait=False)
        await close_pool()
        logger.info("스케줄러 종료")


if __name__ == "__main__":
    asyncio.run(main())
