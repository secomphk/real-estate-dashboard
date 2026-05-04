"""법원경매 크롤러 — courtauction.go.kr.

법원경매 사이트는 POST 폼 기반 검색 + HTML 테이블 파싱 방식.
각 법원 코드를 순회하며 서울·경기 매물을 수집한다.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from base import CrawlerBase, random_delay
from schemas import PropertySchema, SidoType
from utils.geocoder import geocode

logger = logging.getLogger(__name__)

BASE_URL = "https://www.courtauction.go.kr"

# 법원코드 → (법원명, sido)
COURTS: dict[str, tuple[str, SidoType]] = {
    "B000201": ("서울중앙지방법원", "서울"),
    "B000202": ("서울동부지방법원", "서울"),
    "B000203": ("서울남부지방법원", "서울"),
    "B000204": ("서울북부지방법원", "서울"),
    "B000205": ("서울서부지방법원", "서울"),
    "B000401": ("수원지방법원", "경기"),
    "B000402": ("수원지방법원 성남지원", "경기"),
    "B000403": ("수원지방법원 여주지원", "경기"),
    "B000404": ("수원지방법원 평택지원", "경기"),
    "B000405": ("수원지방법원 안산지원", "경기"),
    "B000406": ("수원지방법원 안양지원", "경기"),
    "B000421": ("의정부지방법원", "경기"),
    "B000422": ("의정부지방법원 고양지원", "경기"),
}

# 물건종류 코드 → PropertyType
PROP_TYPE_MAP: dict[str, str] = {
    "001": "아파트",
    "002": "아파트",   # 주상복합
    "010": "오피스텔",
    "020": "빌라",
    "021": "단독주택",
    "030": "상가",
    "040": "토지",
}


def _parse_price(text: str) -> Optional[int]:
    """'1,234,000,000' 또는 '12억 3,400만' → int(원)."""
    text = text.strip().replace(",", "").replace(" ", "")
    # 숫자만 추출
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else None


def _parse_date(text: str) -> Optional[date]:
    """'2024.05.15' → date."""
    m = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def _extract_sigungu(address: str, sido: SidoType) -> str:
    """주소에서 시군구 추출."""
    prefix = "서울특별시 " if sido == "서울" else "경기도 "
    addr = address.replace(prefix, "").replace("서울 ", "").replace("경기 ", "")
    parts = addr.split()
    return parts[0] if parts else ""


class AuctionScraper(CrawlerBase):
    SOURCE = "auction"

    async def crawl(
        self,
        court_codes: Optional[list[str]] = None,
        prop_type_codes: Optional[list[str]] = None,
        max_pages: int = 10,
    ) -> list[PropertySchema]:
        """법원 목록을 순회하며 경매 매물 수집."""
        courts = court_codes or list(COURTS.keys())
        prop_types = prop_type_codes or list(PROP_TYPE_MAP.keys())
        results: list[PropertySchema] = []

        for court_code in courts:
            court_name, sido = COURTS[court_code]
            self._log.info("수집 시작: %s", court_name)

            for prop_code in prop_types:
                for page in range(1, max_pages + 1):
                    items = await self._fetch_page(court_code, prop_code, page, sido)
                    if not items:
                        break
                    results.extend(items)
                    await random_delay(1.5, 3.0)

        self._log.info("경매 총 %d건 수집", len(results))
        return results

    async def _fetch_page(
        self, court_code: str, prop_type_code: str, page: int, sido: SidoType
    ) -> list[PropertySchema]:
        """경매 검색 결과 한 페이지 파싱."""
        url = f"{BASE_URL}/pgj/pgj1000/PGJ1010.on"
        params = {
            "jiwonNm": court_code,
            "mulKndCd": prop_type_code,
            "pageNo": str(page),
            "inqrTrmnGbnCd": "0",  # 전체 기간
        }

        try:
            resp = await self._get(url, params=params)
        except Exception as exc:
            self._log.warning("페이지 요청 실패 court=%s page=%d: %s", court_code, page, exc)
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        rows = soup.select("table.tbl_list tbody tr")
        if not rows or rows[0].get_text(strip=True) == "조회된 데이터가 없습니다.":
            return []

        items: list[PropertySchema] = []
        for row in rows:
            item = self._parse_row(row, court_code, sido)
            if item:
                # 좌표 보강
                item.lat, item.lng = await geocode(item.address)
                items.append(item)
                await random_delay(0.3, 0.8)

        return items

    def _parse_row(self, row: BeautifulSoup, court_code: str, sido: SidoType) -> Optional[PropertySchema]:
        """테이블 행 → PropertySchema."""
        cells = row.find_all("td")
        if len(cells) < 8:
            return None

        try:
            case_no = cells[0].get_text(strip=True)       # 사건번호
            prop_type_raw = cells[1].get_text(strip=True) # 물건종류
            address = cells[2].get_text(strip=True)       # 소재지
            appraisal_txt = cells[3].get_text(strip=True) # 감정가
            min_price_txt = cells[4].get_text(strip=True) # 최저입찰가
            bid_count_txt = cells[5].get_text(strip=True) # 유찰횟수
            bid_date_txt = cells[6].get_text(strip=True)  # 매각기일

            # 면적/층 — 부가정보에서 파싱
            detail_link_tag = row.find("a", href=True)
            detail_url: Optional[str] = None
            if detail_link_tag:
                detail_url = urljoin(BASE_URL, detail_link_tag["href"])

            area_m2: Optional[float] = None
            floor: Optional[int] = None
            area_m = re.search(r"([\d.]+)\s*㎡", address + prop_type_raw)
            if area_m:
                area_m2 = float(area_m.group(1))
            floor_m = re.search(r"(\d+)층", prop_type_raw + address)
            if floor_m:
                floor = int(floor_m.group(1))

            # 물건종류 매핑
            prop_type = "아파트"
            for key, val in PROP_TYPE_MAP.items():
                if key in prop_type_raw or val in prop_type_raw:
                    prop_type = val
                    break

            sigungu = _extract_sigungu(address, sido)

            return PropertySchema(
                source="auction",
                source_id=f"{court_code}_{case_no}",
                property_type=prop_type,
                trade_type="경매",
                address=address,
                sido=sido,
                sigungu=sigungu,
                area_m2=area_m2,
                floor=floor,
                price=_parse_price(min_price_txt),
                appraisal=_parse_price(appraisal_txt),
                bid_count=int(re.sub(r"\D", "", bid_count_txt) or "0"),
                bid_date=_parse_date(bid_date_txt),
                detail_url=detail_url,
                raw_data={
                    "court_code": court_code,
                    "case_no": case_no,
                    "prop_type_raw": prop_type_raw,
                },
            )
        except Exception as exc:
            self._log.debug("행 파싱 실패: %s", exc)
            return None


# ── 샘플 실행 ──────────────────────────────────────────────────────────── #
if __name__ == "__main__":
    import asyncio
    import json
    logging.basicConfig(level=logging.INFO)

    async def _demo():
        scraper = AuctionScraper()
        log = await scraper.run(
            court_codes=["B000201"],   # 서울중앙지법만
            prop_type_codes=["001"],   # 아파트만
            max_pages=1,
        )
        print(json.dumps(log.model_dump(), default=str, ensure_ascii=False, indent=2))

    asyncio.run(_demo())
