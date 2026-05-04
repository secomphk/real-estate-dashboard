import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { usePropertyDetail } from '../hooks/useProperties'
import { useAddWatchlist, useIsWatchlisted, useRemoveWatchlist } from '../hooks/useWatchlist'
import { MapView } from '../components/MapView'
import { SourceBadge } from '../components/ui/SourceBadge'
import { ErrorState } from '../components/ui/ErrorState'
import { bidRatio, dDay, formatArea, formatDate, formatPrice, formatFloor } from '../utils/format'

const DEFAULT_IMG = 'https://placehold.co/800x480/e5e7eb/9ca3af?text=No+Image'

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <>
      <dt className="text-sm text-textSecondary">{label}</dt>
      <dd className="text-sm font-medium text-textPrimary">{value ?? '-'}</dd>
    </>
  )
}

export function PropertyDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate  = useNavigate()
  const [imgIdx, setImgIdx] = useState(0)
  const [imgErr, setImgErr] = useState(false)

  const { data: p, isLoading, isError, refetch } = usePropertyDetail(id)
  const isWatched = useIsWatchlisted(id ?? '')
  const addW      = useAddWatchlist()
  const removeW   = useRemoveWatchlist()

  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto space-y-4 animate-pulse">
        <div className="h-8 w-48 bg-gray-200 rounded mb-6" />
        <div className="h-96 bg-gray-200 rounded-2xl" />
        <div className="grid grid-cols-2 gap-4">
          {Array.from({ length: 8 }).map((_, i) => <div key={i} className="h-6 bg-gray-200 rounded" />)}
        </div>
      </div>
    )
  }
  if (isError || !p) return <ErrorState onRetry={() => refetch()} />

  const isAuction = p.trade_type === '경매' || p.trade_type === '공매'
  const imgs = p.images.length ? p.images : [DEFAULT_IMG]
  const currentImg = (!imgErr && imgs[imgIdx]) ? imgs[imgIdx] : DEFAULT_IMG

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in">
      {/* 뒤로 가기 */}
      <button onClick={() => navigate(-1)} className="flex items-center gap-1 text-sm text-textSecondary hover:text-textPrimary transition-colors">
        ← 목록으로
      </button>

      {/* 헤더 */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <SourceBadge source={p.source} />
            <span className="text-sm text-textSecondary">{p.property_type}</span>
            <span className="text-sm text-textSecondary">{p.trade_type}</span>
            {isAuction && dDay(p.bid_date) && (
              <span className="bg-yellow-500 text-white text-xs font-bold px-2 py-0.5 rounded-full">{dDay(p.bid_date)}</span>
            )}
          </div>
          <h1 className="text-xl font-bold text-textPrimary">{p.address}</h1>
        </div>
        <button
          onClick={() => (isWatched ? removeW.mutate(p.id) : addW.mutate(p.id))}
          className="flex items-center gap-2 px-4 py-2 rounded-xl border border-border text-sm font-medium hover:bg-gray-50 transition-colors"
        >
          {isWatched ? '❤️ 관심 해제' : '🤍 관심 추가'}
        </button>
      </div>

      {/* 사진 갤러리 */}
      <div className="bg-surface rounded-2xl shadow-card overflow-hidden">
        <div className="relative h-80 bg-gray-100">
          <img
            key={currentImg}
            src={currentImg}
            alt="매물 사진"
            onError={() => setImgErr(true)}
            className="w-full h-full object-cover"
          />
          {imgs.length > 1 && (
            <>
              <button
                onClick={() => { setImgIdx(i => Math.max(0, i - 1)); setImgErr(false) }}
                disabled={imgIdx === 0}
                className="absolute left-3 top-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-white/80 flex items-center justify-center shadow-card disabled:opacity-30"
              >←</button>
              <button
                onClick={() => { setImgIdx(i => Math.min(imgs.length - 1, i + 1)); setImgErr(false) }}
                disabled={imgIdx === imgs.length - 1}
                className="absolute right-3 top-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-white/80 flex items-center justify-center shadow-card disabled:opacity-30"
              >→</button>
              <div className="absolute bottom-3 right-3 bg-black/50 text-white text-xs px-2 py-1 rounded-full">
                {imgIdx + 1} / {imgs.length}
              </div>
            </>
          )}
        </div>
        {/* 썸네일 스트립 */}
        {imgs.length > 1 && (
          <div className="flex gap-2 px-4 py-3 overflow-x-auto">
            {imgs.map((src, i) => (
              <button
                key={i}
                onClick={() => { setImgIdx(i); setImgErr(false) }}
                className={`w-16 h-12 rounded-lg overflow-hidden shrink-0 border-2 transition-colors ${i === imgIdx ? 'border-primary' : 'border-transparent'}`}
              >
                <img src={src} alt="" className="w-full h-full object-cover" />
              </button>
            ))}
          </div>
        )}
      </div>

      {/* 2컬럼 정보 + 지도 */}
      <div className="grid md:grid-cols-2 gap-5">
        {/* 기본 정보 */}
        <div className="bg-surface rounded-2xl shadow-card p-5">
          <h2 className="font-semibold text-textPrimary mb-4">기본 정보</h2>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
            <InfoRow label="물건종류"  value={p.property_type} />
            <InfoRow label="거래유형"  value={p.trade_type} />
            <InfoRow label="시도"      value={p.sido} />
            <InfoRow label="시군구"    value={p.sigungu} />
            <InfoRow label="전용면적"  value={formatArea(p.area_m2)} />
            <InfoRow label="층"        value={formatFloor(p.floor, p.total_floor)} />
          </dl>
        </div>

        {/* 가격 정보 */}
        <div className="bg-surface rounded-2xl shadow-card p-5">
          <h2 className="font-semibold text-textPrimary mb-4">가격 정보</h2>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
            <InfoRow label={isAuction ? '최저입찰가' : '가격'} value={
              <span className="text-primary font-bold text-base">{formatPrice(p.price)}</span>
            } />
            {isAuction && <>
              <InfoRow label="감정가"    value={formatPrice(p.appraisal)} />
              <InfoRow label="낙찰가율"  value={bidRatio(p.price, p.appraisal)} />
              <InfoRow label="유찰횟수"  value={`${p.bid_count}회`} />
              <InfoRow label="매각기일"  value={formatDate(p.bid_date)} />
            </>}
          </dl>
        </div>
      </div>

      {/* 경매/공매 전용 — 입찰 정보 */}
      {isAuction && (
        <div className="bg-surface rounded-2xl shadow-card p-5">
          <h2 className="font-semibold text-textPrimary mb-4">경매 정보</h2>
          <dl className="grid grid-cols-2 md:grid-cols-4 gap-x-6 gap-y-3">
            <InfoRow label="사건번호" value={String(p.raw_data?.case_no ?? '-')} />
            <InfoRow label="담당법원" value={String(p.raw_data?.court_code ?? p.raw_data?.organ_nm ?? '-')} />
            <InfoRow label="물건종류(원본)" value={String(p.raw_data?.prop_type_raw ?? '-')} />
          </dl>
        </div>
      )}

      {/* 소형 지도 */}
      {p.lat && p.lng && (
        <div className="bg-surface rounded-2xl shadow-card overflow-hidden">
          <div className="px-5 pt-4 pb-2">
            <h2 className="font-semibold text-textPrimary">위치</h2>
          </div>
          <MapView
            pins={[{ id: p.id, lat: p.lat, lng: p.lng, source: p.source, price: p.price, property_type: p.property_type, trade_type: p.trade_type, sigungu: p.sigungu }]}
            centerPin={{ lat: p.lat, lng: p.lng }}
            height="280px"
          />
        </div>
      )}

      {/* 원본 링크 */}
      {p.detail_url && (
        <div className="flex justify-end">
          <a
            href={p.detail_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors"
          >
            원본 사이트에서 보기 ↗
          </a>
        </div>
      )}
    </div>
  )
}
