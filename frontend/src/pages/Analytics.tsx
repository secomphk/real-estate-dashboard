import { useState } from 'react'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts'
import { useBidRatio, usePriceTrend, useSummary } from '../hooks/useStats'
import { useRegions } from '../hooks/useRegions'
import { ErrorState } from '../components/ui/ErrorState'
import type { PropertyType, Sido } from '../types/property'

const PROPERTY_TYPES: PropertyType[] = ['아파트', '빌라', '단독주택', '상가', '토지', '오피스텔']
const PIE_COLORS = ['#2563EB', '#EF4444', '#F97316', '#22C55E', '#A855F7', '#EAB308']

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-surface rounded-2xl shadow-card p-5">
      <h2 className="font-semibold text-textPrimary mb-4">{title}</h2>
      {children}
    </div>
  )
}

const priceFormatter = (v: number) =>
  v >= 1_0000_0000 ? `${(v / 1_0000_0000).toFixed(1)}억` : `${Math.floor(v / 10_000).toLocaleString()}만`

export function Analytics() {
  const [sido, setSido] = useState<string>('서울')
  const [sigungu, setSigungu] = useState<string>('')
  const [propertyType, setPropertyType] = useState<string>('아파트')

  const { data: regions }   = useRegions()
  const { data: summary }   = useSummary()
  const { data: trend, isError: trendErr, refetch: trendRefetch } =
    usePriceTrend({ sido, sigungu: sigungu || undefined, property_type: propertyType, months: 12 })
  const { data: bidRatios, isError: ratioErr } = useBidRatio()

  const sigunguList = regions?.find(r => r.sido === sido)?.sigungu_list ?? []

  // 소스별 매물 수 차트
  const sourceData = summary ? [
    { name: '경매',  value: summary.total_count.auction, fill: '#EF4444' },
    { name: '공매',  value: summary.total_count.onbid,   fill: '#F97316' },
    { name: '네이버', value: summary.total_count.naver,   fill: '#22C55E' },
  ] : []

  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="text-xl font-bold text-textPrimary">시세 분석</h1>

      {/* 필터 바 */}
      <div className="bg-surface rounded-2xl shadow-card p-4 flex flex-wrap gap-3 items-center">
        <select
          value={sido}
          onChange={e => { setSido(e.target.value); setSigungu('') }}
          className="px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
        >
          <option value="서울">서울</option>
          <option value="경기">경기</option>
        </select>
        <select
          value={sigungu}
          onChange={e => setSigungu(e.target.value)}
          className="px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
        >
          <option value="">시군구 전체</option>
          {sigunguList.map(sg => <option key={sg} value={sg}>{sg}</option>)}
        </select>
        <select
          value={propertyType}
          onChange={e => setPropertyType(e.target.value)}
          className="px-3 py-2 rounded-xl border border-border text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary/30"
        >
          {PROPERTY_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {/* 2×2 차트 그리드 */}
      <div className="grid md:grid-cols-2 gap-5">
        {/* 1. 평균 가격 추이 (라인 차트) */}
        <ChartCard title={`${sido} ${sigungu || ''} ${propertyType} 월평균 가격 추이`}>
          {trendErr ? (
            <ErrorState onRetry={() => trendRefetch()} />
          ) : !trend?.length ? (
            <div className="flex items-center justify-center h-48 text-sm text-textSecondary">데이터 없음</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={trend} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} tickFormatter={v => v.slice(5)} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={priceFormatter} width={56} />
                <Tooltip
                  formatter={(v: number) => [priceFormatter(v), '평균가']}
                  labelFormatter={l => `${l} 기준`}
                  contentStyle={{ borderRadius: '12px', border: '1px solid #E5E7EB', fontSize: '12px' }}
                />
                <Line type="monotone" dataKey="avg_price" stroke="#2563EB" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* 2. 소스별 매물 수 (바 차트) */}
        <ChartCard title="출처별 매물 현황">
          {!sourceData.length ? (
            <div className="flex items-center justify-center h-48 text-sm text-textSecondary">로딩 중...</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={sourceData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={v => v.toLocaleString()} width={56} />
                <Tooltip
                  formatter={(v: number) => [v.toLocaleString(), '매물 수']}
                  contentStyle={{ borderRadius: '12px', border: '1px solid #E5E7EB', fontSize: '12px' }}
                />
                <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                  {sourceData.map((d, i) => <Cell key={i} fill={d.fill} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* 3. 낙찰가율 분포 (히스토그램) */}
        <ChartCard title="경매 낙찰가율 분포">
          {ratioErr ? (
            <ErrorState />
          ) : !bidRatios?.length ? (
            <div className="flex items-center justify-center h-48 text-sm text-textSecondary">데이터 없음</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={bidRatios} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} width={40} />
                <Tooltip
                  formatter={(v: number) => [v.toLocaleString(), '건수']}
                  contentStyle={{ borderRadius: '12px', border: '1px solid #E5E7EB', fontSize: '12px' }}
                />
                <Bar dataKey="count" fill="#2563EB" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* 4. 물건종류별 파이 차트 (가격 추이 count 활용) */}
        <ChartCard title="월별 매물 등록 건수">
          {!trend?.length ? (
            <div className="flex items-center justify-center h-48 text-sm text-textSecondary">데이터 없음</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={trend} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} tickFormatter={v => v.slice(5)} />
                <YAxis tick={{ fontSize: 11 }} width={40} />
                <Tooltip
                  formatter={(v: number) => [v.toLocaleString(), '건']}
                  labelFormatter={l => `${l} 기준`}
                  contentStyle={{ borderRadius: '12px', border: '1px solid #E5E7EB', fontSize: '12px' }}
                />
                <Bar dataKey="count" fill="#22C55E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>

      {/* 요약 통계 테이블 */}
      {summary && (
        <div className="bg-surface rounded-2xl shadow-card p-5">
          <h2 className="font-semibold text-textPrimary mb-4">핵심 지표 요약</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: '전체 매물',        value: (summary.total_count.auction + summary.total_count.onbid + summary.total_count.naver).toLocaleString() },
              { label: '평균 낙찰가율',    value: summary.avg_bid_ratio ? `${summary.avg_bid_ratio}%` : '-' },
              { label: '이번 주 경매 예정', value: summary.upcoming_auctions.toLocaleString() },
              { label: '오늘 신규',        value: summary.new_today.toLocaleString() },
            ].map(({ label, value }) => (
              <div key={label} className="text-center p-4 bg-background rounded-xl">
                <p className="text-xs text-textSecondary mb-1">{label}</p>
                <p className="text-xl font-bold text-textPrimary">{value}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
