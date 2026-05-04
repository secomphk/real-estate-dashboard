import { useQuery } from '@tanstack/react-query'
import api from '../utils/api'
import type { RegionTree } from '../types/property'

export function useRegions() {
  return useQuery<RegionTree[]>({
    queryKey: ['regions'],
    queryFn:  () => api.get('/api/regions').then(r => r.data),
    staleTime: 60 * 60 * 1000,
  })
}
