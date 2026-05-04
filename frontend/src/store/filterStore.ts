import { create } from 'zustand'
import type { PropertyFilter, PropertyType, SortKey, TradeType } from '../types/property'

const DEFAULT_FILTER: PropertyFilter = {
  sort: 'date_desc',
  page: 1,
  size: 20,
}

interface FilterStore {
  filter:    PropertyFilter
  setFilter: (patch: Partial<PropertyFilter>) => void
  resetFilter: () => void
  setPage:   (page: number) => void
  activeCount: () => number
}

export const useFilterStore = create<FilterStore>((set, get) => ({
  filter: DEFAULT_FILTER,

  setFilter: patch =>
    set(s => ({ filter: { ...s.filter, ...patch, page: patch.page ?? 1 } })),

  resetFilter: () => set({ filter: DEFAULT_FILTER }),

  setPage: page => set(s => ({ filter: { ...s.filter, page } })),

  activeCount: () => {
    const f = get().filter
    return [
      f.source, f.sido, f.sigungu, f.property_type, f.trade_type,
      f.price_min, f.price_max, f.area_min, f.area_max,
      f.bid_date_from, f.bid_date_to,
    ].filter(v => v !== undefined && v !== null && v !== '').length
  },
}))
