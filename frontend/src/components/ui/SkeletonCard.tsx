export function SkeletonCard() {
  return (
    <div className="bg-surface rounded-2xl shadow-card p-4 animate-pulse">
      <div className="w-full h-40 bg-gray-200 rounded-xl mb-3" />
      <div className="flex gap-2 mb-2">
        <div className="h-5 w-14 bg-gray-200 rounded-full" />
        <div className="h-5 w-10 bg-gray-200 rounded-full" />
      </div>
      <div className="h-5 w-3/4 bg-gray-200 rounded mb-1" />
      <div className="h-4 w-1/2 bg-gray-200 rounded mb-3" />
      <div className="h-7 w-2/3 bg-gray-200 rounded mb-2" />
      <div className="flex gap-4">
        <div className="h-4 w-16 bg-gray-200 rounded" />
        <div className="h-4 w-12 bg-gray-200 rounded" />
      </div>
    </div>
  )
}

export function SkeletonRow() {
  return (
    <div className="flex items-center gap-4 px-4 py-3 border-b border-border animate-pulse">
      <div className="h-4 w-16 bg-gray-200 rounded" />
      <div className="h-4 flex-1 bg-gray-200 rounded" />
      <div className="h-4 w-24 bg-gray-200 rounded" />
      <div className="h-4 w-20 bg-gray-200 rounded" />
      <div className="h-4 w-16 bg-gray-200 rounded" />
    </div>
  )
}

export function SkeletonKPI() {
  return (
    <div className="bg-surface rounded-2xl shadow-card p-5 animate-pulse">
      <div className="h-4 w-24 bg-gray-200 rounded mb-3" />
      <div className="h-8 w-32 bg-gray-200 rounded mb-1" />
      <div className="h-3 w-20 bg-gray-200 rounded" />
    </div>
  )
}
