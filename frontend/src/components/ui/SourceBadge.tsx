import type { Source } from '../../types/property'

const CONFIG: Record<Source, { label: string; cls: string }> = {
  auction: { label: '경매', cls: 'bg-auction-light text-auction-DEFAULT' },
  onbid:   { label: '공매', cls: 'bg-onbid-light  text-onbid-DEFAULT' },
  naver:   { label: '네이버', cls: 'bg-naver-light  text-naver-DEFAULT' },
}

export function SourceBadge({ source }: { source: Source }) {
  const { label, cls } = CONFIG[source]
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold ${cls}`}>
      {label}
    </span>
  )
}
