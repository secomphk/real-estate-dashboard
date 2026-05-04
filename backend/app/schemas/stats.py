"""통계 관련 Pydantic 스키마."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SourceCount(BaseModel):
    auction: int = 0
    onbid: int = 0
    naver: int = 0


class SummaryResponse(BaseModel):
    total_count: SourceCount
    avg_bid_ratio: Optional[float] = None     # 감정가 대비 최저가 평균 (%)
    upcoming_auctions: int = 0                 # 이번 주 경매 예정
    new_today: int = 0                         # 오늘 신규 등록
    last_updated: Optional[datetime] = None


class PriceTrendItem(BaseModel):
    month: str                # "2026-04"
    avg_price: int            # 원 단위
    count: int


class BidRatioItem(BaseModel):
    range: str                # "60~70%"
    count: int


class RegionTree(BaseModel):
    sido: str
    sigungu_list: list[str]
