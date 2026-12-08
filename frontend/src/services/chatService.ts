// API A：POST /api/chat
import type { ChatRequest, ChatResponse } from '../types/api'
import { postJson } from './http'

export function sendChat(request: ChatRequest): Promise<ChatResponse> {
  return postJson<ChatResponse>('/api/chat', request, 90_000)
}
