interface Props { message?: string; onRetry?: () => void }

export function ErrorState({ message = '데이터를 불러오지 못했습니다.', onRetry }: Props) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center animate-fade-in">
      <span className="text-4xl mb-4">⚠️</span>
      <p className="text-sm text-textSecondary mb-5 max-w-xs">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-4 py-2 rounded-xl border border-border text-sm font-medium text-textPrimary hover:bg-gray-50 transition-colors"
        >
          다시 시도
        </button>
      )}
    </div>
  )
}
