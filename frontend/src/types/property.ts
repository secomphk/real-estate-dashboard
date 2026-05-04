export type Source       = 'auction' | 'onbid' | 'naver'
export type PropertyType = '아파트' | '빌라' | '단독주택' | '상가' | '토지' | '오피스텔'
export type TradeType    = '매매' | '전세' | '월세' | '경매' | '공매'
export type Sido         = '서울' | '경기'
export type SortKey      = 'price_asc' | 'price_desc' | 'date_desc' | 'bid_count_desc'

export interface Property {
  id:            string
  source:        Source
  source_id:     string
  property_type: PropertyType
  trade_type:    TradeType
  address:       string
  sido:          Sido
  sigungu:       string
  lat:           number | null
  lng:           number | null
  area_m2:       number | null
  floor:         number | null
  total_floor:   number | null
  price:         number | null
  appraisal:     number | null
  bid_count:     number
  bid_date:      string | null
  images:        string[]
  detail_url:    string | null
  created_at:    string
  updated_at:    string
}

export interface PropertyDetail extends Property {
  raw_data: Record<string, unknown>
}

export interface PropertyListResponse {
  total: number
  page:  number
  size:  number
  items: Property[]
}

export interface MapPin {
  id:            string
  lat:           number
  lng:           number
  source:        Source
  price:         number | null
  property_type: PropertyType
  trade_type:    TradeType
  sigungu:       string
}

export interface PropertyFilter {
  source?:        string
  sido?:          string
  sigungu?:       string
  property_type?: PropertyType
  trade_type?:    TradeType
  price_min?:     number
  price_max?:     number
  area_min?:      number
  area_max?:      number
  bid_date_from?: string
  bid_date_to?:   string
  sort:           SortKey
  page:           number
  size:           number
  lat_min?:       number
  lat_max?:       number
  lng_min?:       number
  lng_max?:       number
}

export interface SummaryStats {
  total_count: { auction: number; onbid: number; naver: number }
  avg_bid_ratio:      number | null
  upcoming_auctions:  number
  new_today:          number
  last_updated:       string | null
}

export interface PriceTrendItem { month: string; avg_price: number; count: number }
export interface BidRatioItem   { range: string; count: number }
export interface RegionTree     { sido: string; sigungu_list: string[] }
