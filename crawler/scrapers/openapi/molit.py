"""국토교통부 실거래가 공개시스템 OpenAPI 크롤러.

공공데이터포털 API:
  - 아파트매매 실거래 상세 자료  (serviceKey 인증)
  - 아파트전월세 자료
  - 연립다세대 매매 실거래 자료

엔드포인트: https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev

법정동 코드는 법정동코드 전체자료(행안부) 기준.
서울 25개 구 + 경기 주요 시 코드를 순회하며 최근 N개월치를 수집.
"""
from __future__ import annotations

import logging
import os
import xml.etree.ElementTree as ET
from datetime import date
from typing import Any, Optional
from urllib.parse import quote

from base import CrawlerBase, random_delay
from schemas import PropertySchema, SidoType
from utils.geocoder import geocode

logger = logging.getLogger(__name__)

# 아파트 매매 실거래 상세
APT_TRADE_URL    = "https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev"
# 아파트 전월세
APT_RENT_URL     = "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent"
# 연립다세대 매매
VILLA_TRADE_URL  = "https://apis.data.go.kr/1613000/RTMSDataSvcRHTradeDev/getRTMSDataSvcRHTradeDev"

# 서울 구 → 법정동 코드 앞 5자리
SEOUL_LAW_CODES: dict[str, str] = {
    "종로구": "11110", "중구": "11140", "용산구": "11170",
    "성동구": "11200", "광진구": "11215", "동대문구": "11230",
    "중랑구": "11260", "성북구": "11290", "강북구": "11305",
    "도봉구": "11320", "노원구": "11350", "은평구": "11380",
    "서대문구": "11410", "마포구": "11440", "양천구": "11470",
    "강서구": "11500", "구로구": "11530", "금천구": "11545",
    "영등포구": "11560", "동작구": "11590", "관악구": "11620",
    "서초구": "11650", "강남구": "11680", "송파구": "11710",
    "강동구": "11740",
}

# 경기 시 → 법정동 코드 앞 5자리
GYEONGGI_LAW_CODES: dict[str, str] = {
    "수원시": "41110", "성남시": "41130", "의정부시": "41150",
    "안양시": "41170", "부천시": "41190", "광명시": "41210",
    "평택시": "41220", "안산시": "41270", "고양시": "41280",
    "과천시": "41290", "구리시": "41300", "남양주시": "41360",
    "용인시": "41460", "파주시": "41480", "화성시": "41590",
    "김포시": "41570",
}


def _yyyymm_list(months: int = 3) -> list[str]:
    """오늘 기준 최근 N개월 'YYYYMM' 목록 반환."""
    today = date.today()
    result = []
    y, m = today.year, today.month
    for _ in range(months):
        result.append(f"{y}{m:02d}")
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    return result


def _text(elem: Optional[ET.Element], tag: str, default: str = "") -> str:
    child = elem.find(tag) if elem is not None else None
    return (child.text or "").strip() if child is not None else default


def _int_or_none(s: str) -> Optional[int]:
    try:
        return int(s.replace(",", "").replace(" ", ""))
    except (ValueError, AttributeError):
        return None


