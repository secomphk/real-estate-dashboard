# 🏢 부동산 대시보드

> 서울·경기 **경매(법원)**, **공매(온비드)**, **네이버 부동산** 매물을 실시간으로 통합 조회하는 풀스택 대시보드

![Backend](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![Frontend](https://img.shields.io/badge/React-18-61dafb?logo=react)
![DB](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)
![Cache](https://img.shields.io/badge/Redis-7-dc382d?logo=redis)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| 통합 매물 조회 | 경매·공매·네이버 필터, 가격/면적/지역/날짜 범위 검색 |
| 카카오맵 연동 | 소스별 커스텀 마커, 클러스터링, 오버레이 팝업 |
| 시세 분석 | 월별 평균가 추이, 낙찰가율 분포, 소스별 현황 차트 |
| 관심 매물 | 비로그인 세션 기반 저장·삭제 |
| 자동 크롤링 | 경매 06:00, 공매 06:30, 네이버 6시간마다 |

---

## 기술 스택

```
Backend  : FastAPI · SQLAlchemy 2.0(async) · asyncpg · Alembic · Redis
Crawler  : httpx · BeautifulSoup4 · Playwright · APScheduler · Tenacity
Frontend : React 18 · TypeScript · Vite · Tailwind CSS · Zustand · React Query · Recharts
Database : PostgreSQL 15 + PostGIS
Infra    : Docker · Nginx · GitHub Actions · Let's Encrypt
```

---

## 로컬 실행

### 사전 준비

- Docker Desktop 설치
- 카카오 개발자 계정 (지오코딩 + 지도 API)

### 환경변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 아래 값을 채워주세요:
#   POSTGRES_PASSWORD, SECRET_KEY
#   KAKAO_REST_API_KEY   (크롤러 지오코딩용)
#   VITE_KAKAO_MAP_KEY   (프론트엔드 지도 표시용)
```

### 한 줄 실행

```bash
docker-compose up --build
```

| 서비스 | URL |
|--------|-----|
| 프론트엔드 | http://localhost:3000 |
| API 문서 (Swagger) | http://localhost:8000/docs |
| API 문서 (ReDoc) | http://localhost:8000/redoc |
| 헬스체크 | http://localhost:8000/api/health |

---

## 크롤러 수동 실행

```bash
# 컨테이너 내부에서
docker-compose exec crawler python scrapers/auction.py   # 경매 (서울중앙지법)
docker-compose exec crawler python scrapers/onbid.py     # 공매 (서울·경기)
docker-compose exec crawler python scrapers/naver.py     # 네이버 (강남구 샘플)

# 스케줄러 재시작
docker-compose restart crawler
```

관리자 API로 수동 트리거:

```bash
curl -X POST http://localhost:8000/api/admin/crawl/auction \
     -H "X-API-Key: ${ADMIN_API_KEY}"
```

---

## API 문서

전체 엔드포인트: **http://localhost:8000/docs**

주요 엔드포인트:

| Method | Path | 설명 |
|--------|------|------|
| `GET`  | `/api/properties` | 매물 목록 (필터 + 페이지네이션) |
| `GET`  | `/api/properties/{id}` | 매물 상세 |
| `GET`  | `/api/properties/map` | 지도 핀 좌표 목록 |
| `GET`  | `/api/stats/summary` | KPI 요약 |
| `GET`  | `/api/stats/price-trend` | 가격 추이 |
| `GET`  | `/api/stats/bid-ratio` | 낙찰가율 분포 |
| `GET`  | `/api/regions` | 지역 트리 |
| `POST` | `/api/watchlist` | 관심 매물 추가 |
| `POST` | `/api/admin/crawl/{source}` | 수동 크롤링 (X-API-Key 필요) |

---

## 필수 환경변수

| 변수 | 설명 | 예시 |
|------|------|------|
| `POSTGRES_DB` | DB 이름 | `real_estate` |
| `POSTGRES_USER` | DB 사용자 | `reuser` |
| `POSTGRES_PASSWORD` | DB 비밀번호 | `strong_password` |
| `SECRET_KEY` | 앱 시크릿 | `openssl rand -hex 32` |
| `ADMIN_API_KEY` | 관리자 API 키 | `admin-secret` |
| `KAKAO_REST_API_KEY` | 카카오 REST API (지오코딩) | `발급 후 입력` |
| `VITE_KAKAO_MAP_KEY` | 카카오 JS API (지도) | `발급 후 입력` |
| `SLACK_WEBHOOK_URL` | 슬랙 알림 (선택) | `https://hooks.slack.com/...` |

전체 목록: [`.env.example`](.env.example)

---

## 테스트

```bash
# 백엔드
cd backend
pip install -r requirements-test.txt aiosqlite
pytest

# 프론트엔드
cd frontend
npm install
npm test
npm run test:coverage
```

---

## 프로덕션 배포

```bash
# SSL 인증서 발급 (최초 1회)
docker-compose -f docker-compose.prod.yml run --rm certbot \
  certonly --webroot --webroot-path=/var/www/certbot \
  -d yourdomain.com --email your@email.com --agree-tos

# 서비스 시작
docker-compose -f docker-compose.prod.yml up -d
```

GitHub Actions 시크릿 설정: `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`

---

## 프로젝트 구조

```
real-estate-dashboard/
├── backend/          FastAPI 백엔드
│   ├── app/
│   │   ├── api/      라우터 (properties, stats, watchlist, admin, health)
│   │   ├── core/     설정, DB, Redis, 캐시
│   │   ├── models/   SQLAlchemy ORM
│   │   └── schemas/  Pydantic 스키마
│   └── tests/        pytest 테스트
├── crawler/          크롤러 모듈
│   ├── scrapers/     auction, onbid, naver
│   └── utils/        db, geocoder, notify
├── frontend/         React 대시보드
│   └── src/
│       ├── components/ UI 컴포넌트
│       ├── pages/      대시보드, 분석, 상세, 관심
│       ├── hooks/      React Query 훅
│       └── store/      Zustand 스토어
└── nginx/            Nginx 리버스 프록시 설정
```

---

## License

MIT © 2026
