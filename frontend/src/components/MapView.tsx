import { useEffect, useRef, useState, useCallback } from 'react'
import type { MapPin, Source } from '../types/property'
import { formatPrice } from '../utils/format'

// 카카오맵 전역 타입 선언
declare global {
  interface Window { kakao: any }
}

const SOURCE_COLOR: Record<Source, string> = {
  auction: '#EF4444',
  onbid:   '#F97316',
  naver:   '#22C55E',
}

interface Props {
  pins:     MapPin[]
  onBboxChange?: (bbox: { lat_min: number; lat_max: number; lng_min: number; lng_max: number }) => void
  onPinClick?:   (pin: MapPin) => void
  centerPin?:    { lat: number; lng: number }
  height?:       string
}

export function MapView({ pins, onBboxChange, onPinClick, centerPin, height = '100%' }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef       = useRef<any>(null)
  const clustererRef = useRef<any>(null)
  const overlayRef   = useRef<any>(null)
  const [ready, setReady] = useState(false)

  // 지도 초기화
  useEffect(() => {
    if (!containerRef.current || !window.kakao?.maps) return

    window.kakao.maps.load(() => {
      const map = new window.kakao.maps.Map(containerRef.current, {
        center: new window.kakao.maps.LatLng(37.5665, 126.978),
        level: 8,
      })

      const clusterer = new window.kakao.maps.MarkerClusterer({
        map,
        averageCenter: true,
        minLevel: 7,
        disableClickZoom: false,
        styles: [{
          width: '44px', height: '44px',
          background: 'rgba(37,99,235,.85)',
          borderRadius: '50%',
          color: '#fff',
          textAlign: 'center',
          lineHeight: '44px',
          fontSize: '13px',
          fontWeight: '700',
        }],
      })

      mapRef.current       = map
      clustererRef.current = clusterer
      setReady(true)

      // bbox 변경 감지
      if (onBboxChange) {
        window.kakao.maps.event.addListener(map, 'idle', () => {
          const bounds = map.getBounds()
          onBboxChange({
            lat_min: bounds.getSouthWest().getLat(),
            lat_max: bounds.getNorthEast().getLat(),
            lng_min: bounds.getSouthWest().getLng(),
            lng_max: bounds.getNorthEast().getLng(),
          })
        })
      }
    })
  }, [])

  // 중심 이동 (상세 페이지용)
  useEffect(() => {
    if (!ready || !centerPin || !mapRef.current) return
    mapRef.current.setCenter(new window.kakao.maps.LatLng(centerPin.lat, centerPin.lng))
    mapRef.current.setLevel(4)
  }, [ready, centerPin])

  // 마커 렌더링
  useEffect(() => {
    if (!ready || !mapRef.current || !clustererRef.current) return

    clustererRef.current.clear()
    if (overlayRef.current) { overlayRef.current.setMap(null); overlayRef.current = null }

    const markers = pins
      .filter(p => p.lat && p.lng)
      .map(pin => {
        const color  = SOURCE_COLOR[pin.source]
        const marker = new window.kakao.maps.Marker({
          position: new window.kakao.maps.LatLng(pin.lat!, pin.lng!),
          image: new window.kakao.maps.MarkerImage(
            `data:image/svg+xml;utf8,${encodeURIComponent(
              `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="32" viewBox="0 0 24 32">
                <path d="M12 0C5.37 0 0 5.37 0 12c0 8.25 12 20 12 20S24 20.25 24 12C24 5.37 18.63 0 12 0z" fill="${color}"/>
                <circle cx="12" cy="12" r="5" fill="white"/>
              </svg>`
            )}`,
            new window.kakao.maps.Size(24, 32),
          ),
        })

        window.kakao.maps.event.addListener(marker, 'click', () => {
          if (overlayRef.current) overlayRef.current.setMap(null)

          const content = `
            <div style="background:#fff;border-radius:12px;padding:12px 14px;box-shadow:0 4px 16px rgba(0,0,0,.12);min-width:160px;font-family:Pretendard,sans-serif">
              <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px">
                <span style="background:${color};color:#fff;font-size:11px;font-weight:700;padding:2px 7px;border-radius:99px">${
                  pin.source === 'auction' ? '경매' : pin.source === 'onbid' ? '공매' : '네이버'
                }</span>
                <span style="font-size:11px;color:#6B7280">${pin.property_type}</span>
              </div>
              <div style="font-size:15px;font-weight:700;color:#111827">${formatPrice(pin.price)}</div>
              <div style="font-size:11px;color:#6B7280;margin-top:2px">${pin.sigungu}</div>
            </div>`

          overlayRef.current = new window.kakao.maps.CustomOverlay({
            content,
            position: marker.getPosition(),
            yAnchor: 1.4,
          })
          overlayRef.current.setMap(mapRef.current)
          onPinClick?.(pin)
        })

        return marker
      })

    clustererRef.current.addMarkers(markers)

    // 지도 클릭 시 오버레이 닫기
    window.kakao.maps.event.addListener(mapRef.current, 'click', () => {
      if (overlayRef.current) { overlayRef.current.setMap(null); overlayRef.current = null }
    })
  }, [ready, pins])

  return (
    <div className="relative w-full rounded-2xl overflow-hidden" style={{ height }}>
      <div ref={containerRef} className="w-full h-full" />

      {!window.kakao?.maps && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-100 text-sm text-textSecondary">
          카카오맵 API 키를 설정해 주세요.<br />
          <code className="text-xs bg-gray-200 px-1 rounded ml-1">VITE_KAKAO_MAP_KEY</code>
        </div>
      )}

      {/* 범례 */}
      <div className="absolute bottom-4 right-4 bg-white/90 backdrop-blur-sm rounded-xl px-3 py-2 shadow-card text-xs space-y-1">
        {(['auction', 'onbid', 'naver'] as Source[]).map(s => (
          <div key={s} className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full inline-block" style={{ background: SOURCE_COLOR[s] }} />
            <span className="text-textSecondary">
              {s === 'auction' ? '경매' : s === 'onbid' ? '공매' : '네이버'}
            </span>
          </div>
        ))}
      </div>

      {/* 핀 카운트 */}
      {pins.length > 0 && (
        <div className="absolute top-3 left-3 bg-white/90 backdrop-blur-sm rounded-xl px-3 py-1.5 shadow-card text-xs text-textSecondary">
          {pins.length.toLocaleString()}개 매물
        </div>
      )}
    </div>
  )
}
