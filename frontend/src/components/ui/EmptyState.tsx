interface Props {
  title?:    string
  message?:  string
  icon?:     string
  action?:   { label: string; onClick: () => void }
}

export function EmptyState({ title = '결과 없음', message = '조건에 맞는 매물이 없습니다.', icon = '🏠', action }: Props) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center animate-fade-in">
      <span className="text-5xl mb-4">{icon}</span>
      <h3 className="text-base font-semibold text-textPrimary mb-1">{title}</h3>
      <p className="text-sm text-textSecondary mb-5 max-w-xs">{message}</p>
      {action && (
        <button
          onClick={action.onClick}
          className="px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors"
        >
          {action.label}
        </button>
      )}
    </div>
  )
}
