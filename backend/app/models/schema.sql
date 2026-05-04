-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS postgis;

-- ============================================================
-- properties: 통합 매물 테이블
-- ============================================================
CREATE TABLE IF NOT EXISTS properties (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source          VARCHAR(20)  NOT NULL CHECK (source IN ('auction', 'onbid', 'naver')),
    source_id       VARCHAR(200) NOT NULL,
    property_type   VARCHAR(20)  NOT NULL CHECK (property_type IN ('아파트', '빌라', '단독주택', '상가', '토지', '오피스텔')),
    trade_type      VARCHAR(10)  NOT NULL CHECK (trade_type IN ('매매', '전세', '월세', '경매', '공매')),

    -- 주소
    address         TEXT         NOT NULL,
    sido            VARCHAR(10)  NOT NULL CHECK (sido IN ('서울', '경기')),
    sigungu         VARCHAR(50)  NOT NULL,

    -- 좌표
    lat             DECIMAL(10, 7),
    lng             DECIMAL(10, 7),

    -- 건물 정보
    area_m2         DECIMAL(10, 2),
    floor           INT,
    total_floor     INT,

    -- 가격
    price           BIGINT,           -- 매매/전세/월세/최저입찰가 (원)
    appraisal       BIGINT,           -- 감정가 (경매/공매)
    bid_count       INT  DEFAULT 0,   -- 유찰 횟수
    bid_date        DATE,             -- 매각기일

    -- 미디어 & 링크
    images          JSONB DEFAULT '[]'::jsonb,
    detail_url      TEXT,

    -- 원본 데이터 보존
    raw_data        JSONB DEFAULT '{}'::jsonb,

    -- 메타
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_source_id UNIQUE (source, source_id)
);

-- updated_at 자동 갱신 트리거
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_properties_updated_at
    BEFORE UPDATE ON properties
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- watchlist: 관심 매물
-- ============================================================
CREATE TABLE IF NOT EXISTS watchlist (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    property_id UUID        NOT NULL REFERENCES properties(id) ON DELETE CASCADE,
    session_id  VARCHAR(200) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_watchlist UNIQUE (property_id, session_id)
);

-- ============================================================
-- crawl_logs: 크롤링 이력
-- ============================================================
CREATE TABLE IF NOT EXISTS crawl_logs (
    id          BIGSERIAL PRIMARY KEY,
    source      VARCHAR(20)  NOT NULL CHECK (source IN ('auction', 'onbid', 'naver')),
    status      VARCHAR(10)  NOT NULL CHECK (status IN ('success', 'partial', 'failed')),
    count       INT          NOT NULL DEFAULT 0,
    error_msg   TEXT,
    crawled_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 인덱스
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_properties_sido        ON properties (sido);
CREATE INDEX IF NOT EXISTS idx_properties_sigungu     ON properties (sigungu);
CREATE INDEX IF NOT EXISTS idx_properties_source      ON properties (source);
CREATE INDEX IF NOT EXISTS idx_properties_trade_type  ON properties (trade_type);
CREATE INDEX IF NOT EXISTS idx_properties_price       ON properties (price);
CREATE INDEX IF NOT EXISTS idx_properties_bid_date    ON properties (bid_date);
CREATE INDEX IF NOT EXISTS idx_properties_latng       ON properties (lat, lng);
CREATE INDEX IF NOT EXISTS idx_properties_type_sido   ON properties (property_type, sido);
CREATE INDEX IF NOT EXISTS idx_properties_updated     ON properties (updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_watchlist_session      ON watchlist (session_id);
CREATE INDEX IF NOT EXISTS idx_crawl_logs_source_at   ON crawl_logs (source, crawled_at DESC);
