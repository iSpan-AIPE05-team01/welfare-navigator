"""API D：POST /api/auth/google（驗證 Google ID Token → 寫入 users → 發 access_token）。"""
import logging

import psycopg
from fastapi import APIRouter, HTTPException

from app import config
from app.schemas.auth import AuthUser, GoogleLoginRequest, GoogleLoginResponse
from app.services import auth

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/google", response_model=GoogleLoginResponse)
def google_login(request: GoogleLoginRequest) -> GoogleLoginResponse:
    try:
        identity = auth.verify_google_token(request.id_token)
        user = auth.upsert_user(identity)
        token = auth.issue_access_token(user["id"])
    except auth.AuthNotConfigured as error:
        raise HTTPException(status_code=503, detail=f"登入服務尚未設定：{error}") from error
    except auth.InvalidGoogleToken as error:
        # 只記錄錯誤類型，不記錄 token 或 email
        logger.warning("Google 登入驗證失敗：%s", type(error).__name__)
        raise HTTPException(status_code=401, detail="Google 登入驗證失敗，請重新登入") from error
    except psycopg.Error as error:
        logger.warning("寫入使用者失敗：%s", type(error).__name__)
        raise HTTPException(status_code=503, detail="資料庫暫時連不上，請稍後再試") from error

    return GoogleLoginResponse(
        access_token=token,
        expires_in=config.JWT_EXPIRES_SECONDS,
        user=AuthUser(**user),
    )
