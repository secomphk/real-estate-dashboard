"""매물 관련 Pydantic 스키마."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


SourceType = Literal["auction", "onbid", "naver"]
PropertyType = Literal["아파트", "빌라", "단독주택", "상가", "토지", "오피스텔"]
TradeType = Literal["매매", "전세", "월세", "경매", "공매"]
SidoType = Literal["서울", "경기"]
SortType = Literal["price_asc", "price_desc", "date_desc", "bid_count_desc"]


# ── 응답 스키마 ─────────────────────────────────────────────────────────── #

class PropertyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: SourceType
    source_id: str
    property_type: PropertyType
    trade_type: TradeType
    address: str
    sido: SidoType
    sigungu: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    area_m2: Optional[float] = None
    floor: Optional[int] = None
    total_floor: Optional[int] = None
    price: Optional[int] = None
    appraisal: Optional[int] = None
    bid_count: int = 0
    bid_date: Optional[date] = None
    images: list[str] = []
    detail_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    @property
    def bid_ratio(self) -> Optional[float]:
        """감정가 대비 최저가 비율 (%)."""
        if self.appraisal and self.price and self.appraisal > 0:
            return round(self.price / self.appraisal * 100, 1)
        return None


class PropertyDetailResponse(PropertyResponse):
    raw_data: dict[str, Any] = {}


class PropertyListResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list[PropertyResponse]


class PropertyMapItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    lat: float
    lng: float
    source: SourceType
    price: Optional[int] = None
    property_type: PropertyType
    trade_type: TradeType
    sigungu: str


# ── 쿼리 파라미터 스키마 ────────────────────────────────────────────────── #

class PropertyFilter(BaseModel):
    source: Optional[str] = None              # "all" | SourceType
    sido: Optional[str] = None               # "all" | SidoType
    sigungu: Optional[str] = None
    property_type: Optional[PropertyType] = None
    trade_type: Optional[TradeType] = None
    price_min: Optional[int] = Field(None, ge=0, description="최소 가격 (만원)")
    price_max: Optional[int] = Field(None, ge=0, description="최대 가격 (만원)")
    area_min: Optional[float] = Field(None, ge=0, description="최소 면적 (m²)")
    area_max: Optional[float] = Field(None, ge=0, description="최대 면적 (m²)")
    bid_date_from: Optional[date] = None
    bid_date_to: Optional[date] = None
    sort: SortType = "date_desc"
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)

    # 지도 전용 bbox
    lat_min: Optional[float] = None
    lat_max: Optional[float] = None
    lng_min: Optional[float] = None
    lng_max: Optional[float] = None
