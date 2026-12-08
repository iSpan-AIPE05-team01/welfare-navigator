"""讀取 backend/.env 的設定，集中給其他模組使用。金鑰只在後端讀取，不會傳給前端。"""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

# ===== Google 登入與我們自己發的 token =====
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
JWT_SECRET = os.getenv("JWT_SECRET", "").strip()
JWT_EXPIRES_SECONDS = int(os.getenv("JWT_EXPIRES_SECONDS", "3600") or 3600)

# ===== 生成模型 =====
# LLM_PROVIDER：openai（試用版預設）或 openrouter（之後切換用，只要改這一行並填好金鑰）
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").strip().lower()

# 低 temperature 讓回答穩定、少發揮；留空代表不傳。
# gpt-6-luna 只接受預設值，所以預設不傳；換成支援的模型時再於 .env 設 0.3 之類的值
_temperature = os.getenv("LLM_TEMPERATURE", "").strip()
LLM_TEMPERATURE: float | None = float(_temperature) if _temperature else None

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "").strip()
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
