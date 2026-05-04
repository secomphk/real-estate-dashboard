import { useWatchlist, useRemoveWatchlist } from '../hooks/useWatchlist'
import { PropertyCard } from '../components/PropertyCard'
import { SkeletonCard } from '../components/ui/SkeletonCard'
import { EmptyState } from '../components/ui/EmptyState'
import { ErrorState } from '../components/ui/ErrorState'
import { useNavigate } from 'react-router-dom'

export function Watchlist() {
  const navigate = useNavigate()
  const { data: items, isLoading, isError, refetch } = useWatchlist()
  const removeW = useRemoveWatchlist()

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-textPrimary">관심 매물</h1>
        {items?.length ? (
          <span className="text-sm text-textSecondary">{items.length}개 저장됨</span>
        ) : null}
      </div>

      {isError ? (
        <ErrorState onRetry={() => refetch()} />
      ) : isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      ) : !items?.length ? (
        <EmptyState
          icon="♡"
          title="관심 매물 없음"
          message="매물 카드의 하트 버튼을 눌러 관심 매물을 저장해 보세요."
          action={{ label: '매물 보러 가기', onClick: () => navigate('/') }}
        />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map(w => (
            <div key={w.id} className="relative group">
              <PropertyCard property={w.property} />
              {/* 삭제 버튼 오버레이 */}
              <button
                onClick={() => removeW.mutate(w.property.id)}
                disabled={removeW.isPending}
                className="absolute top-3 left-3 opacity-0 group-hover:opacity-100 transition-opacity bg-white/90 text-xs text-red-500 font-medium px-2 py-1 rounded-lg shadow-card hover:bg-red-50"
              >
                삭제
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
