#!/usr/bin/env bash
# =============================================================================
#  Let's Encrypt SSL 인증서 발급 스크립트
#  사전 조건: 도메인 DNS A 레코드가 이 서버 IP를 가리켜야 함
#  사용법: bash scripts/ssl-setup.sh your-domain.com
# =============================================================================
set -euo pipefail

DOMAIN="${1:-}"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"

if [ -z "$DOMAIN" ]; then
    echo "사용법: $0 <도메인>"
    echo "예시:   $0 realestate.example.com"
    exit 1
fi

echo "=== [1/4] Certbot 컨테이너로 인증서 발급 ==="
docker run --rm \
    -v "$APP_DIR/nginx/certbot/conf:/etc/letsencrypt" \
    -v "$APP_DIR/nginx/certbot/www:/var/www/certbot" \
    -p 80:80 \
    certbot/certbot certonly \
        --standalone \
        --email "admin@$DOMAIN" \
        --agree-tos \
        --no-eff-email \
        -d "$DOMAIN" -d "www.$DOMAIN"

echo "=== [2/4] nginx.conf에 도메인 적용 ==="
# nginx.conf의 HTTPS 블록 주석을 해제하고 YOUR_DOMAIN을 실제 도메인으로 교체
sed -i "s/YOUR_DOMAIN/$DOMAIN/g" "$APP_DIR/nginx/nginx.conf"
# HTTP→HTTPS 리다이렉트 활성화 (HTTP 블록에서 / 위치 교체)
sed -i 's|try_files \$uri \$uri/ /index.html;|return 301 https://$host$request_uri;|g' \
    "$APP_DIR/nginx/nginx.conf"

echo "=== [3/4] HTTPS 블록 주석 해제 ==="
# Python으로 nginx.conf 내의 주석 블록 해제
python3 - "$APP_DIR/nginx/nginx.conf" "$DOMAIN" <<'PYEOF'
import sys, re

path, domain = sys.argv[1], sys.argv[2]
with open(path) as f:
    content = f.read()

# 주석 처리된 HTTPS 블록 전체를 찾아 주석 해제
content = re.sub(r'#\s*(server \{)', r'\1', content)
content = re.sub(r'#\s*(listen 443)', r'    \1', content)
content = re.sub(r'#\s*(server_name YOUR_DOMAIN)', rf'    server_name {domain} www.{domain};', content)
content = re.sub(r'#\s*(ssl_)', r'    \1', content)
content = re.sub(r'#\s*(add_header Strict)', r'    \1', content)
content = content.replace('# }', '}')
content = content.replace('#     ...', '')

with open(path, 'w') as f:
    f.write(content)
print(f"✅ nginx.conf 도메인({domain}) 적용 완료")
PYEOF

echo "=== [4/4] Nginx 재시작 ==="
docker compose -f "$APP_DIR/docker-compose.prod.yml" restart nginx

echo ""
echo "============================================"
echo "  ✅ HTTPS 설정 완료!"
echo "  https://$DOMAIN"
echo "  인증서는 90일마다 자동 갱신됩니다 (certbot 컨테이너)"
echo "============================================"
