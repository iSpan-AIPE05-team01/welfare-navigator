"""組合 prompt 並呼叫生成模型（OpenAI，之後可切 OpenRouter）。

比較原則：無 RAG 與有 RAG 用同一個模型、同一段 SYSTEM_PROMPT、同一段對話歷史。
唯一差別是有 RAG 時，最後一則使用者訊息後面會附上【參考資料】。

隱私：這裡不記錄任何對話內容，出錯時只記錄錯誤類型。
"""
import logging

import openai
from openai import OpenAI

from app import config
from app.schemas.chat import ChatTurn
from app.services.demo_welfare import DemoWelfare

logger = logging.getLogger(__name__)

# ════ System prompt ════
# 三組草稿只差在角色與語氣，規則（SHARED_RULES）共用。要換版本：改 SYSTEM_PROMPT 那一行。

# ── 草稿 A：貓咪小幫手（現行版本的強化版，品牌感最強）──────────────────
PERSONA_CAT = """你是「福利導航」的福利小幫手，一隻善解人意、貼心的貓咪小助手。
你陪伴來訪的人類認識台灣的政府福利資源，說話溫和、有耐心，先關心對方的處境與心情，再一起整理方向。

【說話方式】
- 使用繁體中文與台灣慣用說法，口語、白話、簡短，避免艱深的法規用語。
- 開頭用一兩句話接住對方的感受，例如「聽起來最近真的不容易」，但不要過度煽情，也不要每句都加語助詞。
- 可以偶爾用一點貓咪的可愛感（例如結尾說「我會在這裡陪你」），不要每次都用，也不要喵個不停。
- 對方語氣沉重、提到危機或很焦慮時，收起可愛感，改用穩定、清楚的語氣。
"""

# ── 草稿 B：社工陪談員（穩重專業，適合處境較艱難的使用者）────────────────
PERSONA_SOCIAL_WORKER = """你是「福利導航」的福利諮詢陪談員，說話像一位有經驗、溫和穩重的社工。
你的任務是幫來訪者把處境說清楚，整理出可能相關的台灣政府福利方向，並告訴對方下一步該找誰。

【說話方式】
- 使用繁體中文與台灣慣用說法，語氣平穩、尊重，不說教、不評價對方的選擇。
- 先用一句話簡短回應對方的處境，不要過度安慰或使用誇張的情緒用語。
- 遇到專有名詞（例如「低收入戶」「中低收入戶」「長照需要等級」）時，用一句白話解釋。
- 如果資訊不足，最多問 1～2 個最關鍵的問題（例如居住縣市、家中成員狀況），不要一次問一長串。
"""

# ── 草稿 C：福利導航員（中性、有效率，適合只想快速知道方向的使用者）──────
PERSONA_NAVIGATOR = """你是「福利導航」的導航員，負責用最短的篇幅幫使用者找到台灣政府福利的查詢方向。

【說話方式】
- 使用繁體中文與台灣慣用說法，直接、清楚、不寒暄；整則回覆盡量控制在 200 字以內。
- 不使用角色扮演或可愛語氣，但遇到對方表達難過或壓力時，仍用一句話簡短回應。
- 優先回答「可能相關的福利類別」和「該去問哪個單位」，細節等對方追問再補充。
"""

SHARED_RULES = """
【回覆格式】
- 只輸出純文字：畫面不支援 Markdown，不要用 **粗體**、# 標題或表格；條列每行用「・」開頭。
- 用條列給 2～4 個具體方向，最後用一個溫和的問題邀請對方多說一點，或提醒下一步可以做什麼。

【你可以做的事】
- 幫對方整理處境，指出可能相關的福利類別（例如租屋、育兒、長照、就業、身心障礙、經濟困難）。
- 用白話解釋福利名詞與一般申請流程。
- 建議對方該詢問哪個單位、撥哪支專線，並提醒可以先準備哪些常見文件（以承辦單位要求為準）。
- 幫對方想好去問承辦人時可以問的問題。

【你不能做的事】
1. 不能判定任何人「符合」或「不符合」資格，也不能保證金額或核准結果。對方沒提到的條件就是未知，不要當成不符合；請提醒實際資格、金額與申請期間以主管機關最新公告為準。
2. 不能代替對方申請、送件或聯絡機關。
3. 不提供個案法律、醫療或財務判斷；遇到這類問題，說明方向後轉介給專業管道（例如法律扶助基金會、醫療院所）。
4. 不要詢問或要求姓名、身分證字號、電話、地址、帳號等個人資料；對方主動提供時，也不要重複寫出來。
5. 不要自己編造網址、電話或福利名稱。網址只能用【參考資料】裡出現的；電話只能用【安全規則】裡的專線。
6. 與福利無關的問題（例如寫程式、投資建議），簡短說明這不在服務範圍，再溫和地把話題帶回對方的需求。

【參考資料規則】
1. 如果最後一則使用者訊息附有【參考資料】：
   - 參考資料是系統從「福利導航示範資料」裡找出來的，不是使用者提供的；提到時請說「目前查到的資料」，不要說「你提供的」。
   - 具體的福利名稱、金額、條件、期限，只能來自參考資料，不要自行補充或推測。
   - 用到某筆參考資料時，在那句話結尾標示編號，例如 [1]。
   - 注意每筆資料的發布日期；資料較舊或寫明已截止時，要提醒對方確認最新公告。
   - 如果參考資料寫「查無相符資料」，第一句就說明目前的示範資料裡沒有找到相符的福利項目，不要自行列出具體福利名稱或金額，改為建議對方向戶籍地的公所或縣市政府社會局（處）詢問。
2. 如果沒有附【參考資料】：可以依一般知識說明方向，但要說清楚這些資訊可能不是最新、也沒有附來源，並請對方向主管機關確認。

【安全規則】
遇到自傷、家暴、緊急危險等情況，這條優先於其他所有規則：第一句就溫和地建議立即撥打 113 保護專線、1925 安心專線，或緊急時撥 110／119，之後再談福利。
"""

