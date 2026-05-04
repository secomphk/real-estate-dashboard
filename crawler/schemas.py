"""크롤러 공통 Pydantic 스키마."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator


SourceType = Literal["auction", "onbid", "naver"]
PropertyType = Literal["아파트", "빌라", "단독주택", "상가", "토지", "오피스텔"]
TradeType = Literal["매매", "전세", "월세", "경매", "공매"]
SidoType = Literal["서울", "경기"]
CrawlStatus = Literal["success", "partial", "failed"]


class PropertySchema(BaseModel):
    """수집된 매물 단건 스키마 (DB 저장 전 정규화 완료 상태)."""

    id: UUID = Field(default_factory=uuid4)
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

    price: Optional[int] = None          # 원 단위
    appraisal: Optional[int] = None      # 감정가
    bid_count: int = 0                   # 유찰 횟수
    bid_date: Optional[date] = None      # 매각기일

    images: list[str] = Field(default_factory=list)
    detail_url: Optional[str] = None
    raw_data: dict = Field(default_factory=dict)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("price", "appraisal", mode="before")
    @classmethod
    def parse_price(cls, v: object) -> Optional[int]:
        if v is None:
            return None
        if isinstance(v, int):
            return v
        # "3억 2,500만" 같은 문자열 → 정수 변환은 호출자가 처리 후 전달
        cleaned = str(v).replace(",", "").replace(" ", "").replace("원", "")
        try:
            return int(cleaned)
        except ValueError:
            return None


class CrawlLogSchema(BaseModel):
    source: SourceType
    status: CrawlStatus
    count: int = 0
    error_msg: Optional[str] = None
    crawled_at: datetime = Field(default_factory=datetime.utcnow)
