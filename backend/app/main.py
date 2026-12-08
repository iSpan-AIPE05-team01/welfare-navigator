"""FastAPI 進入點：建立 app、設定 CORS、掛上 router。

啟動（在 backend/ 目錄）：.venv/bin/uvicorn app.main:app --reload
隱私：只有 uvicorn 預設的存取紀錄（方法、路徑、狀態碼），不記錄請求內容。
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.routers import auth, chat

app = FastAPI(title="福利導航 API", version="0.2.0-trial")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(chat.router)
app.include_router(auth.router)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
