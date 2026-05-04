import { useState } from 'react'
import { useFilterStore } from '../store/filterStore'
import { useUIStore } from '../store/uiStore'
import { useRegions } from '../hooks/useRegions'
import type { PropertyType, Sido, SortKey, TradeType } from '../types/property'

const PROPERTY_TYPES: PropertyType[] = ['아파트', '빌라', '단독주택', '상가', '토지', '오피스텔']
const TRADE_TYPES:    TradeType[]    = ['매매', '전세', '월세', '경매', '공매']
const SORT_OPTIONS: { value: SortKey; label: string }[] = [
  { value: 'date_desc',       label: '최신순' },
  { value: 'price_asc',       label: '가격 낮은순' },
  { value: 'price_desc',      label: '가격 높은순' },
  { value: 'bid_count_desc',  label: '유찰 많은순' },
]
const SOURCES = [
  { value: 'auction', label: '경매', color: 'text-auction' },
  { value: 'onbid',   label: '공매', color: 'text-onbid'   },
  { value: 'naver',   label: '네이버', color: 'text-naver' },
]

function ToggleBtn({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
        active ? 'bg-primary text-white border-primary' : 'bg-white text-textSecondary border-border hover:border-primary/40'
      }`}
    >
      {children}
    </button>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mb-5">
      <p className="text-xs font-semibold text-textSecondary uppercase tracking-wide mb-2">{title}</p>
      {children}
    </div>
  )
}

export function FilterPanel() {
  const { filter, setFilter, resetFilter, activeCount } = useFilterStore()
  const toggleFilter = useUIStore(s => s.toggleFilter)
  const { data: regions } = useRegions()

  const sido = (filter.sido && filter.sido !== 'all') ? filter.sido as Sido : undefined
  const sigunguList = regions?.find(r => r.sido === sido)?.sigungu_list ?? []

  return (
    <aside className="fixed right-0 top-0 z-40 h-full w-80 bg-surface shadow-2xl flex flex-col animate-slide-up overflow-hidden">
      {/* 헤더 */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-border shrink-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-textPrimary">필터</span>
          {activeCount() > 0 && (
            <span className="bg-primary text-white text-xs font-bold px-2 py-0.5 rounded-full">{activeCount()}</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button onClick={resetFilter} className="text-xs text-textSecondary hover:text-primary transition-colors">초기화</button>
          <button onClick={toggleFilter} className="w-8 h-8 rounded-xl border border-border flex items-center justify-center text-textSecondary hover:bg-gray-50 transition-colors">✕</button>
        </div>
      </div>

      {/* 내용 */}
      <div className="flex-1 overflow-y-auto px-5 py-4">
        {/* 소스 */}
        <Section title="출처">
          <div className="flex flex-wrap gap-2">
            {SOURCES.map(s => (
              <ToggleBtn
                key={s.value}
                active={filter.source === s.value}
                onClick={() => setFilter({ source: filter.source === s.value ? undefined : s.value })}
              >
                {s.label}
              </ToggleBtn>
            ))}
          </div>
        </Section>

        {/* 지역 */}
        <Section title="지역">
          <div className="space-y-2">
            <select
              value={filter.sido ?? ''}
              onChange={e => setFilter({ sido: e.target.value || undefined, sigungu: undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
            >
              <option value="">시도 전체</option>
              <option value="서울">서울</option>
              <option value="경기">경기</option>
            </select>
            {sigunguList.length > 0 && (
              <select
                value={filter.sigungu ?? ''}
                onChange={e => setFilter({ sigungu: e.target.value || undefined })}
                className="w-full px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
              >
                <option value="">시군구 전체</option>
                {sigunguList.map(sg => <option key={sg} value={sg}>{sg}</option>)}
              </select>
            )}
          </div>
        </Section>

        {/* 물건종류 */}
        <Section title="물건종류">
          <div className="flex flex-wrap gap-2">
            {PROPERTY_TYPES.map(t => (
              <ToggleBtn
                key={t}
                active={filter.property_type === t}
                onClick={() => setFilter({ property_type: filter.property_type === t ? undefined : t })}
              >
                {t}
              </ToggleBtn>
            ))}
          </div>
        </Section>

        {/* 거래유형 */}
        <Section title="거래유형">
          <div className="flex flex-wrap gap-2">
            {TRADE_TYPES.map(t => (
              <ToggleBtn
                key={t}
                active={filter.trade_type === t}
                onClick={() => setFilter({ trade_type: filter.trade_type === t ? undefined : t })}
              >
                {t}
              </ToggleBtn>
            ))}
          </div>
        </Section>

        {/* 가격 범위 (만원) */}
        <Section title="가격 범위 (만원)">
          <div className="flex items-center gap-2">
            <input
              type="number"
              placeholder="최소"
              value={filter.price_min ?? ''}
              onChange={e => setFilter({ price_min: e.target.value ? Number(e.target.value) : undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
            <span className="text-textSecondary text-sm shrink-0">~</span>
            <input
              type="number"
              placeholder="최대"
              value={filter.price_max ?? ''}
              onChange={e => setFilter({ price_max: e.target.value ? Number(e.target.value) : undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
          </div>
        </Section>

        {/* 면적 범위 */}
        <Section title="전용면적 (㎡)">
          <div className="flex items-center gap-2">
            <input
              type="number"
              placeholder="최소"
              value={filter.area_min ?? ''}
              onChange={e => setFilter({ area_min: e.target.value ? Number(e.target.value) : undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
            <span className="text-textSecondary text-sm shrink-0">~</span>
            <input
              type="number"
              placeholder="최대"
              value={filter.area_max ?? ''}
              onChange={e => setFilter({ area_max: e.target.value ? Number(e.target.value) : undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
          </div>
        </Section>

        {/* 매각기일 */}
        <Section title="매각기일">
          <div className="flex items-center gap-2">
            <input
              type="date"
              value={filter.bid_date_from ?? ''}
              onChange={e => setFilter({ bid_date_from: e.target.value || undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
            <span className="text-textSecondary text-sm shrink-0">~</span>
            <input
              type="date"
              value={filter.bid_date_to ?? ''}
              onChange={e => setFilter({ bid_date_to: e.target.value || undefined })}
              className="w-full px-3 py-2 rounded-xl border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
            />
          </div>
        </Section>

        {/* 정렬 */}
        <Section title="정렬">
          <select
            value={filter.sort}
            onChange={e => setFilter({ sort: e.target.value as SortKey })}
            className="w-full px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
          >
            {SORT_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </Section>

        {/* 적용된 필터 태그 */}
        {activeCount() > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-2">
            {filter.source && <Tag label={`출처: ${filter.source}`} onRemove={() => setFilter({ source: undefined })} />}
            {filter.sido   && <Tag label={`시도: ${filter.sido}`}  onRemove={() => setFilter({ sido: undefined, sigungu: undefined })} />}
            {filter.sigungu && <Tag label={filter.sigungu}         onRemove={() => setFilter({ sigungu: undefined })} />}
            {filter.property_type && <Tag label={filter.property_type} onRemove={() => setFilter({ property_type: undefined })} />}
            {filter.trade_type    && <Tag label={filter.trade_type}    onRemove={() => setFilter({ trade_type: undefined })} />}
            {filter.price_min != null && <Tag label={`최소 ${filter.price_min.toLocaleString()}만`} onRemove={() => setFilter({ price_min: undefined })} />}
            {filter.price_max != null && <Tag label={`최대 ${filter.price_max.toLocaleString()}만`} onRemove={() => setFilter({ price_max: undefined })} />}
          </div>
        )}
      </div>
    </aside>
  )
}

function Tag({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-1 bg-primary-light text-primary text-xs rounded-full font-medium">
      {label}
      <button onClick={onRemove} className="hover:text-primary-dark">✕</button>
    </span>
  )
}
