import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import api, { getSessionId } from '../utils/api'

interface WatchlistItem {
  id:         string
  session_id: string
  created_at: string
  property:   import('../types/property').Property
}

export function useWatchlist() {
  return useQuery<WatchlistItem[]>({
    queryKey: ['watchlist'],
    queryFn:  () => api.get('/api/watchlist').then(r => r.data),
    staleTime: 2 * 60 * 1000,
  })
}

export function useAddWatchlist() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (property_id: string) =>
      api.post('/api/watchlist', { property_id, session_id: getSessionId() }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['watchlist'] }),
  })
}

export function useRemoveWatchlist() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (property_id: string) => api.delete(`/api/watchlist/${property_id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['watchlist'] }),
  })
}

export function useIsWatchlisted(propertyId: string) {
  const { data } = useWatchlist()
  return data?.some(w => w.property.id === propertyId) ?? false
}
