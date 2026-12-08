// API 合約的前端型別。來源：docs/api-contract.md（草稿 v0.2）
// 改這裡之前，先改合約文件並取得全組同意。欄位一律 snake_case，與後端相同。

export type TopicId = 'housing' | 'parenting' | 'elderly' | 'work'

export interface Topic {
  id: TopicId
  name: string
  description: string
}

/** 清單類回應一律包成 { items }，之後加分頁欄位不用改形狀 */
export interface ListResponse<T> {
  items: T[]
}

/** FastAPI 預設錯誤格式：一般錯誤是字串，422 時是欄位錯誤陣列 */
export interface ApiError {
  detail: string | ValidationErrorItem[]
}

export interface ValidationErrorItem {
  loc: (string | number)[]
  msg: string
  type: string
}

// ---------- A. POST /api/chat ----------

export type ChatRole = 'user' | 'assistant'

/** 試用比較用：baseline = 無 RAG，rag = 先檢索再回答（省略時預設 rag） */
export type ChatMode = 'baseline' | 'rag'

export interface ChatTurn {
  role: ChatRole
  content: string
}

export interface ChatRequest {
  /** 去掉前後空白後 1～2000 字 */
  message: string
  /** 最多最近 10 則；後端不儲存對話 */
  history?: ChatTurn[]
  topic_id?: TopicId
  mode?: ChatMode
}

export interface ChatSource {
  welfare_id: number
  title: string
  source_url: string
  snippet: string
}

export interface ChatResponse {
  reply: string
  /** 最多 3 筆，查不到時為空陣列 */
  sources: ChatSource[]
  matched_topics: TopicId[]
}

// ---------- B. GET /api/topics ----------

export type TopicsResponse = ListResponse<Topic>

// ---------- C. GET /api/topics/{topic_id}/welfares ----------

export interface WelfareSummary {
  id: number
  title: string
  summary: string
  agency: string
  /** "全國" 或縣市名稱 */
  region: string
  source_url: string
  /** ISO 日期，例如 "2026-12-01" */
  last_verified: string
}

export interface TopicWelfaresResponse extends ListResponse<WelfareSummary> {
  topic: Topic
}

// ---------- D. POST /api/auth/google ----------

export interface GoogleLoginRequest {
  /** Google Identity Services 回傳的 credential */
  id_token: string
}

export interface AuthUser {
  id: number
  email: string
  name: string
  picture_url: string | null
}

export interface GoogleLoginResponse {
  access_token: string
  token_type: 'bearer'
  /** 幾秒後過期 */
  expires_in: number
  user: AuthUser
}
