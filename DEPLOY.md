# 🚀 인터넷 배포 가이드

> GitHub: https://github.com/secomphk/real-estate-dashboard

---

## 목차

1. [서버 선택 가이드](#1-서버-선택-가이드)
2. [서버 최초 설정](#2-서버-최초-설정)
3. [프로젝트 배포 (HTTP)](#3-프로젝트-배포-http)
4. [HTTPS 설정 (도메인 있을 때)](#4-https-설정-도메인-있을-때)
5. [GitHub Actions CI/CD 자동 배포](#5-github-actions-cicd-자동-배포)
6. [카카오 API 도메인 등록](#6-카카오-api-도메인-등록)
7. [운영 관리 명령어](#7-운영-관리-명령어)
8. [트러블슈팅](#8-트러블슈팅)

---

## 1. 서버 선택 가이드

### 추천 클라우드 서비스 (월 비용 기준)

| 서비스 | 사양 | 월 비용 | 추천도 |
|--------|------|---------|--------|
| **Oracle Cloud Free Tier** | VM.Standard.E2.1 (1코어, 1GB) | **무료** | ⭐⭐⭐ |
| **Naver Cloud Platform** | Micro (1vCPU, 1GB) | ~11,000원 | ⭐⭐⭐⭐ |
| **AWS Lightsail** | 1vCPU, 1GB, 40GB SSD | $5/월 (~7,000원) | ⭐⭐⭐⭐ |
| **DigitalOcean Droplet** | 1vCPU, 1GB | $6/월 | ⭐⭐⭐ |
| **Vultr** | 1vCPU, 1GB | $6/월 | ⭐⭐⭐ |

> **최소 사양**: 1vCPU, 1GB RAM, 20GB SSD  
> **권장 사양**: 2vCPU, 2GB RAM, 40GB SSD (크롤러 + DB 동시 운영)

### OS
- **Ubuntu 22.04 LTS** (권장)
- Ubuntu 20.04 LTS (가능)

---

## 2. 서버 최초 설정

### 서버 접속 후 아래 명령어 실행

```bash
# 자동 설치 스크립트 (Ubuntu 22.04)
curl -fsSL https://raw.githubusercontent.com/secomphk/real-estate-dashboard/main/scripts/server-setup.sh | bash
```

### 또는 수동으로 단계별 설치

```bash
# 1. 패키지 업데이트
sudo apt-get update && sudo apt-get upgrade -y

# 2. Docker 설치
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker   # 그룹 즉시 적용

# 3. 프로젝트 클론
git clone https://github.com/secomphk/real-estate-dashboard.git
cd real-estate-dashboard

# 4. .env 파일 생성
cp .env.example .env
nano .env   # 아래 항목 필수 수정 ↓
```

### .env 필수 항목

```env
# PostgreSQL 비밀번호 (강력하게 변경!)
POSTGRES_PASSWORD=여기를_강력한_비밀번호로_변경

# 앱 시크릿 키 (아래 명령으로 생성)
# openssl rand -hex 32
SECRET_KEY=생성된_64자리_hex_값

# 관리자 API 키
ADMIN_API_KEY=원하는_관리자_키

# 공공데이터포털 인증키
PUBLIC_DATA_API_KEY_ENC=80PkcvEA9oyqeJTwlAG%2F...  # Encoding 키
PUBLIC_DATA_API_KEY=80PkcvEA9oyqeJTwlAG/...         # Decoding 키

# 카카오 API
KAKAO_REST_API_KEY=카카오_REST_API_키
VITE_KAKAO_MAP_KEY=카카오_JavaScript_앱_키
```

---

## 3. 프로젝트 배포 (HTTP)

> 도메인 없이 IP 주소로 바로 사용 가능

```bash
cd ~/real-estate-dashboard

# 프로덕션 서버 시작
docker compose -f docker-compose.prod.yml up -d --build

# 시작 확인 (1-2분 대기)
docker compose -f docker-compose.prod.yml ps

# 헬스체크
curl http://localhost/api/health
```

### 접속 주소

| 서비스 | 주소 |
|--------|------|
| **대시보드** | `http://서버IP주소` |
| **API 문서** | `http://서버IP주소/docs` |
| **헬스체크** | `http://서버IP주소/api/health` |

### 서버 IP 확인

```bash
curl -s ifconfig.me
```

> ⚠️ **방화벽 설정 필요**: 클라우드 콘솔에서 포트 **80**, **443** 인바운드 허용

---

## 4. HTTPS 설정 (도메인 있을 때)

### 사전 조건

1. 도메인 구입 (가비아, 후이즈, Namecheap 등)
2. DNS A 레코드 → 서버 IP 설정 (전파 최대 24시간)

### SSL 인증서 발급

```bash
cd ~/real-estate-dashboard

# 도메인 입력 (예: realestate.example.com)
bash scripts/ssl-setup.sh realestate.example.com
```

### DNS 전파 확인

```bash
nslookup realestate.example.com
# 또는
dig realestate.example.com +short
```

### 접속 확인

```
https://realestate.example.com
```

---

## 5. GitHub Actions CI/CD 자동 배포

> `main` 브랜치에 push할 때마다 자동으로 서버에 배포됩니다.

### GitHub Secrets 설정

GitHub 리포지토리 → **Settings → Secrets and variables → Actions → New repository secret**

| Secret 이름 | 설명 | 예시 |
|-------------|------|------|
| `DEPLOY_HOST` | 서버 IP 주소 | `123.456.789.0` |
| `DEPLOY_USER` | SSH 사용자명 | `ubuntu` |
| `DEPLOY_SSH_KEY` | SSH 개인키 (전체 내용) | `-----BEGIN OPENSSH PRIVATE KEY-----...` |
| `DEPLOY_PORT` | SSH 포트 (기본 22) | `22` |

### SSH 키 생성 (로컬 PC에서)

```bash
# 키 생성
ssh-keygen -t ed25519 -C "github-deploy" -f ~/.ssh/github_deploy

# 공개키를 서버에 등록
ssh-copy-id -i ~/.ssh/github_deploy.pub ubuntu@서버IP

# 개인키 내용 확인 (→ DEPLOY_SSH_KEY에 입력)
cat ~/.ssh/github_deploy
```

### 배포 흐름

```
git push origin main
       ↓
GitHub Actions 실행
  ├── 1. 백엔드 pytest 테스트
  ├── 2. 프론트엔드 vitest 테스트
  ├── 3. Docker 이미지 빌드 & GHCR 푸시
  └── 4. SSH로 서버 접속 → docker compose pull & up
```

---

## 6. 카카오 API 도메인 등록

카카오 지도가 외부 도메인에서 동작하려면 **도메인을 등록**해야 합니다.

1. [카카오 개발자 콘솔](https://developers.kakao.com) 접속
2. 내 애플리케이션 → 앱 선택
3. **플랫폼 → Web** 탭
4. **사이트 도메인 추가**:
   ```
   http://서버IP주소
   https://yourdomain.com
   ```
5. 저장

---

## 7. 운영 관리 명령어

```bash
# 서버 접속 후 프로젝트 디렉토리로 이동
cd ~/real-estate-dashboard

# 서비스 상태 확인
docker compose -f docker-compose.prod.yml ps

# 실시간 로그
docker compose -f docker-compose.prod.yml logs -f --tail=100

# 서비스별 로그
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml logs -f crawler
docker compose -f docker-compose.prod.yml logs -f nginx

# 크롤러 수동 실행
docker compose -f docker-compose.prod.yml exec crawler python scrapers/openapi/auction_api.py
docker compose -f docker-compose.prod.yml exec crawler python scrapers/onbid.py
docker compose -f docker-compose.prod.yml exec crawler python scrapers/naver.py

# 서비스 재시작
docker compose -f docker-compose.prod.yml restart backend
docker compose -f docker-compose.prod.yml restart crawler

# 전체 중지
docker compose -f docker-compose.prod.yml down

# 최신 코드 반영 (수동 배포)
git pull origin main
docker compose -f docker-compose.prod.yml up -d --build

# DB 백업
docker exec re_postgres_prod pg_dump -U reuser real_estate > backup_$(date +%Y%m%d).sql

# 디스크 사용량 확인
docker system df
docker volume ls
```

---

## 8. 트러블슈팅

### 포트 80 이미 사용 중

```bash
sudo lsof -i :80
sudo systemctl stop apache2  # Apache 사용 중인 경우
sudo systemctl stop nginx    # 시스템 Nginx 사용 중인 경우
```

### DB 연결 오류

```bash
# PostgreSQL 컨테이너 상태 확인
docker compose -f docker-compose.prod.yml logs postgres

# DB 직접 접속
docker exec -it re_postgres_prod psql -U reuser -d real_estate
```

### 크롤러가 데이터를 수집하지 않음

```bash
# 공공데이터포털 키 확인
docker compose -f docker-compose.prod.yml exec crawler env | grep PUBLIC_DATA

# 크롤러 직접 실행 (디버그 모드)
docker compose -f docker-compose.prod.yml exec crawler python -c "
import asyncio, os
from scrapers.openapi.auction_api import AuctionApiScraper
async def main():
    s = AuctionApiScraper()
    result = await s.crawl(max_pages=1)
    print(f'수집된 매물: {len(result)}건')
asyncio.run(main())
"
```

### 카카오 지도가 표시되지 않음

- 카카오 개발자 콘솔 → 플랫폼 → Web → 사이트 도메인에 현재 접속 주소 추가
- JavaScript 앱 키와 REST API 키가 올바른지 확인

### 메모리 부족 (1GB RAM 서버)

```bash
# 스왑 2GB 추가
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

---

## 빠른 시작 요약

```bash
# 서버에서 실행 (복붙하면 됩니다)
git clone https://github.com/secomphk/real-estate-dashboard.git
cd real-estate-dashboard
cp .env.example .env && nano .env   # API 키 입력
docker compose -f docker-compose.prod.yml up -d --build
echo "접속: http://$(curl -s ifconfig.me)"
```
