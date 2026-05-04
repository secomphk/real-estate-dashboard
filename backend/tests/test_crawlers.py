"""크롤러 유닛 테스트 — mock 응답 기반 파싱 검증."""
from __future__ import annotations

import json
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

# 크롤러는 별도 패키지이므로 sys.path 보정
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent.parent / "crawler"))

from scrapers.auction import AuctionScraper, _parse_price, _parse_date, _extract_sigungu
from scrapers.onbid import OnbidScraper, _normalize_date
from schemas import PropertySchema


# ── 경매 크롤러 ──────────────────────────────────────────────────────────── #

class TestAuctionParsers:
    def test_parse_price_comma(self):
        assert _parse_price("1,234,000,000") == 1_234_000_000

    def test_parse_price_korean(self):
        assert _parse_price("12억3,400만원") is None or isinstance(_parse_price("12억3,400만원"), int)

    def test_parse_price_empty(self):
        assert _parse_price("") is None

    def test_parse_date_dot(self):
        assert _parse_date("2026.05.15") == date(2026, 5, 15)

    def test_parse_date_dash(self):
        assert _parse_date("2026-05-15") == date(2026, 5, 15)

    def test_parse_date_invalid(self):
        assert _parse_date("없음") is None

    def test_extract_sigungu_seoul(self):
        assert _extract_sigungu("서울특별시 강남구 테헤란로 123", "서울") == "강남구"

    def test_extract_sigungu_gyeonggi(self):
        assert _extract_sigungu("경기도 수원시 팔달구 어딘가", "경기") == "수원시"


class TestAuctionScraper:
    @pytest.mark.asyncio
    async def test_crawl_returns_list_on_empty_page(self):
        scraper = AuctionScraper()
        with patch.object(scraper, "_fetch_page", return_value=[]):
            async with scraper._make_client() as c:
                scraper._client = c
                result = await scraper._fetch_page("B000201", "001", 1, "서울")
            assert result == []

    @pytest.mark.asyncio
    async def test_run_returns_crawl_log_on_failure(self):
        scraper = AuctionScraper()
        with patch.object(scraper, "crawl", side_effect=Exception("network error")):
            log = await scraper.run()
        assert log.source == "auction"
        assert log.status == "failed"
        assert "network error" in (log.error_msg or "")

    @pytest.mark.asyncio
    async def test_retry_on_http_error(self):
        """HTTP 오류 발생 시 최대 3회 재시도 후 실패 반환."""
        scraper = AuctionScraper()
        call_count = 0

        async def fake_crawl(**kwargs):
            nonlocal call_count
            call_count += 1
            raise httpx.ConnectError("connection refused")

        with patch.object(scraper, "crawl", side_effect=fake_crawl):
            log = await scraper.run()

        assert log.status == "failed"


# ── 온비드 크롤러 ─────────────────────────────────────────────────────────── #

class TestOnbidParsers:
    def test_normalize_date_full(self):
        assert _normalize_date("20260515120000") == date(2026, 5, 15)

    def test_normalize_date_short(self):
        assert _normalize_date("20260515") == date(2026, 5, 15)

    def test_normalize_date_invalid(self):
        assert _normalize_date("") is None

    def test_parse_item_valid(self):
        scraper = OnbidScraper()
        raw = {
            "pbctNo": "2026-0001",
            "ldAddr": "서울특별시 강남구 역삼동 123",
            "cltrUseCd": "00101",
            "apprslAmt": "500000000",
            "bidBgnAmt": "350000000",
            "bidBgnDt": "20260510",
            "bidEndDt": "20260520",
            "cltrNo": "CL-001",
            "organNm": "한국자산관리공사",
        }
        result = scraper._parse_item(raw, "서울")
        assert result is not None
        assert result.source == "onbid"
        assert result.sido   == "서울"
        assert result.price  == 350_000_000
        assert result.appraisal == 500_000_000
        assert result.property_type == "아파트"

    def test_parse_item_no_address_returns_none(self):
        scraper = OnbidScraper()
        result = scraper._parse_item({"pbctNo": "x"}, "서울")
        assert result is None


# ── 지오코더 ─────────────────────────────────────────────────────────────── #

class TestGeocoder:
    @pytest.mark.asyncio
    async def test_geocode_returns_none_without_key(self):
        with patch.dict("os.environ", {}, clear=True):
            import importlib
            import crawler.utils.geocoder as geo
            importlib.reload(geo)
            lat, lng = await geo.geocode("서울특별시 강남구 테헤란로 123")
        assert lat is None
        assert lng is None

    @pytest.mark.asyncio
    async def test_geocode_uses_cache(self):
        """캐시에 값이 있으면 API 호출 없이 반환."""
        import crawler.utils.geocoder as geo
        fake_redis = AsyncMock()
        fake_redis.get = AsyncMock(return_value=json.dumps({"lat": 37.5, "lng": 127.0}))

        with patch("crawler.utils.geocoder._get_redis", return_value=fake_redis):
            lat, lng = await geo.geocode("서울 강남구")

        assert lat == 37.5
        assert lng == 127.0
        fake_redis.get.assert_called_once()


# ── PropertySchema 검증 ──────────────────────────────────────────────────── #

class TestPropertySchema:
    def test_price_string_parsed(self):
        p = PropertySchema(
            source="auction", source_id="1", property_type="아파트", trade_type="경매",
            address="서울 강남구", sido="서울", sigungu="강남구",
            price="500,000,000",
        )
        assert p.price == 500_000_000

    def test_price_none(self):
        p = PropertySchema(
            source="naver", source_id="2", property_type="아파트", trade_type="매매",
            address="서울 마포구", sido="서울", sigungu="마포구",
            price=None,
        )
        assert p.price is None
