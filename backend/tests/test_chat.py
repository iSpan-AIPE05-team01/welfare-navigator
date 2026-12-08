"""API A 試用版測試。用假的 generate 取代 OpenAI，不需要金鑰、不花錢。"""
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.services import llm
from app.services.demo_welfare import DEMO_WELFARES, MAX_SOURCES, retrieve

client = TestClient(app)

HISTORY = [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好，最近有什麼想讓我們幫忙的事？"},
]
RENT_QUESTION = "我剛搬到台北工作，房租負擔很大，有什麼租屋協助嗎？"


@pytest.fixture
def captured(monkeypatch):
    """攔截送給模型的 messages，回傳固定答案。"""
    calls: list[list[dict]] = []

    def fake_generate(messages):
        calls.append(messages)
        return "這是測試回答"

    monkeypatch.setattr(llm, "generate", fake_generate)
    return calls


def post(mode=None, message=RENT_QUESTION, history=HISTORY, **extra):
    body = {"message": message, "history": history, **extra}
    if mode:
        body["mode"] = mode
    return client.post("/api/chat", json=body)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_baseline_has_no_sources_and_no_references(captured):
    res = post("baseline")
    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "這是測試回答"
    assert body["sources"] == []
    assert "【參考資料】" not in captured[0][-1]["content"]


def test_rag_returns_at_most_three_real_sources(captured):
    body = post("rag").json()
    assert 1 <= len(body["sources"]) <= MAX_SOURCES
    titles = [s["title"] for s in body["sources"]]
    assert "300 億元中央擴大租金補貼" in titles
    prompt = captured[0][-1]["content"]
    # 來源只列實際交給模型的項目
    for source in body["sources"]:
        assert source["source_url"] in prompt


def test_modes_share_model_input_except_references(captured):
    post("baseline")
    post("rag")
    baseline, rag = captured
    assert baseline[:-1] == rag[:-1]  # 同一段 system prompt 與歷史
    assert baseline[0]["content"] == llm.SYSTEM_PROMPT
    assert rag[-1]["content"].startswith(baseline[-1]["content"])
    assert "【參考資料】" in rag[-1]["content"]


def test_mode_defaults_to_rag(captured):
    body = post(mode=None).json()
    assert body["sources"]


def test_rag_without_match_says_no_data(captured):
    body = post("rag", message="我想學吉他，有推薦的老師嗎？", history=[]).json()
    assert body["sources"] == []
    assert llm.NO_RESULT_BLOCK in captured[0][-1]["content"]


def test_rag_follow_up_uses_previous_user_question(captured):
    history = [
        {"role": "user", "content": "家裡長輩需要長照"},
        {"role": "assistant", "content": "可以先了解長照服務"},
    ]
    body = post("rag", message="那要怎麼申請？", history=history).json()
    assert any(s["title"].startswith("長照") for s in body["sources"])


def test_matched_topics(captured):
    assert post("baseline").json()["matched_topics"] == ["housing", "work"]


def test_blank_message_is_400(captured):
    res = post("rag", message="   ")
    assert res.status_code == 400
    assert captured == []


@pytest.mark.parametrize(
    "extra",
    [
        {"mode": "magic"},
        {"history": [{"role": "user", "content": "嗨"}] * 11},
        {"message": "字" * 2001},
        {"topic_id": "unknown"},
    ],
)
def test_invalid_input_is_422(captured, extra):
    body = {"message": RENT_QUESTION, **extra}
    assert client.post("/api/chat", json=body).status_code == 422


def test_missing_key_is_503(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "")
    res = post("baseline")
    assert res.status_code == 503
    assert "OPENAI_API_KEY" in res.json()["detail"]


def test_openrouter_requires_its_own_key(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "openrouter")
    monkeypatch.setattr(config, "OPENROUTER_API_KEY", "")
    res = post("baseline")
    assert res.status_code == 503
    assert "OPENROUTER" in res.json()["detail"]


def test_retrieve_drops_weak_matches():
    # 真實試用時發現：一個「工作」就把職訓津貼也撈進租屋問題
    titles = [d.title for d in retrieve(RENT_QUESTION)]
    assert "300 億元中央擴大租金補貼" in titles
    assert "職業訓練生活津貼" not in titles


def test_retrieve_caps_results_and_skips_non_matches():
    many = retrieve("租屋 社宅 長照 老人 育嬰 失業 工作 照顧")
    assert len(many) == MAX_SOURCES
    assert retrieve("今天天氣很好") == []


def test_demo_data_links_are_official():
    for item in DEMO_WELFARES:
        assert item.source_url.startswith("https://")
        assert ".gov.tw/" in item.source_url
