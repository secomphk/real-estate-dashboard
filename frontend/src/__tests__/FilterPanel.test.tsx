import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import { FilterPanel } from '../components/FilterPanel'
import { useFilterStore } from '../store/filterStore'
import { useUIStore } from '../store/uiStore'

vi.mock('../hooks/useRegions', () => ({
  useRegions: () => ({
    data: [
      { sido: '서울', sigungu_list: ['강남구', '마포구'] },
      { sido: '경기', sigungu_list: ['수원시', '성남시'] },
    ],
  }),
}))

function Wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient()
  return React.createElement(QueryClientProvider, { client: qc }, children)
}

describe('FilterPanel', () => {
  beforeEach(() => {
    useFilterStore.getState().resetFilter()
    useUIStore.setState({ filterOpen: true })
  })

  it('필터 패널이 렌더링된다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    expect(screen.getByText('필터')).toBeInTheDocument()
  })

  it('소스 토글 버튼이 3개 있다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    expect(screen.getByText('경매')).toBeInTheDocument()
    expect(screen.getByText('공매')).toBeInTheDocument()
    expect(screen.getByText('네이버')).toBeInTheDocument()
  })

  it('경매 버튼 클릭 시 source 필터가 변경된다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    const auctionBtn = screen.getByText('경매')
    fireEvent.click(auctionBtn)
    expect(useFilterStore.getState().filter.source).toBe('auction')
  })

  it('같은 소스 버튼 재클릭 시 필터 해제된다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    const auctionBtn = screen.getByText('경매')
    fireEvent.click(auctionBtn)
    fireEvent.click(auctionBtn)
    expect(useFilterStore.getState().filter.source).toBeUndefined()
  })

  it('초기화 버튼 클릭 시 필터가 리셋된다', () => {
    useFilterStore.getState().setFilter({ source: 'auction', sido: '서울' })
    render(<FilterPanel />, { wrapper: Wrapper })
    fireEvent.click(screen.getByText('초기화'))
    const { filter } = useFilterStore.getState()
    expect(filter.source).toBeUndefined()
    expect(filter.sido).toBeUndefined()
  })

  it('물건종류 버튼이 6개 있다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    const types = ['아파트', '빌라', '단독주택', '상가', '토지', '오피스텔']
    types.forEach(t => expect(screen.getByText(t)).toBeInTheDocument())
  })

  it('시도 선택 시 시군구 드롭다운이 나타난다', () => {
    render(<FilterPanel />, { wrapper: Wrapper })
    const sidoSelect = screen.getByDisplayValue('시도 전체')
    fireEvent.change(sidoSelect, { target: { value: '서울' } })
    expect(screen.getByDisplayValue('시군구 전체')).toBeInTheDocument()
  })

  it('활성 필터가 있으면 카운트 배지를 표시한다', () => {
    useFilterStore.getState().setFilter({ source: 'auction', sido: '서울' })
    render(<FilterPanel />, { wrapper: Wrapper })
    expect(screen.getByText('2')).toBeInTheDocument()
  })
})
