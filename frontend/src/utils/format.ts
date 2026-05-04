/** 원 단위 숫자 → 억/만원 표기 (예: 350000000 → "3억 5,000만") */
export function formatPrice(won: number | null | undefined): string {
  if (won == null) return '-'
  const eok  = Math.floor(won / 1_0000_0000)
  const man  = Math.floor((won % 1_0000_0000) / 10_000)
  const parts: string[] = []
  if (eok > 0) parts.push(`${eok.toLocaleString()}억`)
  if (man > 0) parts.push(`${man.toLocaleString()}만`)
  return parts.length ? parts.join(' ') : '0원'
}

/** 원 단위 → "X억" 짧게 (카드 헤더용) */
export function formatPriceShort(won: number | null | undefined): string {
  if (won == null) return '-'
  if (won >= 1_0000_0000) {
    const eok = won / 1_0000_0000
    return eok % 1 === 0 ? `${eok}억` : `${eok.toFixed(1)}억`
  }
  if (won >= 10_000) return `${Math.floor(won / 10_000).toLocaleString()}만`
  return `${won.toLocaleString()}원`
}

/** m² → 평 (×0.3025, 소수점 1자리) */
export function m2ToPyeong(m2: number | null | undefined): string {
  if (m2 == null) return '-'
  return `${(m2 * 0.3025).toFixed(1)}평`
}

/** m² 표시: "84.99m² (25.7평)" */
export function formatArea(m2: number | null | undefined): string {
  if (m2 == null) return '-'
  return `${m2.toFixed(2)}㎡ (${m2ToPyeong(m2)})`
}

/** 날짜 문자열 → "YYYY.MM.DD" */
export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '-'
  return iso.slice(0, 10).replace(/-/g, '.')
}

/** 매각기일까지 D-day */
export function dDay(bidDate: string | null | undefined): string {
  if (!bidDate) return ''
  const diff = Math.ceil(
    (new Date(bidDate).setHours(0,0,0,0) - new Date().setHours(0,0,0,0)) / 86_400_000
  )
  if (diff < 0)  return '마감'
  if (diff === 0) return 'D-day'
  return `D-${diff}`
}

/** 낙찰가율: price / appraisal × 100 (%) */
export function bidRatio(price: number | null, appraisal: number | null): string {
  if (!price || !appraisal || appraisal === 0) return '-'
  return `${((price / appraisal) * 100).toFixed(1)}%`
}

/** 층 표시: "3/15층" */
export function formatFloor(floor: number | null, total: number | null): string {
  if (!floor) return '-'
  return total ? `${floor}/${total}층` : `${floor}층`
}
