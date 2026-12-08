"""API A：POST /api/chat（無 RAG／有 RAG 試用版）。router 只負責收發，邏輯在 services。"""
from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse, ChatSource
from app.services import llm
from app.services.demo_welfare import retrieve
from app.services.topics import match_topics

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="請先輸入想詢問的內容")

    docs = None
    if request.mode == "rag":
        # 只用這次的問題檢索；查無結果時再參考上一則使用者訊息（追問「那要怎麼申請？」這類）
        docs = retrieve(message, request.topic_id)
        if not docs:
            previous = next((t.content for t in reversed(request.history) if t.role == "user"), "")
            docs = retrieve(previous, request.topic_id) if previous else []

    try:
        reply = llm.generate(llm.build_messages(message, request.history, docs))
    except llm.LLMNotConfigured as error:
        raise HTTPException(status_code=503, detail=f"AI 服務尚未設定：{error}") from error
    except llm.LLMUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    sources = [
        ChatSource(welfare_id=doc.id, title=doc.title, source_url=doc.source_url, snippet=doc.summary)
        for doc in (docs or [])
    ]
    return ChatResponse(reply=reply, sources=sources, matched_topics=match_topics(message))
