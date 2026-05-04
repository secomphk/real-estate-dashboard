import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AppLayout } from './components/Layout/AppLayout'

// 코드 스플리팅 — 각 페이지 청크 분리
const Dashboard      = lazy(() => import('./pages/Dashboard').then(m => ({ default: m.Dashboard })))
const PropertyDetail = lazy(() => import('./pages/PropertyDetail').then(m => ({ default: m.PropertyDetail })))
const Analytics      = lazy(() => import('./pages/Analytics').then(m => ({ default: m.Analytics })))
const Watchlist      = lazy(() => import('./pages/Watchlist').then(m => ({ default: m.Watchlist })))

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
    },
  },
})

function PageLoader() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route index element={
              <Suspense fallback={<PageLoader />}><Dashboard /></Suspense>
            } />
            <Route path="analytics" element={
              <Suspense fallback={<PageLoader />}><Analytics /></Suspense>
            } />
            <Route path="watchlist" element={
              <Suspense fallback={<PageLoader />}><Watchlist /></Suspense>
            } />
            <Route path="property/:id" element={
              <Suspense fallback={<PageLoader />}><PropertyDetail /></Suspense>
            } />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
