"""관심 매물 API — session_id 기반 비로그인."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.models.property import Property, Watchlist
from app.schemas.property import PropertyResponse
from app.schemas.watchlist import WatchlistAdd, WatchlistItem

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


def _get_session_id(x_session_id: str = Header(..., alias="X-Session-Id")) -> str:
    if not x_session_id:
        raise HTTPException(status_code=400, detail="X-Session-Id 헤더 필요")
    return x_session_id


@router.get("", response_model=list[WatchlistItem], summary="관심 매물 목록")
async def list_watchlist(
    session_id: str = Depends(_get_session_id),
    db: AsyncSession = Depends(db_session),
):
    q = (
        select(Watchlist)
        .where(Watchlist.session_id == session_id)
        .order_by(Watchlist.created_at.desc())
    )
    result = await db.execute(q)
    items = result.scalars().all()

    # 매물 eager load
    out = []
    for w in items:
        prop_r = await db.execute(select(Property).where(Property.id == w.property_id))
        prop = prop_r.scalar_one_or_none()
        if prop:
            out.append(
                WatchlistItem(
                    id=w.id,
                    session_id=w.session_id,
                    created_at=w.created_at,
                    property=PropertyResponse.model_validate(prop),
                )
            )
    return out


@router.post("", status_code=status.HTTP_201_CREATED, summary="관심 매물 추가")
async def add_watchlist(
    body: WatchlistAdd,
    db: AsyncSession = Depends(db_session),
):
    # 매물 존재 확인
    prop_r = await db.execute(select(Property).where(Property.id == body.property_id))
    if not prop_r.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="매물을 찾을 수 없습니다.")

    # 중복 확인
    dup_r = await db.execute(
        select(Watchlist).where(
            and_(
                Watchlist.property_id == body.property_id,
                Watchlist.session_id == body.session_id,
            )
        )
    )
    if dup_r.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="이미 관심 매물로 등록되어 있습니다.")

    w = Watchlist(property_id=body.property_id, session_id=body.session_id)
    db.add(w)
    await db.flush()
    return {"id": str(w.id), "message": "관심 매물에 추가되었습니다."}


@router.delete("/{property_id}", status_code=status.HTTP_204_NO_CONTENT, summary="관심 매물 삭제")
async def remove_watchlist(
    property_id: UUID,
    session_id: str = Depends(_get_session_id),
    db: AsyncSession = Depends(db_session),
):
    r = await db.execute(
        select(Watchlist).where(
            and_(
                Watchlist.property_id == property_id,
                Watchlist.session_id == session_id,
            )
        )
    )
    w = r.scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="관심 매물을 찾을 수 없습니다.")
    await db.delete(w)
