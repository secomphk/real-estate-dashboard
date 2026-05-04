import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import { useProperties } from '../hooks/useProperties'
import api from '../utils/api'
import type { PropertyFilter } from '../types/property'

vi.mock('../utils/api', () => ({
  default: { get: vi.fn() },
}))

const mockApi = vi.mocked(api)

const baseFilter: PropertyFilter = { sort: 'date_desc', page: 1, size: 20 }

const mockResponse = {
  total: 2, page: 1, size: 20,
  items: [
    { id: 'a', source: 'auction', property_type: '아파트', trade_type: '경매',
      address: '서울 강남구', sido: '서울', sigungu: '강남구',
      price: 500_000_0000, bid_count: 1, images: [],
      created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' },
    { id: 'b', source: 'naver', property_type: '아파트', trade_type: '매매',
      address: '서울 마포구', sido: '서울', sigungu: '마포구',
      price: 800_000_0000, bid_count: 0, images: [],
      created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' },
  ],
}

function makeWrapper() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return ({ children }: { children: React.ReactNode }) =>
    React.createElement(QueryClientProvider, { client: qc }, children)
}

describe('useProperties', () => {
  beforeEach(() => vi.clearAllMocks())

  it('성공 시 데이터를 반환한다', async () => {
    mockApi.get.mockResolvedValueOnce({ data: mockResponse })
    const { result } = renderHook(() => useProperties(baseFilter), { wrapper: makeWrapper() })
    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(result.current.data?.total).toBe(2)
    expect(result.current.data?.items).toHaveLength(2)
  })

  it('로딩 상태를 올바르게 반환한다', () => {
    mockApi.get.mockReturnValue(new Promise(() => {}))
    const { result } = renderHook(() => useProperties(baseFilter), { wrapper: makeWrapper() })
    expect(result.current.isLoading).toBe(true)
  })

  it('API 에러 시 isError=true가 된다', async () => {
    mockApi.get.mockRejectedValueOnce(new Error('network error'))
    const { result } = renderHook(() => useProperties(baseFilter), { wrapper: makeWrapper() })
    await waitFor(() => expect(result.current.isError).toBe(true))
  })

  it('필터 변경 시 새로운 쿼리가 실행된다', async () => {
    mockApi.get.mockResolvedValue({ data: mockResponse })
    const { result, rerender } = renderHook(
      ({ filter }) => useProperties(filter),
      { initialProps: { filter: baseFilter }, wrapper: makeWrapper() }
    )
    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    rerender({ filter: { ...baseFilter, sido: '서울' } })
    await waitFor(() => expect(mockApi.get).toHaveBeenCalledTimes(2))
  })
})