class MolitRealPriceScraper(CrawlerBase):
    """국토부 실거래가 OpenAPI — 아파트 매매/전월세, 연립다세대."""

    SOURCE = "naver"   # 실거래가이므로 naver 슬롯 대신 별도 source로 관리 필요 시 변경

    def __init__(self) -> None:
        super().__init__()
        raw_key = os.getenv("PUBLIC_DATA_API_KEY_ENC", "")
        self._api_key = raw_key  # URL 파라미터에 Encoding 키 그대로 사용

    async def crawl(
        self,
        months: int = 2,
        include_rent: bool = True,
    ) -> list[PropertySchema]:
        if not self._api_key:
            self._log.warning("PUBLIC_DATA_API_KEY_ENC 미설정 — 국토부 API 스킵")
            return []

        results: list[PropertySchema] = []
        yyyymm_list = _yyyymm_list(months)

        all_regions: dict[str, tuple[str, SidoType]] = {
            **{code: (name, "서울") for name, code in SEOUL_LAW_CODES.items()},
            **{code: (name, "경기") for name, code in GYEONGGI_LAW_CODES.items()},
        }

        for law_code, (region_name, sido) in all_regions.items():
            for yyyymm in yyyymm_list:
                # 아파트 매매
                apt_items = await self._fetch_apt_trade(law_code, yyyymm, region_name, sido)
                results.extend(apt_items)

                # 아파트 전월세
                if include_rent:
                    rent_items = await self._fetch_apt_rent(law_code, yyyymm, region_name, sido)
                    results.extend(rent_items)

                await random_delay(0.5, 1.5)

        self._log.info("국토부 실거래가 총 %d건 수집", len(results))
        return results

    async def _fetch_apt_trade(
        self, law_code: str, yyyymm: str, region_name: str, sido: SidoType
    ) -> list[PropertySchema]:
        params = {
            "serviceKey": self._api_key,
            "LAWD_CD":    law_code,
            "DEAL_YMD":   yyyymm,
            "numOfRows":  "100",
            "pageNo":     "1",
        }
        try:
            resp = await self._get(APT_TRADE_URL, params=params)
        except Exception as exc:
            self._log.warning("아파트 매매 API 실패 [%s %s]: %s", region_name, yyyymm, exc)
            return []

        return self._parse_apt_trade_xml(resp.text, region_name, sido, yyyymm)

    def _parse_apt_trade_xml(
        self, xml_text: str, region_name: str, sido: SidoType, yyyymm: str
    ) -> list[PropertySchema]:
        items: list[PropertySchema] = []
        try:
            root = ET.fromstring(xml_text)
            result_code = _text(root.find(".//resultCode"), "")
            if result_code not in ("", "00", "0000"):
                self._log.warning("API 오류 코드 %s", result_code)
                return []

            for item in root.findall(".//item"):
                try:
                    deal_amount = _text(item, "dealAmount")    # "50,000" (만원)
                    apt_name    = _text(item, "aptNm")
                    dong        = _text(item, "umdNm")
                    jibun       = _text(item, "jibun")
                    area        = _text(item, "excluUseAr")    # 전용면적
                    floor_raw   = _text(item, "floor")
                    build_year  = _text(item, "buildYear")
                    deal_year   = _text(item, "dealYear")
                    deal_month  = _text(item, "dealMonth")
                    deal_day    = _text(item, "dealDay")

                    price_man = _int_or_none(deal_amount)
                    price_won = price_man * 10_000 if price_man else None

                    address = f"{sido} {region_name} {dong} {jibun}".strip()
                    full_name = f"{apt_name} {address}" if apt_name else address

                    deal_date: Optional[date] = None
                    if deal_year and deal_month and deal_day:
                        try:
                            deal_date = date(int(deal_year), int(deal_month), int(deal_day))
                        except ValueError:
                            pass

                    source_id = f"molit_apt_{region_name}_{apt_name}_{yyyymm}_{jibun}_{floor_raw}"

                    p = PropertySchema(
                        source="naver",           # 실거래가 — 네이버 슬롯 활용
                        source_id=source_id,
                        property_type="아파트",
                        trade_type="매매",
                        address=address,
                        sido=sido,
                        sigungu=region_name,
                        area_m2=float(area) if area else None,
                        floor=_int_or_none(floor_raw),
                        price=price_won,
                        detail_url=None,
                        raw_data={
                            "apt_name":   apt_name,
                            "build_year": build_year,
                            "deal_date":  str(deal_date) if deal_date else None,
                            "source_api": "molit_apt_trade",
                            "yyyymm":     yyyymm,
                        },
                    )
                    items.append(p)
                except Exception as exc:
                    self._log.debug("아파트 항목 파싱 실패: %s", exc)
        except ET.ParseError as exc:
            self._log.warning("XML 파싱 오류: %s", exc)

        return items

    async def _fetch_apt_rent(
        self, law_code: str, yyyymm: str, region_name: str, sido: SidoType
    ) -> list[PropertySchema]:
        params = {
            "serviceKey": self._api_key,
            "LAWD_CD":    law_code,
            "DEAL_YMD":   yyyymm,
            "numOfRows":  "100",
            "pageNo":     "1",
        }
        try:
            resp = await self._get(APT_RENT_URL, params=params)
        except Exception as exc:
            self._log.warning("아파트 전월세 API 실패 [%s %s]: %s", region_name, yyyymm, exc)
            return []

        return self._parse_apt_rent_xml(resp.text, region_name, sido, yyyymm)

    def _parse_apt_rent_xml(
        self, xml_text: str, region_name: str, sido: SidoType, yyyymm: str
    ) -> list[PropertySchema]:
        items: list[PropertySchema] = []
        try:
            root = ET.fromstring(xml_text)
            for item in root.findall(".//item"):
                try:
                    deposit    = _text(item, "deposit")        # 보증금 (만원)
                    monthly    = _text(item, "monthlyRent")    # 월세 (만원)
                    apt_name   = _text(item, "aptNm")
                    dong       = _text(item, "umdNm")
                    jibun      = _text(item, "jibun")
                    area       = _text(item, "excluUseAr")
                    floor_raw  = _text(item, "floor")
                    yyyymm_key = yyyymm

                    deposit_won  = (_int_or_none(deposit) or 0) * 10_000
                    monthly_man  = _int_or_none(monthly) or 0
                    trade_type: str = "월세" if monthly_man > 0 else "전세"

                    address   = f"{sido} {region_name} {dong} {jibun}".strip()
                    source_id = f"molit_rent_{region_name}_{apt_name}_{yyyymm}_{jibun}_{floor_raw}"

                    p = PropertySchema(
                        source="naver",
                        source_id=source_id,
                        property_type="아파트",
                        trade_type=trade_type,
                        address=address,
                        sido=sido,
                        sigungu=region_name,
                        area_m2=float(area) if area else None,
                        floor=_int_or_none(floor_raw),
                        price=deposit_won if deposit_won else None,
                        raw_data={
                            "apt_name":    apt_name,
                            "deposit_man": deposit,
                            "monthly_man": monthly,
                            "source_api":  "molit_apt_rent",
                            "yyyymm":      yyyymm_key,
                        },
                    )
                    items.append(p)
                except Exception as exc:
                    self._log.debug("전월세 항목 파싱 실패: %s", exc)
        except ET.ParseError as exc:
            self._log.warning("XML 파싱 오류 (전월세): %s", exc)
        return items
