"""관리자 API — 수동 크롤링 트리거 (X-API-Key 인증)."""
from __future__ import annotations

import asyncio
import subprocess
import sys
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app.api.deps import verify_admin_key
from app.core.cache import cache_delete_pattern

router = APIRouter(prefix="/api/admin", tags=["admin"])

SourceType = Literal["auction", "onbid", "naver", "all"]


async def _run_crawler(source: str) -> None:
    """크롤러를 별도 프로세스로 실행 (Docker 환경에서는 crawler 서비스 호출)."""
    scripts = {
        "auction": "scrapers/auction.py",
        "onbid": "scrapers/onbid.py",
        "naver": "scrapers/naver.py",
    }
    targets = list(scripts.values()) if source == "all" else [scripts[source]]

    for script in targets:
        proc = await asyncio.create_subprocess_exec(
            sys.executable, script,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd="/app/crawler",  # Docker 컨테이너 경로
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"{script} 실패: {stderr.decode()[:500]}")

    # 캐시 무효화
    await cache_delete_pattern("cache:props_*")
    await cache_delete_pattern("cache:stats_*")
    await cache_delete_pattern("stats:*")


@router.post(
    "/crawl/{source}",
    summary="수동 크롤링 트리거",
    dependencies=[Depends(verify_admin_key)],
)
async def trigger_crawl(
    source: SourceType,
    background_tasks: BackgroundTasks,
):
    """크롤링을 백그라운드에서 실행합니다. X-API-Key 헤더 필요."""
    if source not in ("auction", "onbid", "naver", "all"):
        raise HTTPException(status_code=400, detail="source는 auction|onbid|naver|all 중 하나여야 합니다.")

    background_tasks.add_task(_run_crawler, source)
    return {"message": f"{source} 크롤링이 시작되었습니다.", "status": "accepted"}


@router.delete(
    "/cache",
    summary="캐시 전체 초기화",
    dependencies=[Depends(verify_admin_key)],
)
async def flush_cache():
    """Redis 캐시를 전부 삭제합니다."""
    await cache_delete_pattern("cache:*")
    await cache_delete_pattern("stats:*")
    await cache_delete_pattern("regions:*")
    return {"message": "캐시가 초기화되었습니다."}
