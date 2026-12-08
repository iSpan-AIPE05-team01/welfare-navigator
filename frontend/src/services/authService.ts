// API D：Google 登入。前端只負責拿到 Google 的 ID Token 並交給後端；驗證與寫入資料庫都在後端。
import type { GoogleLoginRequest, GoogleLoginResponse } from '../types/api'
import { postJson } from './http'

const GIS_SCRIPT_URL = 'https://accounts.google.com/gsi/client'

/** 載入 Google Identity Services；已載入就直接回傳 */
export function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve()
  return new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = GIS_SCRIPT_URL
    script.async = true
    script.onload = () => resolve()
    script.onerror = () => reject(new Error('Google 登入元件載入失敗，請檢查網路'))
    document.head.appendChild(script)
  })
}

export function loginWithGoogle(idToken: string): Promise<GoogleLoginResponse> {
  const body: GoogleLoginRequest = { id_token: idToken }
  return postJson<GoogleLoginResponse>('/api/auth/google', body)
}
