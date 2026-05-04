import { NavLink } from 'react-router-dom'

const NAV = [
  { to: '/',          icon: '⊞', label: '대시보드' },
  { to: '/analytics', icon: '📈', label: '시세 분석' },
  { to: '/watchlist', icon: '♡', label: '관심 매물' },
]

export function Sidebar() {
  return (
    <aside className="hidden lg:flex flex-col w-56 shrink-0 bg-surface border-r border-border h-screen sticky top-0">
      {/* 로고 */}
      <div className="px-5 py-5 border-b border-border">
        <span className="text-primary font-bold text-lg tracking-tight">🏢 부동산 대시</span>
      </div>

      {/* 네비게이션 */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV.map(({ to, icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-light text-primary'
                  : 'text-textSecondary hover:bg-gray-50 hover:text-textPrimary'
              }`
            }
          >
            <span className="text-base">{icon}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      {/* 하단 */}
      <div className="px-5 py-4 border-t border-border text-xs text-textSecondary">
        서울·경기 부동산 통합 대시보드
      </div>
    </aside>
  )
}
