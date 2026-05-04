import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Property } from '../types/property'
import { SourceBadge } from './ui/SourceBadge'
import { dDay, formatArea, formatDate, formatPrice, bidRatio } from '../utils/format'
import { useAddWatchlist, useIsWatchlisted, useRemoveWatchlist } from '../hooks/useWatchlist'

const DEFAULT_IMG = 'https://placehold.co/400x240/e5e7eb/9ca3af?text=No+Image'

interface Props { property: Property; view?: 'card' | 'table' }

export function PropertyCard({ property: p, view = 'card' }: Props) {
  const navigate  = useNavigate()
  const isWatched = useIsWatchlisted(p.id)
  const addW      = useAddWatchlist()
  const removeW   = useRemoveWatchlist()
  const [imgErr, setImgErr]  = useState(false)

  const isAuction = p.trade_type === '경매' || p.trade_type === '공매'
  const dday      = dDay(p.bid_date)
  const imgSrc    = (!imgErr && p.images?.[0]) ? p.images[0] : DEFAULT_IMG

  const toggleWatchlist = (e: React.MouseEvent) => {
    e.stopPropagation()
    isWatched ? removeW.mutate(p.id) : addW.mutate(p.id)
  }

  if (view === 'table') {
    return (
      <tr
        className="border-b border-border hover:bg-gray-50 cursor-pointer transition-colors"
        onClick={() => navigate(`/property/${p.id}`)}
      >
        <td className="px-4 py-3"><SourceBadge source={p.source} /></td>
        <td className="px-4 py-3 text-sm text-textPrimary font-medium">{p.property_type}</td>
        <td className="px-4 py-3 text-sm text-textSecondary max-w-xs truncate">{p.address}</td>
        <td className="px-4 py-3 text-sm font-semibold text-textPrimary whitespace-nowrap">{formatPrice(p.price)}</td>
        <td className="px-4 py-3 text-sm text-textSecondary whitespace-nowrap">{formatArea(p.area_m2)}</td>
        <td className="px-4 py-3 text-sm text-textSecondary whitespace-nowrap">
          {isAuction ? formatDate(p.bid_date) : '-'}
        </td>
        <td className="px-4 py-3">
          <button onClick={toggleWatchlist} className="text-lg">
            {isWatched ? '❤️' : '🤍'}
          </button>
        </td>
      </tr>
    )
  }

  return (
    <article
      className="bg-surface rounded-2xl shadow-card hover:shadow-card-hover transition-all duration-200 cursor-pointer overflow-hidden group animate-slide-up"
      onClick={() => navigate(`/property/${p.id}`)}
    >
      {/* 이미지 */}
      <div className="relative h-44 bg-gray-100 overflow-hidden">
        <img
          src={imgSrc}
          alt={p.address}
          onError={() => setImgErr(true)}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
        />
        {/* D-day 배지 */}
        {isAuction && dday && (
          <span className={`absolute top-2 left-2 px-2 py-0.5 rounded-full text-xs font-bold ${
            dday === '마감' ? 'bg-gray-500 text-white' :
            dday === 'D-day' ? 'bg-red-500 text-white' :
            'bg-yellow-500 text-white'
          }`}>
            {dday}
          </span>
        )}
        {/* 관심 버튼 */}
        <button
          onClick={toggleWatchlist}
          className="absolute top-2 right-2 w-8 h-8 rounded-full bg-white/80 backdrop-blur-sm flex items-center justify-center text-base hover:bg-white transition-colors shadow-sm"
          aria-label="관심 매물"
        >
          {isWatched ? '❤️' : '🤍'}
        </button>
      </div>

      {/* 내용 */}
      <div className="p-4">
        {/* 배지 행 */}
        <div className="flex items-center gap-1.5 mb-2">
          <SourceBadge source={p.source} />
          <span className="text-xs text-textSecondary bg-gray-100 px-2 py-0.5 rounded-full">{p.property_type}</span>
          <span className="text-xs text-textSecondary bg-gray-100 px-2 py-0.5 rounded-full">{p.trade_type}</span>
        </div>

        {/* 주소 */}
        <p className="text-sm text-textSecondary truncate mb-1">{p.sigungu}</p>
        <p className="text-xs text-textSecondary/70 truncate mb-2">{p.address}</p>

        {/* 가격 */}
        <p className="text-xl font-bold text-textPrimary mb-2">{formatPrice(p.price)}</p>

        {/* 면적·층 */}
        <div className="flex items-center gap-3 text-xs text-textSecondary mb-2">
          {p.area_m2 && <span>{formatArea(p.area_m2)}</span>}
          {p.floor && <span>{p.floor}층</span>}
        </div>

        {/* 경매/공매 전용 정보 */}
        {isAuction && (
          <div className="mt-2 pt-2 border-t border-border grid grid-cols-2 gap-1 text-xs">
            <div className="text-textSecondary">감정가</div>
            <div className="text-right font-medium">{formatPrice(p.appraisal)}</div>
            <div className="text-textSecondary">낙찰가율</div>
            <div className="text-right font-medium text-primary">{bidRatio(p.price, p.appraisal)}</div>
            <div className="text-textSecondary">유찰</div>
            <div className="text-right font-medium text-auction">{p.bid_count}회</div>
            {p.bid_date && (
              <>
                <div className="text-textSecondary">매각기일</div>
                <div className="text-right font-medium">{formatDate(p.bid_date)}</div>
              </>
            )}
          </div>
        )}
      </div>
    </article>
  )
}
