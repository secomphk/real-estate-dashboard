import axios from 'axios'
import { v4 as uuidv4 } from 'uuid'

// 비로그인 세션 ID 유지
function getSessionId(): string {
  let sid = localStorage.getItem('re_session_id')
  if (!sid) { sid = uuidv4(); localStorage.setItem('re_session_id', sid) }
  return sid
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 15_000,
})

api.interceptors.request.use(cfg => {
  cfg.headers['X-Session-Id'] = getSessionId()
  return cfg
})

api.interceptors.response.use(
  r => r,
  err => {
    const msg = err.response?.data?.detail ?? err.message ?? '알 수 없는 오류'
    return Promise.reject(new Error(String(msg)))
  }
)

export default api
export { getSessionId }
