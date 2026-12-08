// API A：POST /api/chat。網址從 VITE_API_BASE_URL 讀取；把各種失敗轉成給使用者看的白話訊息。
import type { ApiError, ChatRequest, ChatResponse } from '../types/api'

const TIMEOUT_MS = 90_000

export class ChatApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message)
  }
}

export async function sendChat(request: ChatRequest): Promise<ChatResponse> {
  const base = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '')
  if (!base) throw new ChatApiError('前端尚未設定 VITE_API_BASE_URL，請檢查 frontend/.env.local')

  let response: Response
  try {
    response = await fetch(`${base}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw new ChatApiError('等待太久沒有回應，請稍後再試')
    }
    throw new ChatApiError('連不上後端服務，請確認 FastAPI 已經啟動')
  }

  if (!response.ok) {
    let detail = `請求失敗（狀態碼 ${response.status}）`
    try {
      const body = (await response.json()) as ApiError
      if (typeof body.detail === 'string') detail = body.detail
    } catch {
      // 回應不是 JSON 時沿用預設訊息
    }
    throw new ChatApiError(detail, response.status)
  }

  return (await response.json()) as ChatResponse
}
