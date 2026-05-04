"""대법원 경매정보 OpenAPI 크롤러.

공공데이터포털 서비스:
  법원경매정보 - 경매물건 목록 조회
  서비스 URL: https://apis.data.go.kr/B551145/cortAuction

응답 형식: JSON
인증: serviceKey (공공데이터포털 일반 인증키 Encoding 버전)
"""
from __future__ import annotations

import logging
import os
from datetime import date
from typing import Any, Optional

from base import CrawlerBase, random_delay
from schemas import PropertySchema, SidoType
from utils.geocoder import geocode

logger = logging.getLogger(__name__)

# 대법원 경매물건 목록 조회 (공공데이터포털)
AUCTION_LIST_URL = "https://apis.data.go.kr/B551145/cortAuction/getCortAuctionList"

# 법원 관할 코드 → (법원명, sido)
COURT_CODES: dict[str, tuple[str, SidoType]] = {
    "B000201": ("서울중앙지방법원", "서울"),
    "B000202": ("서울동부지방법원", "서울"),
    "B000203": ("서울남부지방법원", "서울"),
    "B000204": ("서울북부지방법원", "서울"),
    "B000205": ("서울서부지방법원", "서울"),
    "B000401": ("수원지방법원",     "경기"),
    "B000421": ("의정부지방법원",   "경기"),
    "B000422": ("의정부지방법원 고양지원", "경기"),
}

PROP_TYPE_MAP: dict[str, str] = {
    "1": "아파트",
    "2": "빌라",
    "3": "단독주택",
    "4": "상가",
    "5": "토지",
    "6": "오피스텔",
}


def _safe_int(v: Any) -> Optional[int]:
    try:
        return int(str(v).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _safe_date(v: Any) -> Optional[date]:
    s = str(v or "").strip().replace(".", "-")
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


class AuctionApiScraper(CrawlerBase):
    """공공데이터포털 법원경매 OpenAPI 기반 크롤러.

    HTML 파싱 방식(auction.py) 대신 공식 JSON API를 호출한다.
    API 미지원 데이터는 기존 auction.py로 보완.
    """

    SOURCE = "auction"

    def __init__(self) -> None:
        super().__init__()
        self._api_key = os.getenv("PUBLIC_DATA_API_KEY_ENC", "")

    async def crawl(
        self,
        court_codes: Optional[list[str]] = None,
        max_pages: int = 10,
    ) -> list[PropertySchema]:
        if not self._api_key:
            self._log.warning("PUBLIC_DATA_API_KEY_ENC 미설정 — 공공API 경매 스킵")
            return []

        courts = court_codes or list(COURT_CODES.keys())
        results: list[PropertySchema] = []

        for court_cd in courts:
            court_name, sido = COURT_CODES[court_cd]
            self._log.info("공공API 경매 수집: %s", court_name)

            for page in range(1, max_pages + 1):
                items, has_next = await self._fetch_page(court_cd, page, sido, court_name)
                results.extend(items)
                if not has_next:
                    break
                await random_delay(0.8, 2.0)

        self._log.info("공공API 경매 총 %d건", len(results))
        return results

    async def _fetch_page(
        self, court_cd: str, page: int, sido: SidoType, court_name: str
    ) -> tuple[list[PropertySchema], bool]:
        params = {
            "serviceKey": self._api_key,
            "cortOfcCd":  court_cd,
            "pageNo":     str(page),
            "numOfRows":  "20",
        }

        try:
            resp = await self._get(AUCTION_LIST_URL, params=params)
            data = resp.json()
        except Exception as exc:
            self._log.warning("공공API 경매 요청 실패 [%s page=%d]: %s", court_name, page, exc)
            return [], False

        body = data.get("response", {}).get("body", {})
        total_count = _safe_int(body.get("totalCount", 0)) or 0
        raw_items   = body.get("items", {})

        # 응답이 단건이면 dict, 복수이면 list
        if isinstance(raw_items, dict):
            raw_list = [raw_items.get("item", {})] if raw_items else []
        elif isinstance(raw_items, list):
            raw_list = raw_items
        else:
            raw_list = []

        items: list[PropertySchema] = []
        for raw in raw_list:
            p = self._parse_item(raw, sido, court_cd)
            if p:
                p.lat, p.lng = await geocode(p.address)
                items.append(p)
                await random_delay(0.2, 0.5)

        has_next = (page * 20) < total_count
        return items, has_next

    def _parse_item(self, raw: dict, sido: SidoType, court_cd: str) -> Optional[PropertySchema]:
        try:
            case_no   = str(raw.get("caseNo", "")).strip()
            addr      = str(raw.get("ldAddr", "") or raw.get("rdAddr", "")).strip()
            if not addr and not case_no:
                return None

            # 주소에서 시군구 추출
            parts    = addr.replace("서울특별시", "서울").replace("경기도", "경기").split()
            sigungu  = parts[1] if len(parts) > 1 else ""

            prop_type_cd = str(raw.get("objectKindCd", "1"))
            prop_type    = PROP_TYPE_MAP.get(prop_type_cd, "아파트")

            appraisal  = _safe_int(raw.get("appraisalAmt"))
            min_price  = _safe_int(raw.get("lowestBidAmt") or raw.get("minBidAmt"))
            bid_count  = _safe_int(raw.get("failBidCnt") or raw.get("bidFailCnt")) or 0
            bid_date   = _safe_date(raw.get("bidDt") or raw.get("sellDt"))

            area_raw = raw.get("ldArea") or raw.get("totArea")
            area_m2: Optional[float] = None
            if area_raw:
                try:
                    area_m2 = float(str(area_raw).replace(",", ""))
                except ValueError:
                    pass

            floor_raw = raw.get("floorNo")
            floor     = _safe_int(floor_raw)

            detail_url = raw.get("detailUrl") or None

            return PropertySchema(
                source="auction",
                source_id=f"{court_cd}_{case_no}",
                property_type=prop_type,
                trade_type="경매",
                address=addr or f"{sido} {sigungu}",
                sido=sido,
                sigungu=sigungu,
                area_m2=area_m2,
                floor=floor,
                price=min_price,
                appraisal=appraisal,
                bid_count=bid_count,
                bid_date=bid_date,
                detail_url=detail_url,
                raw_data={
                    "court_cd":  court_cd,
                    "case_no":   case_no,
                    "source_api": "public_data_auction",
                    **{k: v for k, v in raw.items() if isinstance(v, (str, int, float))},
                },
            )
        except Exception as exc:
            self._log.debug("공공API 경매 파싱 실패: %s", exc)
            return None
