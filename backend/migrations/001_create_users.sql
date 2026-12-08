-- 使用者表：Google 登入後寫入。重複執行是安全的（IF NOT EXISTS）。
-- id         我們系統內部的 user ID，由資料庫自動產生（對應 API 合約 D 的 user.id）
-- google_sub Google 帳號的永久 ID（ID Token 的 sub）；用它認人，不用 email，因為 email 可能會改
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    google_sub    TEXT        NOT NULL UNIQUE,
    email         TEXT        NOT NULL,
    name          TEXT        NOT NULL DEFAULT '',
    picture_url   TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
