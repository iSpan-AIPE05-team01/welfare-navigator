// 呼叫後端的共用工具：網址從 VITE_API_BASE_URL 讀取，各種失敗都轉成給使用者看的白話訊息。
import type { ApiError } from '../types/api'

export class ApiRequestError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message)
  }
}

export async function postJson<T>(path: string, body: unknown, timeoutMs = 30_000): Promise<T> {
  const base = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '')
  if (!base) throw new ApiRequestError('前端尚未設定 VITE_API_BASE_URL，請檢查 frontend/.env.local')

  let response: Response
  try {
    response = await fetch(`${base}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(timeoutMs),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw new ApiRequestError('等待太久沒有回應，請稍後再試')
    }
    throw new ApiRequestError('連不上後端服務，請確認 FastAPI 已經啟動')
  }

  if (!response.ok) {
    let detail = `請求失敗（狀態碼 ${response.status}）`
    try {
      const data = (await response.json()) as ApiError
      if (typeof data.detail === 'string') detail = data.detail
    } catch {
      // 回應不是 JSON 時沿用預設訊息
    }
    throw new ApiRequestError(detail, response.status)
  }

  return (await response.json()) as T
}
