import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useSummary } from '../../hooks/useStats'
import { formatDate } from '../../utils/format'
import { useUIStore } from '../../store/uiStore'

export function Header() {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const { data: summary } = useSummary()
  const toggleFilter = useUIStore(s => s.toggleFilter)

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (query.trim()) navigate(`/?sigungu=${encodeURIComponent(query.trim())}`)
  }

  return (
    <header className="sticky top-0 z-20 bg-surface border-b border-border px-5 py-3 flex items-center gap-4">
      {/* 모바일 로고 */}
      <span className="lg:hidden text-primary font-bold text-base mr-1">🏢</span>

      {/* 검색창 */}
      <form onSubmit={handleSearch} className="flex-1 max-w-md">
        <div className="relative">
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-textSecondary text-sm">🔍</span>
          <input
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="시군구 검색 (예: 강남구, 수원시)"
            className="w-full pl-9 pr-4 py-2 text-sm bg-background border border-border rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition"
          />
        </div>
      </form>

      {/* 마지막 업데이트 */}
      {summary?.last_updated && (
        <span className="hidden md:block text-xs text-textSecondary whitespace-nowrap">
          최근 수집: {formatDate(summary.last_updated)}
        </span>
      )}

      {/* 필터 버튼 */}
      <button
        onClick={toggleFilter}
        className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-border text-sm text-textSecondary hover:bg-gray-50 hover:text-textPrimary transition-colors"
      >
        <span>⚙</span>
        <span className="hidden sm:inline">필터</span>
      </button>
    </header>
  )
}
