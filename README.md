# 福利導航（Welfare Navigator）

> 不用先懂複雜的福利制度。從你的故事開始，我們陪你一起，找到適合的方向。

## 技術架構

| 部分 | 技術 |
|---|---|
| 前端 | Vue.js（Vite） |
| 後端 | Python、FastAPI、SQLAlchemy |
| 資料庫 | PostgreSQL（Neon） |

## 專案結構

```
welfare-navigator/
├── .gitignore              # Git 忽略規則（環境變數、虛擬環境、node_modules 等）
├── LICENSE                 # 授權條款
├── README.md               # 本文件
├── backend/                # 後端（FastAPI）
│   ├── .env.example        # 後端環境變數範本
│   ├── requirements.txt    # Python 套件清單
│   ├── app/                # 後端程式碼（Python 套件）
│   │   ├── __init__.py     # 標示 app/ 為 Python 套件
│   │   └── main.py         # FastAPI 進入點（建立 app 物件、註冊路由）
│   └── tests/              # 後端測試
│       └── __init__.py     # 標示 tests/ 為 Python 套件
└── frontend/               # 前端（Vue.js）
    └── .env.example        # 前端環境變數範本
```

## 分支規則

| 分支 | 用途 | 規則 |
|---|---|---|
| `main` | 正式版本 | 🔒 只有組長能從 `dev` 合併進來，其他人無法寫入 |
| `dev` | 開發整合 | 所有組員可直接 push，不需 review；**禁止 force push 與刪除** |

### 日常 Git 流程

```bash
git checkout dev
git pull                    # 開始工作前先拉最新版
# ……修改程式……
git add <檔案>
git commit -m "feat: 新增查詢頁面"
git pull                    # push 前再拉一次，有衝突先解決
git push
```

- **push 被拒絕時**，先 `git pull` 合併別人的修改再 push，**不要用 `--force`**（已被禁止，也會蓋掉別人的工作）。
- Commit 訊息建議加上類型前綴：`feat:` 新功能、`fix:` 修 bug、`docs:` 文件、`chore:` 雜項設定。

### 不熟悉 Git？可以請 AI 助理協助

可以使用 Claude Code 等 AI 程式助理，用一般對話描述想做的事（例如「把我的修改推到 dev」），由它說明步驟並代為執行 Git 指令，邊討論邊操作。

- 請先讓它**說明要執行什麼、會影響哪些檔案**，確認後再執行。
- push 前先看過變更內容（`git status`、`git diff`），避免把 `.env` 或不相關的檔案推上去。

## 前端組注意事項

1. **Vue 專案尚未建立。** 請安裝 Node.js LTS 後，在專案根目錄執行：
   ```bash
   npm create vue@latest frontend
   ```
   ⚠️ 工具詢問是否清空資料夾時，**請選「否」**，否則 `frontend/.env.example` 會被刪除。
2. **環境變數：** 複製 `frontend/.env.example` 為 `frontend/.env.local` 再修改。
   - 只有 `VITE_` 開頭的變數能在前端程式中使用（`import.meta.env.VITE_API_BASE_URL`）。
   - ⚠️ 這些值會被打包進網頁，**任何人都看得到，絕不可放 API 金鑰或密碼**。需要金鑰的功能一律透過後端處理。
3. **呼叫後端：** API 網址統一從 `VITE_API_BASE_URL` 讀取，不要寫死在程式裡。
4. **`package-lock.json` 要提交**，確保組員安裝到相同版本；`node_modules/` 不要提交（已被忽略）。
5. 新增套件後請告知組員重新執行 `npm install`。

## 後端組注意事項

1. **建立虛擬環境並安裝套件**（在 `backend/` 目錄下）：
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   # source .venv/bin/activate   # macOS / Linux
   pip install -r requirements.txt
   ```
   - `.venv` 只屬於本專案，與電腦上其他專案的套件互不影響；已被 `.gitignore` 排除，不會提交。
   - Windows 執行 `activate` 時若出現「running scripts is disabled on this system」，表示 PowerShell 預設禁止執行腳本，可執行以下指令允許目前使用者執行本機腳本（只需一次）：
     ```powershell
     Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
     ```
2. **VS Code 設定：** 安裝 Microsoft 的 Python 擴充套件後，按 `Ctrl+Shift+P` → **Python: Select Interpreter** → 選擇 `backend\.venv\Scripts\python.exe`。選定後，VS Code 新開的終端機會自動啟用虛擬環境。
   （若直接用 VS Code 開啟 `backend/` 資料夾，通常會自動偵測到 `.venv`。）
3. **環境變數：** 複製 `backend/.env.example` 為 `backend/.env`，填入 Neon 後台提供的資料庫連線資訊。
   - 使用本機（無 SSL）的 PostgreSQL 時，將 `PGSSLMODE` 改為 `disable`、`PGCHANNELBINDING` 留空。
4. **資料庫（SQLAlchemy）：** 建議搭配 psycopg（v3）驅動（連線字串 `postgresql+psycopg://`），它會自動讀取 `.env` 中的 `PG*` 變數（含 SSL 設定）。若改用 asyncpg 等其他驅動，需在程式中另外傳入 SSL 參數。
5. **啟動開發伺服器**（在 `backend/` 目錄下）：
   ```bash
   uvicorn app.main:app --reload
   ```
   啟動後可開啟 http://127.0.0.1:8000/docs 查看自動產生的 API 文件。
   > 目前 `main.py` 與 `requirements.txt` 為空檔，需先補上內容才能啟動。
6. **新增套件時**，請同步更新 `requirements.txt`，並告知組員重新安裝。
7. **CORS：** 前端網址需列在 `.env` 的 `CORS_ORIGINS`，否則瀏覽器會擋下前端的 API 請求。
8. 程式碼放在 `app/` 內，匯入時使用 `from app.xxx import ...`。
9. **虛擬環境出問題時**（換了 Python 版本、搬移過專案資料夾、套件異常），直接刪除重建即可：
   ```powershell
   Remove-Item -Recurse -Force .venv
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

## 安全注意事項（全員）

- 🚫 **絕對不要提交 `.env`、`.env.local` 等含真實金鑰或密碼的檔案。** 本 repo 為**公開**，推上去任何人都看得到。
- 新增環境變數時，請同步在對應的 `.env.example` 加上**空值或範例值**，並在群組通知組員。
- 若不慎把密碼或金鑰推上 GitHub，**立即通知組長並到 Neon / 對應服務重設密碼**——刪除 commit 無法真正移除已外流的資訊。
