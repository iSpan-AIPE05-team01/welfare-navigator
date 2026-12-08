"""API D（POST /api/auth/google）的請求與回應形狀，對應 docs/api-contract.md。"""
from typing import Literal

from pydantic import BaseModel, Field


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=1, max_length=4096)


class AuthUser(BaseModel):
    id: int
    email: str
    name: str
    picture_url: str | None


class GoogleLoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: AuthUser
