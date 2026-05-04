"""크롤러 베이스 클래스 — 재시도·딜레이·UA 로테이션·로그 공통 처리."""
from __future__ import annotations

import asyncio
import logging
import random
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

import httpx
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from schemas import CrawlLogSchema, PropertySchema, SourceType

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]


def random_ua() -> str:
    return random.choice(USER_AGENTS)


async def random_delay(min_s: float = 1.0, max_s: float = 3.0) -> None:
    await asyncio.sleep(random.uniform(min_s, max_s))


class CrawlerBase(ABC):
    """모든 크롤러가 상속해야 하는 추상 베이스."""

    SOURCE: SourceType

    def __init__(self) -> None:
        self._log = logging.getLogger(self.__class__.__name__)
        self._client: Optional[httpx.AsyncClient] = None

    # ------------------------------------------------------------------ #
    # 공개 인터페이스                                                       #
    # ------------------------------------------------------------------ #

    async def run(self, **kwargs) -> CrawlLogSchema:
        """수집 실행 → CrawlLogSchema 반환."""
        start = time.monotonic()
        items: list[PropertySchema] = []
        error_msg: Optional[str] = None
        status = "success"

        try:
            async with self._make_client() as client:
                self._client = client
                items = await self.crawl(**kwargs)
        except Exception as exc:
            status = "failed"
            error_msg = str(exc)
            self._log.error("크롤링 실패: %s", exc, exc_info=True)
        finally:
            self._client = None

        elapsed = time.monotonic() - start
        self._log.info(
            "[%s] %d건 수집 / %.1fs / status=%s",
            self.SOURCE, len(items), elapsed, status,
        )
        return CrawlLogSchema(
            source=self.SOURCE,
            status=status,
            count=len(items),
            error_msg=error_msg,
        )

    @abstractmethod
    async def crawl(self, **kwargs) -> list[PropertySchema]:
        """실제 수집 로직 구현 (서브클래스 필수 구현)."""

    # ------------------------------------------------------------------ #
    # HTTP 헬퍼                                                            #
    # ------------------------------------------------------------------ #

    def _make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            headers={"User-Agent": random_ua()},
            timeout=httpx.Timeout(30.0),
            follow_redirects=True,
        )

    async def _get(self, url: str, **kwargs) -> httpx.Response:
        """GET 요청 — 최대 3회 지수 백오프 재시도."""
        assert self._client is not None, "run() 컨텍스트 안에서만 호출 가능"
        await random_delay()

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True,
        ):
            with attempt:
                self._client.headers["User-Agent"] = random_ua()
                resp = await self._client.get(url, **kwargs)
                resp.raise_for_status()
                return resp

    async def _post(self, url: str, **kwargs) -> httpx.Response:
        """POST 요청 — 최대 3회 지수 백오프 재시도."""
        assert self._client is not None
        await random_delay()

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True,
        ):
            with attempt:
                self._client.headers["User-Agent"] = random_ua()
                resp = await self._client.post(url, **kwargs)
                resp.raise_for_status()
                return resp
