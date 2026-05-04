"""온비드 공매 크롤러 — onbid.co.kr.

온비드는 JSON REST API를 내부적으로 사용한다.
XHR 캡처 결과를 기반으로 직접 API를 호출한다.
"""
from __future__ import annotations

import logging
import re
from datetime import date, datetime
from typing import Any, Optional
from urllib.parse import urljoin

from base import CrawlerBase, random_delay
from schemas import PropertySchema, SidoType
from utils.geocoder import geocode

logger = logging.getLogger(__name__)

BASE_URL = "https://www.onbid.co.kr"
# 내부 검색 API (XHR 캡처)
SEARCH_API = f"{BASE_URL}/op/ppa/selectPbctCltrList.do"
DETAIL_BASE = f"{BASE_URL}/op/ppa/cltrDtls.do"

# 시도 코드 (온비드 기준)
SIDO_CODES: dict[SidoType, str] = {
    "서울": "11",
    "경기": "41",
}

# 물건종류 코드 → PropertyType
CLTR_TYPE_MAP: dict[str, str] = {
    "00101": "아파트",
    "00102": "빌라",
    "00103": "단독주택",
    "00104": "오피스텔",
    "00201": "상가",
    "00301": "토지",
}


def _parse_price(val: Any) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(str(val).replace(",", "").replace(" ", "").replace("원", ""))
    except ValueError:
        return None


def _parse_date(val: Any) -> Optional[date]:
    if not val:
        return None
    for fmt in ("%Y%m%d%H%M%S", "%Y%m%d", "%Y-%m-%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(str(val)[:len(fmt.replace("%Y", "0000").replace("%m", "00").replace("%d", "00").replace("%H", "00").replace("%M", "00").replace("%S", "00"))], fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def _normalize_date(val: Any) -> Optional[date]:
    """온비드 날짜 포맷 'YYYYMMDDHHMMSS' 또는 'YYYYMMDD' 처리."""
    s = str(val).strip()
    if len(s) >= 8:
        try:
            return date(int(s[:4]), int(s[4:6]), int(s[6:8]))
        except ValueError:
            pass
    return None


def _extract_sigungu(address: str, sido: SidoType) -> str:
    text = address
    for prefix in ("서울특별시", "경기도", "서울", "경기"):
        text = text.replace(prefix, "").strip()
    return text.split()[0] if text.split() else ""


class OnbidScraper(CrawlerBase):
    SOURCE = "onbid"

    async def crawl(
        self,
        sidos: Optional[list[SidoType]] = None,
        cltr_types: Optional[list[str]] = None,
        max_pages: int = 20,
    ) -> list[PropertySchema]:
        """온비드 공매 매물 수집."""
        target_sidos: list[SidoType] = sidos or ["서울", "경기"]
        target_types = cltr_types or list(CLTR_TYPE_MAP.keys())
        results: list[PropertySchema] = []

        for sido in target_sidos:
            sido_code = SIDO_CODES[sido]
            for cltr_type in target_types:
                self._log.info("수집: %s / 물건종류=%s", sido, cltr_type)
                for page in range(1, max_pages + 1):
                    items, has_next = await self._fetch_page(sido_code, cltr_type, page, sido)
                    results.extend(items)
                    if not has_next:
                        break
                    await random_delay(1.0, 2.5)

        self._log.info("온비드 총 %d건 수집", len(results))
        return results

    async def _fetch_page(
        self,
        sido_code: str,
        cltr_type: str,
        page: int,
        sido: SidoType,
    ) -> tuple[list[PropertySchema], bool]:
        payload = {
            "pageNo": str(page),
            "recordCountPerPage": "20",
            "sidoNm": sido_code,
            "cltrMthdCd": "0001",       # 입찰 공매
            "cltrUseCd": cltr_type,
            "orderField": "pbctDate",
            "orderType": "DESC",
        }

        try:
            resp = await self._post(SEARCH_API, data=payload)
        except Exception as exc:
            self._log.warning("온비드 API 실패 page=%d: %s", page, exc)
            return [], False

        data = resp.json()
        raw_list: list[dict] = data.get("list", []) or data.get("resultList", [])
        total_count = int(data.get("totalCount", 0) or data.get("totalCnt", 0))

        items = []
        for raw in raw_list:
            item = self._parse_item(raw, sido)
            if item:
                item.lat, item.lng = await geocode(item.address)
                items.append(item)
                await random_delay(0.2, 0.6)

        has_next = (page * 20) < total_count
        return items, has_next

    def _parse_item(self, raw: dict, sido: SidoType) -> Optional[PropertySchema]:
        try:
            pbct_no = str(raw.get("pbctNo", "") or raw.get("cltrNo", ""))
            address = str(
                raw.get("ldAddr", "")
                or raw.get("rdnAddr", "")
                or raw.get("cltrNm", "")
            ).strip()
            if not address:
                return None

            cltr_use_cd = str(raw.get("cltrUseCd", ""))
            prop_type = CLTR_TYPE_MAP.get(cltr_use_cd, "아파트")

            appraisal_amt = _parse_price(raw.get("apprslAmt") or raw.get("aseAmt"))
            start_amt = _parse_price(raw.get("bidBgnAmt") or raw.get("strtBidAmt"))

            bid_start = _normalize_date(raw.get("bidBgnDt") or raw.get("pbctBgnDt"))
            bid_end = _normalize_date(raw.get("bidEndDt") or raw.get("pbctEndDt"))

            area_raw = raw.get("area") or raw.get("lndpcl")
            area_m2: Optional[float] = None
            if area_raw:
                try:
                    area_m2 = float(str(area_raw).replace(",", ""))
                except ValueError:
                    pass

            cltr_no = raw.get("cltrNo", pbct_no)
            detail_url = f"{DETAIL_BASE}?cltrNo={cltr_no}"

            sigungu = _extract_sigungu(address, sido)

            return PropertySchema(
                source="onbid",
                source_id=pbct_no,
                property_type=prop_type,
                trade_type="공매",
                address=address,
                sido=sido,
                sigungu=sigungu,
                area_m2=area_m2,
                price=start_amt,
                appraisal=appraisal_amt,
                bid_date=bid_start,
                detail_url=detail_url,
                raw_data={
                    "pbct_no": pbct_no,
                    "cltr_use_cd": cltr_use_cd,
                    "bid_start": str(bid_start),
                    "bid_end": str(bid_end),
                    "organ_nm": raw.get("organNm", ""),
                },
            )
        except Exception as exc:
            self._log.debug("온비드 항목 파싱 실패: %s", exc)
            return None


# ── 샘플 실행 ──────────────────────────────────────────────────────────── #
if __name__ == "__main__":
    import asyncio
    import json
    logging.basicConfig(level=logging.INFO)

    async def _demo():
        scraper = OnbidScraper()
        log = await scraper.run(sidos=["서울"], cltr_types=["00101"], max_pages=1)
        print(json.dumps(log.model_dump(), default=str, ensure_ascii=False, indent=2))

    asyncio.run(_demo())
