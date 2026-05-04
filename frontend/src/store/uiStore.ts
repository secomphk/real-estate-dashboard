import { create } from 'zustand'

type ViewMode = 'card' | 'table'

interface UIStore {
  viewMode:      ViewMode
  filterOpen:    boolean
  mobileTab:     'map' | 'list'
  setViewMode:   (m: ViewMode) => void
  toggleFilter:  () => void
  setMobileTab:  (t: 'map' | 'list') => void
}

export const useUIStore = create<UIStore>(set => ({
  viewMode:    'card',
  filterOpen:  false,
  mobileTab:   'list',
  setViewMode:  m  => set({ viewMode: m }),
  toggleFilter: () => set(s => ({ filterOpen: !s.filterOpen })),
  setMobileTab: t  => set({ mobileTab: t }),
}))
