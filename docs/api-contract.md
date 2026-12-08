# 福利導航 API 合約（草稿 v0.2）

> 狀態：**草稿，等全組確認**。確認前請不要照這份寫正式程式；確認後改成 v1.0，之後任何修改都要先改這份文件。
>
> 前端型別：`frontend/src/types/api.ts`（前端照這份文件寫的副本）
> 後端：請用 Pydantic 寫出同樣形狀的 schema。

## 這份文件是做什麼的

前端和後端先約定好「每支 API 收什麼、回什麼」。約定好之後：

- 前端可以先用假資料（mock）照這個形狀開發，不用等後端。
- 後端照這個形狀實作，做完前端只要把 mock 換成真的呼叫。

---

## 0. 共通規則

| 項目 | 約定 |
| --- | --- |
| 網址 | 前端從 `VITE_API_BASE_URL` 讀主機位置（本機是 `http://localhost:8000`），路徑一律以 `/api` 開頭 |
| 格式 | 請求和回應都是 JSON，UTF-8 |
| 欄位命名 | **snake_case**（例：`topic_id`、`source_url`），前後端都用同一種寫法，不做轉換 |
| 日期 | ISO 8601 字串。只有日期時寫 `"2026-12-01"`，有時間時寫 `"2026-12-01T08:00:00Z"` |
| 清單 | 一律包成 `{ "items": [...] }`，以後要加分頁或總數時不用改形狀 |
| 登入 | 需要登入的 API 帶 `Authorization: Bearer <access_token>`。**目前四支 API 裡只有 D 會發 token，A、B、C 都不需要登入** |
| CORS | 後端 `.env` 的 `CORS_ORIGINS` 要包含前端網址（本機 `http://localhost:5173`，部署後再加正式網址） |

### 錯誤格式

直接用 FastAPI 預設的錯誤格式，後端不用自己另外設計：

```json
{ "detail": "找不到這個主題" }
```

送進來的資料格式不對時，FastAPI 會自動回 422，這時 `detail` 是一個陣列，說明哪個欄位錯了。

| 狀態碼 | 什麼時候 | 前端怎麼處理 |
| --- | --- | --- |
| 400 | 請求內容不合理（例：訊息只有空白） | 顯示 `detail` |
| 401 | Google 票驗證失敗、token 過期 | 請使用者重新登入 |
| 404 | 主題不存在 | 顯示「找不到這個主題」 |
| 422 | 欄位格式錯（FastAPI 自動處理） | 前端程式有 bug，記錄下來 |
| 429 | 呼叫太頻繁 | 顯示「請稍後再試」 |
| 500 | 後端自己出錯 | 顯示「系統暫時有問題」 |
| 503 | AI 服務或資料庫暫時連不上 | 顯示「服務忙碌中，請稍後再試」 |

---

## 1. 主題 id（全組共用，資料庫也要用一樣的值）

| id | 畫面顯示名稱 | 說明文字 |
| --- | --- | --- |
| `housing` | 居住與租屋 | 讓每一個家，都能安穩落腳 |
| `parenting` | 育兒與家庭 | 陪伴孩子，也支持照顧者 |
| `elderly` | 長者與照顧 | 把照顧的路，走得更安心 |
| `work` | 工作與就學 | 為下一步，找到新的可能 |

- 顯示名稱沿用目前前端畫面上的文字。
- 圖示（⌂ ♡ ☀ ↗）只跟畫面有關，由前端依 id 決定，後端不用存。
- 要新增主題，先改這張表，再改程式。

---

## 2. API 一覽

| 代號 | 方法與路徑 | 要登入嗎 | 前端哪裡會用到 |
| --- | --- | --- | --- |
| A | `POST /api/chat` | 不用 | 開始對話、快捷提問按鈕 |
| B | `GET /api/topics` | 不用 | 主題下拉選單、主題卡片 |
| C | `GET /api/topics/{topic_id}/welfares` | 不用 | 點主題卡片後的主題頁 |
| D | `POST /api/auth/google` | 不用（就是用來登入的） | Google 登入按鈕 |

建議**開發順序**：B → C → A → D（先做只讀資料的，最簡單）。

---

## A. `POST /api/chat` — 問問題，走 RAG 回答

### 請求

