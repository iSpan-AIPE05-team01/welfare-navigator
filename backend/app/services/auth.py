"""Google 登入的三個步驟，各自獨立，方便測試：

1. verify_google_token：向 Google 驗證 ID Token，確認是發給我們這個 Client ID 的真票
2. upsert_user：用 google_sub 找使用者，沒有就新增、有就更新，回傳資料庫產生的 id
3. issue_access_token：發我們自己的 token，裡面放的是資料庫的 user id
"""
import time
from dataclasses import dataclass

import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app import config
from app.database import connect

JWT_ALGORITHM = "HS256"


class AuthNotConfigured(Exception):
    """後端還沒設定 GOOGLE_CLIENT_ID 或 JWT_SECRET。"""


class InvalidGoogleToken(Exception):
    """ID Token 是假的、過期了，或不是發給我們的。"""


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    name: str
    picture_url: str | None


def verify_google_token(token: str) -> GoogleIdentity:
    if not config.GOOGLE_CLIENT_ID:
        raise AuthNotConfigured("後端尚未設定 GOOGLE_CLIENT_ID")
    try:
        # 會檢查簽章、有效期限，以及 aud 是否等於我們的 Client ID
        info = id_token.verify_oauth2_token(token, google_requests.Request(), config.GOOGLE_CLIENT_ID)
    except ValueError as error:
        raise InvalidGoogleToken(str(error)) from error
    if not info.get("email") or not info.get("email_verified"):
        raise InvalidGoogleToken("Google 帳號的 email 尚未驗證")
    return GoogleIdentity(
        sub=info["sub"],
        email=info["email"],
        name=info.get("name", ""),
        picture_url=info.get("picture"),
    )


UPSERT_USER_SQL = """
INSERT INTO users (google_sub, email, name, picture_url)
VALUES (%(sub)s, %(email)s, %(name)s, %(picture_url)s)
ON CONFLICT (google_sub) DO UPDATE
SET email = EXCLUDED.email,
    name = EXCLUDED.name,
    picture_url = EXCLUDED.picture_url,
    last_login_at = now()
RETURNING id, email, name, picture_url
"""


def upsert_user(identity: GoogleIdentity) -> dict:
    """新使用者就新增、舊使用者就更新資料；同一句 SQL 完成，同時登入也不會重複建立。"""
    with connect() as conn:
        row = conn.execute(
            UPSERT_USER_SQL,
            {"sub": identity.sub, "email": identity.email, "name": identity.name, "picture_url": identity.picture_url},
        ).fetchone()
    user_id, email, name, picture_url = row
    return {"id": user_id, "email": email, "name": name, "picture_url": picture_url}


def issue_access_token(user_id: int) -> str:
    if not config.JWT_SECRET:
        raise AuthNotConfigured("後端尚未設定 JWT_SECRET")
    now = int(time.time())
    payload = {"sub": str(user_id), "iat": now, "exp": now + config.JWT_EXPIRES_SECONDS}
    return jwt.encode(payload, config.JWT_SECRET, algorithm=JWT_ALGORITHM)
