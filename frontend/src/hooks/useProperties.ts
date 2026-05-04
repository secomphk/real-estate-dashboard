import { useQuery } from '@tanstack/react-query'
import api from '../utils/api'
import type { MapPin, PropertyDetail, PropertyFilter, PropertyListResponse } from '../types/property'

function buildParams(f: PropertyFilter) {
  const p: Record<string, string> = { sort: f.sort, page: String(f.page), size: String(f.size) }
  const add = (k: string, v: unknown) => { if (v !== undefined && v !== null && v !== '') p[k] = String(v) }
  add('source',        f.source)
  add('sido',          f.sido)
  add('sigungu',       f.sigungu)
  add('property_type', f.property_type)
  add('trade_type',    f.trade_type)
  add('price_min',     f.price_min)
  add('price_max',     f.price_max)
  add('area_min',      f.area_min)
  add('area_max',      f.area_max)
  add('bid_date_from', f.bid_date_from)
  add('bid_date_to',   f.bid_date_to)
  add('lat_min',       f.lat_min)
  add('lat_max',       f.lat_max)
  add('lng_min',       f.lng_min)
  add('lng_max',       f.lng_max)
  return p
}

export function useProperties(filter: PropertyFilter) {
  return useQuery<PropertyListResponse>({
    queryKey: ['properties', filter],
    queryFn:  () => api.get('/api/properties', { params: buildParams(filter) }).then(r => r.data),
    staleTime: 5 * 60 * 1000,
    placeholderData: prev => prev,
  })
}

export function usePropertyDetail(id: string | undefined) {
  return useQuery<PropertyDetail>({
    queryKey: ['property', id],
    queryFn:  () => api.get(`/api/properties/${id}`).then(r => r.data),
    enabled:  !!id,
    staleTime: 5 * 60 * 1000,
  })
}

export function useMapPins(filter: Omit<PropertyFilter, 'page' | 'size'> & { lat_min?: number; lat_max?: number; lng_min?: number; lng_max?: number }) {
  return useQuery<MapPin[]>({
    queryKey: ['map-pins', filter],
    queryFn:  () => api.get('/api/properties/map', { params: buildParams({ ...filter, page: 1, size: 20 }) }).then(r => r.data),
    staleTime: 3 * 60 * 1000,
  })
}