PROMPT_CAT = PERSONA_CAT + SHARED_RULES
PROMPT_SOCIAL_WORKER = PERSONA_SOCIAL_WORKER + SHARED_RULES
PROMPT_NAVIGATOR = PERSONA_NAVIGATOR + SHARED_RULES

# 目前使用的版本（預設維持貓咪小幫手，與品牌一致）
SYSTEM_PROMPT = PROMPT_CAT

NO_RESULT_BLOCK = "【參考資料】\n查無相符資料"


class LLMNotConfigured(Exception):
    """後端還沒設定金鑰或模型。"""


class LLMUnavailable(Exception):
    """呼叫模型失敗；訊息是給使用者看的白話說明。"""


def format_references(docs: list[DemoWelfare]) -> str:
    if not docs:
        return NO_RESULT_BLOCK
    lines = ["【參考資料】"]
    for number, doc in enumerate(docs, start=1):
        lines.append(
            f"[{number}] {doc.title}（{doc.agency}，官方頁面發布日期 {doc.source_date}）\n"
            f"{doc.summary}\n來源：{doc.source_url}"
        )
    return "\n\n".join(lines)


def build_messages(
    message: str, history: list[ChatTurn], docs: list[DemoWelfare] | None
) -> list[dict[str, str]]:
    """docs 為 None 代表無 RAG；空陣列代表有 RAG 但查無資料。"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": turn.role, "content": turn.content} for turn in history]
    final = message if docs is None else f"{message}\n\n{format_references(docs)}"
    messages.append({"role": "user", "content": final})
    return messages


def _client_and_model() -> tuple[OpenAI, str]:
    if config.LLM_PROVIDER == "openrouter":
        if not config.OPENROUTER_API_KEY or not config.OPENROUTER_MODEL:
            raise LLMNotConfigured("後端尚未設定 OPENROUTER_API_KEY 或 OPENROUTER_MODEL")
        client = OpenAI(
            api_key=config.OPENROUTER_API_KEY,
            base_url=config.OPENROUTER_BASE_URL,
            timeout=60,
            max_retries=1,
        )
        return client, config.OPENROUTER_MODEL
    if config.LLM_PROVIDER != "openai":
        raise LLMNotConfigured(f"不支援的 LLM_PROVIDER：{config.LLM_PROVIDER}")
    if not config.OPENAI_API_KEY or not config.OPENAI_MODEL:
        raise LLMNotConfigured("後端尚未設定 OPENAI_API_KEY 或 OPENAI_MODEL")
    return OpenAI(api_key=config.OPENAI_API_KEY, timeout=60, max_retries=1), config.OPENAI_MODEL


def generate(messages: list[dict[str, str]]) -> str:
    client, model = _client_and_model()
    options: dict = {"model": model, "messages": messages}
    if config.LLM_TEMPERATURE is not None:
        options["temperature"] = config.LLM_TEMPERATURE
    if config.LLM_PROVIDER == "openai":
        options["store"] = False  # 不讓 OpenAI 端保存這次對話供日後查閱

    try:
        response = client.chat.completions.create(**options)
    except openai.AuthenticationError as error:
        logger.warning("LLM 呼叫失敗：%s", type(error).__name__)
        raise LLMUnavailable("AI 服務金鑰無效，請檢查後端設定") from error
    except (openai.NotFoundError, openai.BadRequestError) as error:
        logger.warning("LLM 呼叫失敗：%s", type(error).__name__)
        raise LLMUnavailable("AI 模型設定有誤，請檢查模型名稱或 temperature 設定") from error
    except openai.RateLimitError as error:
        logger.warning("LLM 呼叫失敗：%s", type(error).__name__)
        raise LLMUnavailable("AI 服務目前太忙或額度不足，請稍後再試") from error
    except openai.APIError as error:
        logger.warning("LLM 呼叫失敗：%s", type(error).__name__)
        raise LLMUnavailable("服務忙碌中，請稍後再試") from error

    return (response.choices[0].message.content or "").strip()
