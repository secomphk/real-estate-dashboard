import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { PropertyCard } from '../components/PropertyCard'
import type { Property } from '../types/property'

// 훅 모킹
vi.mock('../hooks/useWatchlist', () => ({
  useIsWatchlisted: () => false,
  useAddWatchlist:  () => ({ mutate: vi.fn() }),
  useRemoveWatchlist: () => ({ mutate: vi.fn() }),
}))

const mockProperty: Property = {
  id:            'test-id-1',
  source:        'auction',
  source_id:     'SRC-001',
  property_type: '아파트',
  trade_type:    '경매',
  address:       '서울특별시 강남구 테헤란로 123',
  sido:          '서울',
  sigungu:       '강남구',
  lat:           37.5012,
  lng:           127.0396,
  area_m2:       84.99,
  floor:         5,
  total_floor:   20,
  price:         500_000_0000,
  appraisal:     700_000_0000,
  bid_count:     2,
  bid_date:      '2026-05-20',
  images:        [],
  detail_url:    'https://example.com',
  created_at:    '2026-05-01T00:00:00Z',
  updated_at:    '2026-05-01T00:00:00Z',
}

function Wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return (
    <QueryClientProvider client={qc}>
      <MemoryRouter>{children}</MemoryRouter>
    </QueryClientProvider>
  )
}

describe('PropertyCard', () => {
  it('소스 배지를 표시한다', () => {
    render(<PropertyCard property={mockProperty} />, { wrapper: Wrapper })
    expect(screen.getByText('경매')).toBeInTheDocument()
  })

  it('시군구를 표시한다', () => {
    render(<PropertyCard property={mockProperty} />, { wrapper: Wrapper })
    expect(screen.getByText('강남구')).toBeInTheDocument()
  })

  it('가격을 억/만원 단위로 포맷한다', () => {
    render(<PropertyCard property={mockProperty} />, { wrapper: Wrapper })
    // 500,000만 → 5억
    expect(screen.getByText(/5억/)).toBeInTheDocument()
  })

  it('면적을 ㎡와 평으로 함께 표시한다', () => {
    render(<PropertyCard property={mockProperty} />, { wrapper: Wrapper })
    expect(screen.getByText(/84.99㎡/)).toBeInTheDocument()
    expect(screen.getByText(/25\.7평/)).toBeInTheDocument()
  })

  it('경매 전용 정보 (감정가·유찰횟수)를 표시한다', () => {
    render(<PropertyCard property={mockProperty} />, { wrapper: Wrapper })
    expect(screen.getByText('감정가')).toBeInTheDocument()
    expect(screen.getByText(/2회/)).toBeInTheDocument()
  })

  it('D-day 배지를 표시한다 (bid_date 미래인 경우)', () => {
    const futureProp: Property = { ...mockProperty, bid_date: '2099-12-31' }
    render(<PropertyCard property={futureProp} />, { wrapper: Wrapper })
    expect(screen.getByText(/D-/)).toBeInTheDocument()
  })

  it('마감된 경매는 "마감" 배지를 표시한다', () => {
    const pastProp: Property = { ...mockProperty, bid_date: '2020-01-01' }
    render(<PropertyCard property={pastProp} />, { wrapper: Wrapper })
    expect(screen.getByText('마감')).toBeInTheDocument()
  })

  it('네이버 매물은 경매 전용 섹션을 렌더링하지 않는다', () => {
    const naverProp: Property = {
      ...mockProperty,
      source:     'naver',
      trade_type: '매매',
      bid_date:   null,
      appraisal:  null,
    }
    render(<PropertyCard property={naverProp} />, { wrapper: Wrapper })
    expect(screen.queryByText('감정가')).not.toBeInTheDocument()
  })

  it('테이블 뷰에서도 소스 배지를 표시한다', () => {
    render(
      <Wrapper><table><tbody><PropertyCard property={mockProperty} view="table" /></tbody></table></Wrapper>
    )
    expect(screen.getByText('경매')).toBeInTheDocument()
  })
})
