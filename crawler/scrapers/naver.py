"""네이버 부동산 크롤러 — land.naver.com.

Playwright 헤드리스 브라우저로 페이지를 로드한 뒤
내부 API 응답을 intercept하여 매물 목록을 수집한다.
법정동 코드(cortarNo)를 기준으로 서울 25개 구 + 경기 주요 시를 순회.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, Optional

from playwright.async_api import Page, Request, Route, async_playwright

from base import CrawlerBase, random_delay, random_ua
from schemas import PropertySchema, SidoType
from utils.geocoder import geocode

logger = logging.getLogger(__name__)

ARTICLE_API = "https://fin.land.naver.com/front-api/v1/article/list"
COMPLEX_API = "https://fin.land.naver.com/front-api/v1/complex/list"

# 거래유형 코드 → TradeType
TRADE_TYPE_MAP = {
    "A1": "매매",
    "B1": "전세",
    "B2": "월세",
    "B3": "월세",
}

# 물건종류 코드 → PropertyType
REAL_ESTATE_TYPE_MAP = {
    "APT": "아파트",
    "OPST": "오피스텔",
    "VL": "빌라",
    "DDDGG": "단독주택",
    "SGJT": "상가",
    "TJJT": "토지",
}

# 서울 25개 구 법정동 코드 (상위 시 코드)
SEOUL_DONGS: dict[str, str] = {
    "종로구": "1111000000", "중구": "1114000000", "용산구": "1117000000",
    "성동구": "1120000000", "광진구": "1121500000", "동대문구": "1123000000",
    "중랑구": "1126000000", "성북구": "1129000000", "강북구": "1130500000",
    "도봉구": "1132000000", "노원구": "1135000000", "은평구": "1138000000",
    "서대문구": "1141000000", "마포구": "1144000000", "양천구": "1147000000",
    "강서구": "1150000000", "구로구": "1153000000", "금천구": "1154500000",
    "영등포구": "1156000000", "동작구": "1159000000", "관악구": "1162000000",
    "서초구": "1165000000", "강남구": "1168000000", "송파구": "1171000000",
    "강동구": "1174000000",
}

# 경기 주요 시 법정동 코드
GYEONGGI_DONGS: dict[str, str] = {
    "수원시": "4111000000", "성남시": "4113000000", "의정부시": "4115000000",
    "안양시": "4117000000", "부천시": "4119000000", "광명시": "4121000000",
    "평택시": "4122000000", "안산시": "4127000000", "고양시": "4128000000",
    "과천시": "4129000000", "구리시": "4130000000", "남양주시": "4136000000",
    "용인시": "4146000000", "파주시": "4148000000", "화성시": "4159000000",
    "김포시": "4157000000",
}

ALL_REGIONS: dict[str, tuple[str, SidoType]] = {
    **{cortarNo: (name, "서울") for name, cortarNo in SEOUL_DONGS.items()},
    **{cortarNo: (name, "경기") for name, cortarNo in GYEONGGI_DONGS.items()},
}


def _parse_price_naver(price_info: dict) -> tuple[Optional[int], str]:
    """네이버 가격 객체 → (price_원, trade_type)."""
    trade_cd = price_info.get("tradeTypeName", "")
    trade_type = TRADE_TYPE_MAP.get(price_info.get("tradeTypeCode", ""), "매매")

    def _w(key: str) -> Optional[int]:
        val = price_info.get(key)
        if val is None:
            return None
        try:
            # 네이버는 '만원' 단위 정수로 내려옴
            return int(str(val).replace(",", "")) * 10000
        except ValueError:
            return None

    if trade_type == "매매":
        return _w("dealPrice") or _w("price"), trade_type
    elif trade_type == "전세":
        return _w("warrantPrice") or _w("price"), trade_type
    else:  # 월세
        # 월세는 보증금 기준으로 price 저장
        return _w("warrantPrice") or _w("price"), trade_type


class NaverScraper(CrawlerBase):
    SOURCE = "naver"

    async def crawl(
        self,
        regions: Optional[dict[str, tuple[str, SidoType]]] = None,
        trade_types: Optional[list[str]] = None,
        real_estate_types: Optional[list[str]] = None,
        max_pages: int = 5,
    ) -> list[PropertySchema]:
        """서울·경기 법정동 코드를 순회하며 매물 수집."""
        target_regions = regions or ALL_REGIONS
        target_trades = trade_types or ["A1", "B1", "B2"]
        target_types = real_estate_types or ["APT", "OPST", "VL"]

        results: list[PropertySchema] = []

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=random_ua(),
                viewport={"width": 1280, "height": 800},
                locale="ko-KR",
            )

            for cortarNo, (region_name, sido) in target_regions.items():
                self._log.info("수집: %s (%s)", region_name, sido)
                for trade_cd in target_trades:
                    for estate_type in target_types:
                        items = await self._collect_region(
                            context, cortarNo, region_name, sido,
                            trade_cd, estate_type, max_pages,
                        )
                        results.extend(items)
                        await random_delay(2.0, 4.0)

            await browser.close()

        self._log.info("네이버 총 %d건 수집", len(results))
        return results

    async def _collect_region(
        self, context, cortarNo: str, region_name: str, sido: SidoType,
        trade_cd: str, estate_type: str, max_pages: int,
    ) -> list[PropertySchema]:
        intercepted: list[dict] = []

        page: Page = await context.new_page()

        async def _intercept(route: Route, request: Request) -> None:
            await route.continue_()
            if ARTICLE_API in request.url or COMPLEX_API in request.url:
                try:
                    resp = await request.response()
                    if resp:
                        body = await resp.json()
                        intercepted.append(body)
                except Exception:
                    pass

        await page.route("**/*", _intercept)

        # 네이버 부동산 진입 — 법정동 코드 + 거래유형으로 URL 구성
        url = (
            f"https://land.naver.com/article/articleList.naver"
            f"?rletTypCd={estate_type}&tradeTypeCd={trade_cd}"
            f"&cortarNo={cortarNo}"
        )

        results: list[PropertySchema] = []
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # 페이지네이션 처리 — intercept된 API 응답 파싱
            for raw_body in intercepted:
                articles = (
                    raw_body.get("result", {}).get("list", [])
                    or raw_body.get("articleList", [])
                    or raw_body.get("list", [])
                )
                for article in articles:
                    item = self._parse_article(article, sido, region_name, trade_cd, estate_type)
                    if item:
                        item.lat, item.lng = await geocode(item.address)
                        results.append(item)

            # 다음 페이지 클릭 순회 (최대 max_pages)
            for _ in range(max_pages - 1):
                intercepted.clear()
                try:
                    next_btn = page.locator("a.next, button.next, .pagination .next")
                    if await next_btn.count() == 0:
                        break
                    await next_btn.first.click()
                    await asyncio.sleep(2)
                    for raw_body in intercepted:
                        articles = (
                            raw_body.get("result", {}).get("list", [])
                            or raw_body.get("articleList", [])
                            or raw_body.get("list", [])
                        )
                        for article in articles:
                            item = self._parse_article(article, sido, region_name, trade_cd, estate_type)
                            if item:
                                item.lat, item.lng = await geocode(item.address)
                                results.append(item)
                except Exception:
                    break

        except Exception as exc:
            self._log.warning("네이버 페이지 로드 실패 [%s]: %s", region_name, exc)
        finally:
            await page.close()

        return results

    def _parse_article(
        self,
        raw: dict,
        sido: SidoType,
        region_name: str,
        trade_cd: str,
        estate_type: str,
    ) -> Optional[PropertySchema]:
        try:
            article_no = str(raw.get("articleNo") or raw.get("atclNo", ""))
            if not article_no:
                return None

            # 주소
            address = str(
                raw.get("articleAddress", {}).get("roadAddressPrefix", "")
                or raw.get("cortarAddress", "")
                or raw.get("address", "")
            ).strip()
            if not address:
                address = f"{sido} {region_name}"

            # 시군구
            sigungu = region_name

            # 거래유형
            trade_type = TRADE_TYPE_MAP.get(trade_cd, "매매")

            # 물건종류
            prop_type_raw = str(raw.get("realEstateTypeName", "") or raw.get("rletTypNm", ""))
            prop_type = REAL_ESTATE_TYPE_MAP.get(estate_type, "아파트")
            for code, name in REAL_ESTATE_TYPE_MAP.items():
                if name in prop_type_raw:
                    prop_type = name
                    break

            # 가격
            price_info = raw.get("dealOrWarrantPrc", {}) or {}
            if not price_info:
                price_raw = raw.get("price") or raw.get("dealPrice") or raw.get("warrantPrice")
                price_val: Optional[int] = None
                if price_raw:
                    try:
                        price_val = int(str(price_raw).replace(",", "")) * 10000
                    except ValueError:
                        pass
            else:
                price_val, trade_type = _parse_price_naver({**price_info, "tradeTypeCode": trade_cd})

            # 면적
            area_m2: Optional[float] = None
            area_raw = raw.get("area2") or raw.get("exclusiveArea") or raw.get("area")
            if area_raw:
                try:
                    area_m2 = float(str(area_raw).replace(",", ""))
                except ValueError:
                    pass

            # 층
            floor: Optional[int] = None
            floor_raw = raw.get("floorInfo", "") or str(raw.get("floor", ""))
            floor_m = re.search(r"(\d+)층?", str(floor_raw))
            if floor_m:
                floor = int(floor_m.group(1))

            # 이미지
            images: list[str] = []
            rep_img = raw.get("representativeImgUrl") or raw.get("repImgUrl")
            if rep_img:
                images = [rep_img]

            detail_url = f"https://land.naver.com/article/info/{article_no}"

            return PropertySchema(
                source="naver",
                source_id=article_no,
                property_type=prop_type,
                trade_type=trade_type,
                address=address,
                sido=sido,
                sigungu=sigungu,
                area_m2=area_m2,
                floor=floor,
                price=price_val,
                images=images,
                detail_url=detail_url,
                raw_data={
                    "article_no": article_no,
                    "cortar_no": raw.get("cortarNo", ""),
                    "complex_name": raw.get("aptName") or raw.get("complexName", ""),
                    "direction": raw.get("direction", ""),
                    "regist_date": raw.get("articleConfirmYmd", ""),
                    "trade_cd": trade_cd,
                    "estate_type": estate_type,
                },
            )
        except Exception as exc:
            self._log.debug("네이버 항목 파싱 실패: %s", exc)
            return None


# ── 샘플 실행 ──────────────────────────────────────────────────────────── #
if __name__ == "__main__":
    import asyncio
    import json
    logging.basicConfig(level=logging.INFO)

    async def _demo():
        # 강남구만, 매매 아파트, 1페이지
        scraper = NaverScraper()
        log = await scraper.run(
            regions={"1168000000": ("강남구", "서울")},
            trade_types=["A1"],
            real_estate_types=["APT"],
            max_pages=1,
        )
        print(json.dumps(log.model_dump(), default=str, ensure_ascii=False, indent=2))

    asyncio.run(_demo())
