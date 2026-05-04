#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ── 경로 설정 ──────────────────────────────────────────────────────────── #
$ROOT = Split-Path $PSScriptRoot -Parent
Set-Location $ROOT

# ── 색상 헬퍼 ──────────────────────────────────────────────────────────── #
function Write-Header {
    Clear-Host
    Write-Host ""
    Write-Host "  ╔══════════════════════════════════════════════╗" -ForegroundColor Cyan
    Write-Host "  ║      🏢  부동산 대시보드  관리 콘솔          ║" -ForegroundColor Cyan
    Write-Host "  ║   서울·경기 경매 · 공매 · 네이버 통합 조회   ║" -ForegroundColor Cyan
    Write-Host "  ╚══════════════════════════════════════════════╝" -ForegroundColor Cyan
    Write-Host ""
}

function Write-OK   ($msg) { Write-Host "  ✅  $msg" -ForegroundColor Green }
function Write-Warn ($msg) { Write-Host "  ⚠️  $msg" -ForegroundColor Yellow }
function Write-Err  ($msg) { Write-Host "  ❌  $msg" -ForegroundColor Red }
function Write-Info ($msg) { Write-Host "  ℹ️  $msg" -ForegroundColor Cyan }
function Write-Step ($msg) { Write-Host "  ▶   $msg" -ForegroundColor White }

# ── 사전 점검 ──────────────────────────────────────────────────────────── #
function Test-Docker {
    try {
        $null = docker info 2>$null
        if ($LASTEXITCODE -ne 0) { return $false }
        return $true
    } catch { return $false }
}

