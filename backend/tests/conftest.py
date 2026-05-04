"""pytest 공통 픽스처."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch

import fakeredis.aioredis as fakeredis
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.property import CrawlLog, Property, Watchlist

# ── 인메모리 SQLite 엔진 (테스트 전용) ───────────────────────────────────── #
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="session")
async def engine():
    eng = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    """앱 전체를 테스트용 DB + 가짜 Redis로 교체한 ASGI 클라이언트."""
    fake_redis = fakeredis.FakeRedis(decode_responses=True)

    async def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db

    with patch("app.core.redis.get_redis", return_value=fake_redis):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac

    app.dependency_overrides.clear()


# ── 테스트 데이터 팩토리 ─────────────────────────────────────────────────── #

def make_property(**kwargs) -> Property:
    defaults = dict(
        id=uuid.uuid4(),
        source="auction",
        source_id=str(uuid.uuid4()),
        property_type="아파트",
        trade_type="경매",
        address="서울특별시 강남구 테헤란로 123",
        sido="서울",
        sigungu="강남구",
        lat=37.5012,
        lng=127.0396,
        area_m2=84.99,
        floor=5,
        total_floor=20,
        price=500_000_0000,
        appraisal=700_000_0000,
        bid_count=1,
        bid_date=date(2026, 5, 20),
        images=[],
        detail_url="https://example.com/1",
        raw_data={},
        created_at=datetime.now(tz=timezone.utc),
        updated_at=datetime.now(tz=timezone.utc),
    )
    defaults.update(kwargs)
    return Property(**defaults)


@pytest_asyncio.fixture
async def seed_properties(db_session: AsyncSession) -> list[Property]:
    """각 소스·시도별 샘플 데이터 6건 삽입."""
    props = [
        make_property(source="auction", sido="서울", sigungu="강남구",  price=500_000_0000),
        make_property(source="auction", sido="서울", sigungu="서초구",  price=300_000_0000),
        make_property(source="onbid",   sido="경기", sigungu="수원시",  price=200_000_0000),
        make_property(source="onbid",   sido="경기", sigungu="성남시",  price=150_000_0000),
        make_property(source="naver",   sido="서울", sigungu="마포구",  price=800_000_0000, trade_type="매매"),
        make_property(source="naver",   sido="경기", sigungu="용인시",  price=400_000_0000, trade_type="전세"),
    ]
    db_session.add_all(props)
    await db_session.commit()
    return props


pytest_plugins = ("anyio",)
