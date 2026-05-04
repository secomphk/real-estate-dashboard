"""슬랙 웹훅 알림 유틸리티."""
from __future__ import annotations

import logging
import os
from collections import defaultdict
from datetime import datetime

import httpx

logger = logging.getLogger(__name__)

_fail_counts: dict[str, int] = defaultdict(int)
ALERT_THRESHOLD = 3


async def notify_slack(message: str, level: str = "info") -> None:
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return

    emoji = {"info": "ℹ️", "warning": "⚠️", "error": "🚨"}.get(level, "📢")
    payload = {
        "text": f"{emoji} *부동산 크롤러 알림*",
        "blocks": [
            {"type": "section", "text": {"type": "mrkdwn", "text": f"{emoji} *{message}*"}},
            {"type": "context", "elements": [
                {"type": "mrkdwn", "text": f"시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
            ]},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(webhook_url, json=payload)
    except Exception as e:
        logger.debug("슬랙 알림 실패: %s", e)


async def track_failure(source: str, error: str) -> None:
    """실패 횟수 추적 — ALERT_THRESHOLD 초과 시 슬랙 알림."""
    _fail_counts[source] += 1
    count = _fail_counts[source]

    if count >= ALERT_THRESHOLD:
        await notify_slack(
            f"[{source}] 크롤링 연속 {count}회 실패\n오류: {error[:200]}",
            level="error",
        )
        _fail_counts[source] = 0  # 알림 후 카운트 리셋


async def track_success(source: str, count: int) -> None:
    """성공 시 실패 카운트 초기화, 일별 요약 로그."""
    _fail_counts[source] = 0
    logger.info("[%s] 크롤링 성공: %d건", source, count)
