import { useState } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { useProperties, useMapPins } from '../hooks/useProperties'
import { useSummary } from '../hooks/useStats'
import { useFilterStore } from '../store/filterStore'
import { useUIStore } from '../store/uiStore'
import { PropertyCard } from '../components/PropertyCard'
import { MapView } from '../components/MapView'
import { SkeletonCard, SkeletonKPI } from '../components/ui/SkeletonCard'
import { EmptyState } from '../components/ui/EmptyState'
import { ErrorState } from '../components/ui/ErrorState'
import type { MapPin } from '../types/property'

const KPI_COLORS = ['#EF4444', '#F97316', '#22C55E']

function KPICard({ title, value, sub, chart }: { title: string; value: string; sub?: string; chart?: React.ReactNode }) {
  return (
    <div className="bg-surface rounded-2xl shadow-card p-5 flex items-start justify-between">
      <div>
        <p className="text-xs font-medium text-textSecondary mb-1">{title}</p>
        <p className="text-2xl font-bold text-textPrimary">{value}</p>
        {sub && <p className="text-xs text-textSecondary mt-1">{sub}</p>}
      </div>
      {chart && <div className="w-16 h-16">{chart}</div>}
    </div>
  )
}

export function Dashboard() {
  const { filter, setFilter, resetFilter } = useFilterStore()
  const { viewMode, setViewMode, mobileTab, setMobileTab } = useUIStore()
  const [bbox, setBbox] = useState<{ lat_min: number; lat_max: number; lng_min: number; lng_max: number } | undefined>()
  const [selectedPin, setSelectedPin] = useState<MapPin | null>(null)

  const { data: summary, isLoading: summaryLoading } = useSummary()
  const { data: propData, isLoading: propsLoading, isError, refetch } = useProperties(filter)
  const { data: mapPins = [] } = useMapPins({ ...filter, ...bbox })

  const totalProps = summary
    ? (summary.total_count.auction + summary.total_count.onbid + summary.total_count.naver)
    : 0

  const pieData = summary ? [
    { name: '경매', value: summary.total_count.auction },
    { name: '공매', value: summary.total_count.onbid   },
    { name: '네이버', value: summary.total_count.naver },
  ] : []

  return (
    <div className="space-y-5 animate-fade-in">
      {/* KPI 카드 */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {summaryLoading ? (
          Array.from({ length: 4 }).map((_, i) => <SkeletonKPI key={i} />)
        ) : (
          <>
            <KPICard
              title="총 매물 수"
              value={totalProps.toLocaleString()}
              sub={`경매 ${summary?.total_count.auction ?? 0} / 공매 ${summary?.total_count.onbid ?? 0} / 네이버 ${summary?.total_count.naver ?? 0}`}
              chart={
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} dataKey="value" cx="50%" cy="50%" outerRadius={28} innerRadius={16} strokeWidth={0}>
                      {pieData.map((_, i) => <Cell key={i} fill={KPI_COLORS[i]} />)}
                    </Pie>
                    <Tooltip formatter={(v: number) => v.toLocaleString()} />
                  </PieChart>
                </ResponsiveContainer>
              }
            />
            <KPICard
              title="평균 유찰가율"
              value={summary?.avg_bid_ratio != null ? `${summary.avg_bid_ratio}%` : '-'}
              sub="감정가 대비 최저입찰가"
            />
            <KPICard
              title="이번 주 경매 예정"
              value={(summary?.upcoming_auctions ?? 0).toLocaleString()}
              sub="경매 · 공매 합산"
            />
            <KPICard
              title="오늘 신규 등록"
              value={(summary?.new_today ?? 0).toLocaleString()}
              sub="전체 소스 합산"
            />
          </>
        )}
      </div>

      {/* 모바일 탭 */}
      <div className="lg:hidden flex border border-border rounded-xl overflow-hidden">
        {(['list', 'map'] as const).map(tab => (
          <button
            key={tab}
            onClick={() => setMobileTab(tab)}
            className={`flex-1 py-2 text-sm font-medium transition-colors ${
              mobileTab === tab ? 'bg-primary text-white' : 'text-textSecondary hover:bg-gray-50'
            }`}
          >
            {tab === 'list' ? '📋 목록' : '🗺 지도'}
          </button>
        ))}
      </div>

      {/* 메인 영역 */}
      <div className="grid lg:grid-cols-2 gap-5 items-start">
        {/* 지도 */}
        <div className={`${mobileTab !== 'map' ? 'hidden lg:block' : ''}`}>
          <div className="bg-surface rounded-2xl shadow-card overflow-hidden" style={{ height: '560px' }}>
            <MapView
              pins={mapPins}
              onBboxChange={setBbox}
              onPinClick={setSelectedPin}
              height="560px"
            />
          </div>
        </div>

        {/* 매물 목록 */}
        <div className={`${mobileTab !== 'list' ? 'hidden lg:block' : ''} space-y-3`}>
          {/* 툴바 */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-textSecondary">
              {propData ? `총 ${propData.total.toLocaleString()}건` : '조회 중...'}
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setViewMode('card')}
                className={`p-1.5 rounded-lg transition-colors ${viewMode === 'card' ? 'text-primary bg-primary-light' : 'text-textSecondary hover:bg-gray-100'}`}
              >⊞</button>
              <button
                onClick={() => setViewMode('table')}
                className={`p-1.5 rounded-lg transition-colors ${viewMode === 'table' ? 'text-primary bg-primary-light' : 'text-textSecondary hover:bg-gray-100'}`}
              >≡</button>
            </div>
          </div>

          {/* 결과 */}
          {isError ? (
            <ErrorState onRetry={() => refetch()} />
          ) : propsLoading ? (
            viewMode === 'card'
              ? <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">{Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}</div>
              : <div className="space-y-1">{Array.from({ length: 8 }).map((_, i) => <div key={i} className="h-12 bg-gray-100 animate-pulse rounded" />)}</div>
          ) : !propData?.items.length ? (
            <EmptyState action={{ label: '필터 초기화', onClick: resetFilter }} />
          ) : viewMode === 'card' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {propData.items.map(p => <PropertyCard key={p.id} property={p} view="card" />)}
            </div>
          ) : (
            <div className="bg-surface rounded-2xl shadow-card overflow-hidden">
              <table className="w-full text-left">
                <thead className="bg-gray-50 border-b border-border">
                  <tr>
                    {['출처', '종류', '주소', '가격', '면적', '매각기일', '관심'].map(h => (
                      <th key={h} className="px-4 py-3 text-xs font-semibold text-textSecondary">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {propData.items.map(p => <PropertyCard key={p.id} property={p} view="table" />)}
                </tbody>
              </table>
            </div>
          )}

          {/* 페이지네이션 */}
          {propData && propData.total > filter.size && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <button
                disabled={filter.page === 1}
                onClick={() => setFilter({ page: filter.page - 1 })}
                className="px-3 py-1.5 rounded-xl border border-border text-sm text-textSecondary disabled:opacity-40 hover:bg-gray-50 transition-colors"
              >← 이전</button>
              <span className="text-sm text-textSecondary">
                {filter.page} / {Math.ceil(propData.total / filter.size)}
              </span>
              <button
                disabled={filter.page >= Math.ceil(propData.total / filter.size)}
                onClick={() => setFilter({ page: filter.page + 1 })}
                className="px-3 py-1.5 rounded-xl border border-border text-sm text-textSecondary disabled:opacity-40 hover:bg-gray-50 transition-colors"
              >다음 →</button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