```json
{
  "message": "我剛搬到台北工作，租金負擔有點大，想知道有哪些協助",
  "history": [
    { "role": "user", "content": "你好" },
    { "role": "assistant", "content": "你好，最近有什麼想讓我們幫忙的事？" }
  ],
  "topic_id": "housing"
}
```

| 欄位 | 型別 | 必填 | 規則 |
| --- | --- | --- | --- |
| `message` | string | 是 | 去掉前後空白後 1～2000 字（前端輸入框上限就是 2000） |
| `history` | array | 否 | 這次之前的對話，**最多送最近 10 則**；沒有就送 `[]` 或不送 |
| `history[].role` | `"user"` \| `"assistant"` | 是 | |
| `history[].content` | string | 是 | |
| `topic_id` | 主題 id | 否 | 使用者從某個主題頁進來時才帶，讓檢索優先找這個主題 |
| `mode` | `"baseline"` \| `"rag"` | 否 | **試用比較用（v0.2 新增）**。`rag`：先檢索再回答；`baseline`：不檢索、直接讓模型回答，`sources` 固定回 `[]`。省略時為 `rag`，維持原本行為 |

> **試用版說明（v0.2）：**
> - 生成模型暫時由後端直接呼叫 OpenAI（`gpt-6-luna`），不是 OpenRouter。後端已預留切換：把 `backend/.env` 的 `LLM_PROVIDER` 改成 `openrouter` 並填好金鑰與模型即可。
> - 「有 RAG」目前只檢索 6 筆人工整理、附官方連結的示範資料（關鍵字比對），不是 pgvector 語意搜尋，也不是完整資料庫。
> - 兩種模式用同一個模型、同一段 System Prompt、同一段歷史，唯一差別是有沒有附上檢索到的資料。

**為什麼由前端送 `history`：** 首頁承諾「對話僅暫存於此頁面」。所以後端**不儲存對話**，前端每次把前面的對話一起送過來，後端用完就丟。

### 回應 200

```json
{
  "reply": "依照你的情況，可以先了解「300 億元中央擴大租金補貼」……實際資格請以主管機關公告為準。",
  "sources": [
    {
      "welfare_id": 12,
      "title": "300 億元中央擴大租金補貼",
      "source_url": "https://www.nlma.gov.tw/",
      "snippet": "申請人須年滿 18 歲，於租屋處設籍或……"
    }
  ],
  "matched_topics": ["housing"]
}
```

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `reply` | string | AI 生成的白話回答，純文字，可含換行 `\n` |
| `sources` | array | RAG 實際取用的資料，**最多 3 筆**；查不到相關資料時回 `[]` |
| `sources[].welfare_id` | integer | 對應 C 回傳的 `id` |
| `sources[].title` | string | 補助名稱 |
| `sources[].source_url` | string | 官方原始網址，前端會顯示成「查看官方說明」 |
| `sources[].snippet` | string | 被引用的那一段文字，給使用者對照 |
| `matched_topics` | 主題 id 陣列 | 這次回答跟哪些主題有關，前端用來推薦主題卡片；沒有就 `[]` |

**為什麼一定要回 `sources`：** 福利資訊答錯會影響真正需要幫助的人。附上官方來源，使用者可以自己確認，也看得出 AI 不是憑空編的。

### 錯誤

- `400`：`message` 去掉空白後是空的
- `503`：OpenRouter 或資料庫連不上，`detail` 寫「服務忙碌中，請稍後再試」

---

## B. `GET /api/topics` — 列出全部主題

### 請求

沒有參數。

### 回應 200

```json
{
  "items": [
    { "id": "housing", "name": "居住與租屋", "description": "讓每一個家，都能安穩落腳" },
    { "id": "parenting", "name": "育兒與家庭", "description": "陪伴孩子，也支持照顧者" },
    { "id": "elderly", "name": "長者與照顧", "description": "把照顧的路，走得更安心" },
    { "id": "work", "name": "工作與就學", "description": "為下一步，找到新的可能" }
  ]
}
```

順序就是畫面上卡片的順序。

---

## C. `GET /api/topics/{topic_id}/welfares` — 某個主題底下的福利清單

### 請求

| 位置 | 欄位 | 說明 |
| --- | --- | --- |
| 路徑 | `topic_id` | 主題 id，例如 `/api/topics/housing/welfares` |

