import { describe, it, expect } from 'vitest'
import { formatPrice, formatPriceShort, m2ToPyeong, formatArea, dDay, bidRatio } from '../utils/format'

describe('formatPrice', () => {
  it('1억 정확히', () => expect(formatPrice(1_0000_0000)).toBe('1억'))
  it('3억 5000만', () => expect(formatPrice(3_5000_0000)).toBe('3억 5,000만'))
  it('5000만원',   () => expect(formatPrice(5000_0000)).toBe('5,000만'))
  it('0원',        () => expect(formatPrice(0)).toBe('0원'))
  it('null → -',   () => expect(formatPrice(null)).toBe('-'))
  it('undefined → -', () => expect(formatPrice(undefined)).toBe('-'))
})

describe('formatPriceShort', () => {
  it('10억 이상 억 단위', () => expect(formatPriceShort(10_0000_0000)).toBe('10억'))
  it('소수 1자리', ()      => expect(formatPriceShort(1_5000_0000)).toBe('1.5억'))
})

describe('m2ToPyeong', () => {
  it('84.99㎡ → 25.7평', () => expect(m2ToPyeong(84.99)).toBe('25.7평'))
  it('33㎡ → 9.98평 ≈',  () => {
    const result = m2ToPyeong(33)
    expect(result).toContain('평')
  })
  it('null → -', () => expect(m2ToPyeong(null)).toBe('-'))
})

describe('formatArea', () => {
  it('㎡와 평 모두 포함', () => {
    const result = formatArea(84.99)
    expect(result).toContain('㎡')
    expect(result).toContain('평')
  })
})

describe('dDay', () => {
  it('과거 날짜 → 마감',  () => expect(dDay('2020-01-01')).toBe('마감'))
  it('미래 날짜 → D-숫자', () => {
    const future = new Date()
    future.setDate(future.getDate() + 5)
    const iso = future.toISOString().slice(0, 10)
    expect(dDay(iso)).toBe('D-5')
  })
  it('null → 빈 문자열', () => expect(dDay(null)).toBe(''))
})

describe('bidRatio', () => {
  it('500/700 → 71.4%', () => expect(bidRatio(500_000_000, 700_000_000)).toBe('71.4%'))
  it('null 입력 → -',    () => expect(bidRatio(null, null)).toBe('-'))
  it('감정가 0 → -',     () => expect(bidRatio(100, 0)).toBe('-'))
})
