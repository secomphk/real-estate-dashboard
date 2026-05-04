import { useQuery } from '@tanstack/react-query'
import api from '../utils/api'
import type { BidRatioItem, PriceTrendItem, SummaryStats } from '../types/property'

export function useSummary() {
  return useQuery<SummaryStats>({
    queryKey: ['stats-summary'],
    queryFn:  () => api.get('/api/stats/summary').then(r => r.data),
    staleTime: 10 * 60 * 1000,
    refetchInterval: 15 * 60 * 1000,
  })
}

export function usePriceTrend(params: { sido?: string; sigungu?: string; property_type?: string; months?: number }) {
  return useQuery<PriceTrendItem[]>({
    queryKey: ['price-trend', params],
    queryFn:  () => api.get('/api/stats/price-trend', { params }).then(r => r.data),
    staleTime: 15 * 60 * 1000,
  })
}

export function useBidRatio() {
  return useQuery<BidRatioItem[]>({
    queryKey: ['bid-ratio'],
    queryFn:  () => api.get('/api/stats/bid-ratio').then(r => r.data),
    staleTime: 15 * 60 * 1000,
  })
}