function Test-DockerCompose {
    try {
        $null = docker compose version 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

function Assert-Prerequisites {
    Write-Step "환경 점검 중..."
    $ok = $true

    if (-not (Test-Docker)) {
        Write-Err "Docker Desktop이 실행 중이지 않습니다."
        Write-Info "Docker Desktop을 시작한 뒤 다시 실행하세요."
        $ok = $false
    } else {
        Write-OK "Docker 실행 중"
    }

    if (-not (Test-DockerCompose)) {
        Write-Err "docker compose 명령을 찾을 수 없습니다."
        $ok = $false
    } else {
        Write-OK "Docker Compose 사용 가능"
    }

    if (-not $ok) {
        Write-Host ""
        Read-Host "  아무 키나 눌러 종료"
        exit 1
    }
}

# ── .env 설정 ──────────────────────────────────────────────────────────── #
function Ensure-EnvFile {
    if (-not (Test-Path "$ROOT\.env")) {
        Write-Warn ".env 파일이 없습니다. .env.example 을 복사합니다."
        Copy-Item "$ROOT\.env.example" "$ROOT\.env"
        Write-OK ".env 파일 생성 완료"
        Write-Warn "필요한 경우 .env 파일을 열어 API 키를 확인하세요."
        Start-Sleep 2
    }
}

# ── 서비스 상태 조회 ──────────────────────────────────────────────────── #
function Get-ServiceStatus {
    $lines = docker compose ps --format "table {{.Name}}\t{{.Status}}" 2>$null
    return $lines
}

function Show-Status {
    Write-Host "  ── 서비스 상태 ──────────────────────────────" -ForegroundColor DarkGray
    $status = docker compose ps 2>$null
    if ($status) {
        $status | ForEach-Object {
            if ($_ -match "running|Up")   { Write-Host "  $_" -ForegroundColor Green  }
            elseif ($_ -match "Exit|Stop") { Write-Host "  $_" -ForegroundColor Red    }
            else                           { Write-Host "  $_" -ForegroundColor Gray   }
        }
    } else {
        Write-Warn "실행 중인 서비스가 없습니다."
    }
    Write-Host ""
}

# ── 액션: 전체 시작 ─────────────────────────────────────────────────────── #
function Start-All {
    Write-Header
    Assert-Prerequisites
    Ensure-EnvFile
    Write-Host ""
    Write-Step "전체 서비스를 시작합니다 (첫 실행 시 이미지 빌드로 수 분 소요)..."
    Write-Host ""
    docker compose up --build -d
    if ($LASTEXITCODE -ne 0) {
        Write-Err "서비스 시작에 실패했습니다. 위 오류를 확인하세요."
        Read-Host "  아무 키나 눌러 계속"
        return
    }
    Write-Host ""
    Write-OK "모든 서비스가 시작되었습니다!"
    Write-Host ""
    Write-Host "  ┌─────────────────────────────────────────┐" -ForegroundColor DarkCyan
    Write-Host "  │  🌐 대시보드    http://localhost:3000    │" -ForegroundColor Cyan
    Write-Host "  │  📋 API 문서    http://localhost:8000/docs│" -ForegroundColor Cyan
    Write-Host "  │  💚 헬스체크    http://localhost:8000/api/health│" -ForegroundColor Cyan
    Write-Host "  └─────────────────────────────────────────┘" -ForegroundColor DarkCyan
    Write-Host ""

    $open = Read-Host "  브라우저에서 대시보드를 열까요? (Y/n)"
    if ($open -ne 'n' -and $open -ne 'N') {
        Start-Process "http://localhost:3000"
    }
}

# ── 액션: 전체 중지 ─────────────────────────────────────────────────────── #
function Stop-All {
    Write-Header
    Write-Step "모든 서비스를 중지합니다..."
    docker compose down
    Write-OK "서비스가 중지되었습니다."
    Start-Sleep 1
}

# ── 액션: 재시작 ────────────────────────────────────────────────────────── #
function Restart-All {
    Write-Header
    Write-Step "모든 서비스를 재시작합니다..."
    docker compose restart
    Write-OK "재시작 완료"
    Start-Sleep 1
}

# ── 액션: 로그 보기 ─────────────────────────────────────────────────────── #
function Show-Logs {
    Write-Header
    Write-Host "  서비스를 선택하세요:" -ForegroundColor Yellow
    Write-Host "  [1] 백엔드 (FastAPI)"
    Write-Host "  [2] 크롤러"
    Write-Host "  [3] 프론트엔드"
    Write-Host "  [4] PostgreSQL"
    Write-Host "  [5] 전체"
    Write-Host "  [0] 뒤로"
    Write-Host ""
    $sel = Read-Host "  선택"
    $svc = switch ($sel) {
        "1" { "backend"  }
        "2" { "crawler"  }
        "3" { "frontend" }
        "4" { "postgres" }
        "5" { ""         }
        default { $null  }
    }
    if ($null -eq $svc) { return }
    Write-Info "Ctrl+C 로 로그 보기 종료"
    Write-Host ""
    if ($svc -eq "") {
        docker compose logs -f --tail=100
    } else {
        docker compose logs -f --tail=100 $svc
    }
}

# ── 액션: 크롤러 수동 실행 ──────────────────────────────────────────────── #
function Run-Crawler {
    Write-Header
    Write-Host "  크롤러를 선택하세요:" -ForegroundColor Yellow
    Write-Host "  [1] 법원 경매 (공공API)"
    Write-Host "  [2] 법원 경매 (HTML)"
    Write-Host "  [3] 온비드 공매"
    Write-Host "  [4] 국토부 실거래가"
    Write-Host "  [5] 네이버 부동산"
    Write-Host "  [0] 뒤로"
    Write-Host ""
    $sel = Read-Host "  선택"

    $script = switch ($sel) {
        "1" { "scrapers/openapi/auction_api.py" }
        "2" { "scrapers/auction.py"             }
        "3" { "scrapers/onbid.py"               }
        "4" { "scrapers/openapi/molit.py"       }
        "5" { "scrapers/naver.py"               }
        default { $null }
    }
    if ($null -eq $script) { return }

    Write-Step "크롤러 실행 중: $script"
    docker compose exec crawler python $script
    Write-Host ""
    Read-Host "  완료. 아무 키나 눌러 계속"
}

# ── 액션: 헬스체크 ──────────────────────────────────────────────────────── #
function Check-Health {
    Write-Header
    Write-Step "헬스체크 요청 중..."
    Write-Host ""
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:8000/api/health" -TimeoutSec 5
        Write-OK "API 서버 정상 응답"
        Write-Host ""
        Write-Host "  DB    : " -NoNewline; Write-Host $resp.db    -ForegroundColor $(if ($resp.db -eq 'connected') {'Green'} else {'Red'})
        Write-Host "  Redis : " -NoNewline; Write-Host $resp.redis -ForegroundColor $(if ($resp.redis -eq 'connected') {'Green'} else {'Red'})
        Write-Host ""
        Write-Host "  마지막 크롤링:" -ForegroundColor Gray
        $resp.last_crawl.PSObject.Properties | ForEach-Object {
            Write-Host ("    {0,-8}: {1}  [{2}]" -f $_.Name, $_.Value.crawled_at, $_.Value.status) -ForegroundColor Gray
        }
    } catch {
        Write-Err "API 서버에 연결할 수 없습니다. 서비스가 실행 중인지 확인하세요."
    }
    Write-Host ""
    Read-Host "  아무 키나 눌러 계속"
}

# ── 액션: 데이터 초기화 ─────────────────────────────────────────────────── #
function Reset-Data {
    Write-Header
    Write-Warn "⚠️  이 작업은 PostgreSQL 데이터를 모두 삭제합니다!"
    Write-Host ""
    $confirm = Read-Host "  정말 초기화하시겠습니까? (yes 입력)"
    if ($confirm -ne "yes") {
        Write-Info "취소되었습니다."
        Start-Sleep 1
        return
    }
    Write-Step "서비스 중지 및 볼륨 삭제..."
    docker compose down -v
    Write-OK "데이터가 초기화되었습니다. '전체 시작'으로 재기동하세요."
    Start-Sleep 2
}

# ── 액션: 브라우저 열기 ─────────────────────────────────────────────────── #
function Open-Browser {
    Write-Header
    Write-Host "  열 페이지를 선택하세요:" -ForegroundColor Yellow
    Write-Host "  [1] 대시보드   http://localhost:3000"
    Write-Host "  [2] API 문서   http://localhost:8000/docs"
    Write-Host "  [3] ReDoc      http://localhost:8000/redoc"
    Write-Host "  [0] 뒤로"
    Write-Host ""
    $sel = Read-Host "  선택"
    $url = switch ($sel) {
        "1" { "http://localhost:3000" }
        "2" { "http://localhost:8000/docs" }
        "3" { "http://localhost:8000/redoc" }
        default { $null }
    }
    if ($url) { Start-Process $url }
}

# ── 메인 메뉴 루프 ──────────────────────────────────────────────────────── #
while ($true) {
    Write-Header
    Show-Status

    Write-Host "  ── 메뉴 ─────────────────────────────────────" -ForegroundColor DarkGray
    Write-Host "  [1] 🚀  전체 서비스 시작"          -ForegroundColor Green
    Write-Host "  [2] 🛑  전체 서비스 중지"          -ForegroundColor Red
    Write-Host "  [3] 🔄  전체 서비스 재시작"
    Write-Host "  [4] 📋  로그 보기"
    Write-Host "  [5] 🕷  크롤러 수동 실행"
    Write-Host "  [6] 💚  헬스체크"
    Write-Host "  [7] 🌐  브라우저 열기"
    Write-Host "  [8] 🗑  데이터 초기화 (주의)"      -ForegroundColor DarkRed
    Write-Host "  [0] 종료"
    Write-Host ""

    $choice = Read-Host "  선택하세요"
    Write-Host ""

    switch ($choice) {
        "1" { Start-All      }
        "2" { Stop-All       }
        "3" { Restart-All    }
        "4" { Show-Logs      }
        "5" { Run-Crawler    }
        "6" { Check-Health   }
        "7" { Open-Browser   }
        "8" { Reset-Data     }
        "0" { Write-Info "종료합니다."; exit 0 }
        default { Write-Warn "올바른 번호를 입력하세요." ; Start-Sleep 1 }
    }
}
