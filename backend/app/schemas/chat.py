"""API A（POST /api/chat）的請求與回應形狀，對應 docs/api-contract.md 與 frontend/src/types/api.ts。"""
from typing import Literal

from pydantic import BaseModel, Field

TopicId = Literal["housing", "parenting", "elderly", "work"]
ChatMode = Literal["baseline", "rag"]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)
    topic_id: TopicId | None = None
    # 試用比較用；省略時維持合約預設的 RAG 行為
    mode: ChatMode = "rag"


class ChatSource(BaseModel):
    welfare_id: int
    title: str
    source_url: str
    snippet: str


class ChatResponse(BaseModel):
    reply: str
    sources: list[ChatSource]
    matched_topics: list[TopicId]
