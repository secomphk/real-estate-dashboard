#!/usr/bin/env bash
# =============================================================================
#  서버 최초 설정 스크립트 (Ubuntu 22.04 LTS 기준)
#  사용법: curl -fsSL https://raw.githubusercontent.com/YOUR_ID/real-estate-dashboard/main/scripts/server-setup.sh | bash
# =============================================================================
set -euo pipefail

REPO_URL="https://github.com/secomphk/real-estate-dashboard.git"
APP_DIR="$HOME/real-estate-dashboard"

echo "=== [1/6] 시스템 패키지 업데이트 ==="
sudo apt-get update -qq
sudo apt-get upgrade -y -qq

echo "=== [2/6] Docker 설치 ==="
if ! command -v docker &>/dev/null; then
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker "$USER"
    echo "Docker 설치 완료 — 그룹 적용을 위해 재로그인이 필요할 수 있습니다."
else
    echo "Docker 이미 설치됨: $(docker --version)"
fi

echo "=== [3/6] Docker Compose Plugin 확인 ==="
docker compose version || { echo "docker compose 플러그인 없음"; exit 1; }

echo "=== [4/6] 프로젝트 클론 ==="
if [ -d "$APP_DIR/.git" ]; then
    echo "이미 존재 — git pull"
    cd "$APP_DIR" && git pull origin main
else
    git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"

echo "=== [5/6] .env 파일 설정 ==="
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "⚠️  .env 파일이 생성되었습니다. 아래 값을 반드시 수정하세요:"
    echo ""
    echo "  nano .env"
    echo ""
    echo "  필수 항목:"
    echo "    POSTGRES_PASSWORD   — 강력한 비밀번호로 변경"
    echo "    SECRET_KEY          — openssl rand -hex 32 결과값"
    echo "    ADMIN_API_KEY       — 관리자 API 키"
    echo "    PUBLIC_DATA_API_KEY_ENC — 공공데이터포털 인증키(Encoding)"
    echo "    PUBLIC_DATA_API_KEY     -- 공공데이터포털 인증키(Decoding)"
    echo "    KAKAO_REST_API_KEY  — 카카오 REST API 키"
    echo "    VITE_KAKAO_MAP_KEY  — 카카오 JavaScript 앱 키"
    echo ""
    read -rp "지금 편집하시겠습니까? (Y/n): " edit_now
    if [[ "${edit_now,,}" != "n" ]]; then
        "${EDITOR:-nano}" .env
    fi
else
    echo ".env 파일 존재 — 건너뜀"
fi

echo "=== [6/6] 서비스 시작 ==="
docker compose -f docker-compose.prod.yml up -d --build

echo ""
echo "============================================"
echo "  ✅ 설치 완료!"
echo "  서버 IP 주소로 접속: http://$(curl -s ifconfig.me)"
echo "  API 문서: http://$(curl -s ifconfig.me)/docs"
echo "============================================"
