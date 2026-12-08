"""依檔名順序執行 backend/migrations/*.sql。

用法（在 backend/ 目錄）：.venv/bin/python scripts/apply_migrations.py
每個 SQL 檔都要能重複執行（使用 IF NOT EXISTS），所以多跑幾次也不會出事。
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.database import connect  # noqa: E402  載入 .env 後再連線

MIGRATIONS_DIR = BACKEND_DIR / "migrations"


def main() -> None:
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    with connect() as conn:
        for file in files:
            conn.execute(file.read_text(encoding="utf-8"))
            print(f"✅ {file.name}")
    print(f"完成，共 {len(files)} 個檔案")


if __name__ == "__main__":
    main()
