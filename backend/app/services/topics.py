"""判斷一句話跟哪些主題有關（matched_topics）。與前端主題卡片的關鍵字一致，兩種模式共用。"""
import re

TOPIC_PATTERNS: dict[str, re.Pattern[str]] = {
    "housing": re.compile(r"租|房|住"),
    "parenting": re.compile(r"孩|育|孕|家庭|寶寶"),
    "elderly": re.compile(r"老|長者|長輩|照顧|長照"),
    "work": re.compile(r"工作|失業|離職|學|職"),
}


def match_topics(text: str) -> list[str]:
    return [topic for topic, pattern in TOPIC_PATTERNS.items() if pattern.search(text)]
