"""連線 Neon。psycopg 會自動讀取 .env 載入的 PGHOST、PGUSER、PGPASSWORD 等變數，程式裡不寫密碼。"""
import psycopg

from app import config  # noqa: F401  匯入時會載入 backend/.env


def connect() -> psycopg.Connection:
    # Neon 閒置時會休眠，第一次連線可能要等 1～數秒
    return psycopg.connect(connect_timeout=15)
