import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { FilterPanel } from '../FilterPanel'
import { useUIStore } from '../../store/uiStore'

export function AppLayout() {
  const filterOpen = useUIStore(s => s.filterOpen)

  return (
    <div className="flex min-h-screen bg-background font-sans">
      <Sidebar />

      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <main className="flex-1 p-4 lg:p-6 animate-fade-in">
          <Outlet />
        </main>
      </div>

      {/* 필터 패널 오버레이 */}
      {filterOpen && (
        <>
          <div
            className="fixed inset-0 z-30 bg-black/20 backdrop-blur-sm"
            onClick={() => useUIStore.getState().toggleFilter()}
          />
          <FilterPanel />
        </>
      )}
    </div>
  )
}