### 回應 200

```json
{
  "topic": { "id": "housing", "name": "居住與租屋", "description": "讓每一個家，都能安穩落腳" },
  "items": [
    {
      "id": 12,
      "title": "300 億元中央擴大租金補貼",
      "summary": "協助租屋族減輕租金負擔，依家庭所得與縣市給予每月補貼。",
      "agency": "內政部國土管理署",
      "region": "全國",
      "source_url": "https://www.nlma.gov.tw/",
      "last_verified": "2026-12-01"
    }
  ]
}
```

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `topic` | 物件 | 跟 B 的單筆主題同一個形狀，主題頁標題直接用 |
| `items[].id` | integer | 資料庫 `welfares` 表的主鍵 |
| `items[].title` | string | 補助名稱 |
| `items[].summary` | string | 一兩句白話說明 |
| `items[].agency` | string | 主管機關 |
| `items[].region` | string | 適用地區：`"全國"` 或縣市名稱，例如 `"臺北市"` |
| `items[].source_url` | string | 官方原始網址 |
| `items[].last_verified` | 日期字串 | 這筆資料最後一次跟官方確認的日期，前端會顯示「資料更新於」 |

- 這個主題目前沒有資料時，回 200 加上 `"items": []`，**不要回 404**。
- 第一版先不分頁，一次回傳全部。

### 錯誤

- `404`：`topic_id` 不是第 1 節表格裡的值

---

## D. `POST /api/auth/google` — 用 Google 登入

### 流程

```text
1. 前端用 Google Identity Services 取得 ID Token（GIS 回傳的 credential 欄位）
2. 前端把它送到這支 API
3. 後端用 google-auth 的 verify_oauth2_token 驗證
4. 驗證通過 → 到資料庫查有沒有這個使用者，沒有就新增
5. 後端回傳自己發的 access_token
```

### 請求

```json
{ "id_token": "eyJhbGciOiJSUzI1NiIs..." }
```

### 回應 200

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "email": "someone@example.com",
    "name": "王小明",
    "picture_url": "https://lh3.googleusercontent.com/..."
  }
}
```

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `access_token` | string | 我們自己發的 token，之後需要登入的 API 都帶它 |
| `token_type` | `"bearer"` | 固定值 |
| `expires_in` | integer | 幾秒後過期 |
| `user.id` | integer | 資料庫 `users` 表的主鍵 |
| `user.email` | string | |
| `user.name` | string | Google 沒給名字時回 `""` |
| `user.picture_url` | string \| null | 大頭貼網址，可能沒有 |

### 錯誤

- `401`：ID Token 無效、過期，或不是發給我們這個 Client ID 的

---

## 3. 還沒決定、需要全組討論的事

| # | 問題 | 草稿的預設做法 | 誰決定 |
| --- | --- | --- | --- |
| 1 | 欄位命名用 snake_case 還是 camelCase | snake_case，後端不用轉換 | 全組 |
| 2 | 卡片點下去是「填進聊天框」（現在的做法），還是「跳到主題頁」 | 合約兩種都支援，這是產品決定 | 全組 |
| 3 | 登入之後可以多做什麼？（存收藏？存對話？） | 目前沒有任何 API 需要登入 | 全組 |
| 4 | `access_token` 存在 localStorage 還是 httpOnly cookie | 待定，牽涉安全性 | 前端＋後端 |
| 5 | Google Cloud 的 OAuth Client ID 由誰建立、放在誰的帳號 | 待定 | 組長 |
| 6 | 聊天要不要做「逐字跑出來」（串流） | 第一版不做，一次回傳整段 | 後端 |
| 7 | 是否加 `GET /api/health`（回 `{"status": "ok"}`） | 試用版已加上（目前只檢查後端本身，還沒檢查 Neon） | 後端 |
| 8 | 路徑要不要加版本號（`/api/v1/...`） | 第一版不加 | 全組 |

## 4. 修改紀錄

| 版本 | 日期 | 內容 |
| --- | --- | --- |
| v0.1 | 2026-12-09 | 初稿 |
| v0.2 | 2026-12-09 | API A 新增選填 `mode`（`baseline`／`rag`）供試用比較；試用版改由後端直接呼叫 OpenAI；加上 `GET /api/health` |
