"""試用版的福利示範資料與最小檢索。

正式資料庫（爬蟲 → 切段 → embedding → pgvector）還沒建好前，先用這 6 筆人工整理的資料
讓「有 RAG」模式可以運作。每筆都附官方原始連結；內容只寫官方頁面上查得到的事，
2026-12-09 逐頁打開確認過。這不是完整福利清單，畫面上也會標示資料範圍。

檢索方式：關鍵字比對計分（不是語意搜尋），只求簡單、可預測、方便比較。
"""
from dataclasses import dataclass

MAX_SOURCES = 3
RELATIVE_THRESHOLD = 0.5  # 分數至少要有第一名的一半
LAST_VERIFIED = "2026-12-09"


@dataclass(frozen=True)
class DemoWelfare:
    id: int
    topic_id: str
    title: str
    agency: str
    summary: str
    source_url: str
    source_date: str  # 官方頁面的發布日期，讓模型和使用者知道資料新舊
    keywords: tuple[str, ...]


DEMO_WELFARES: tuple[DemoWelfare, ...] = (
    DemoWelfare(
        id=1,
        topic_id="housing",
        title="300 億元中央擴大租金補貼",
        agency="內政部國土管理署",
        summary=(
            "中央提供給租屋家庭的租金補貼，是住宅三大政策之一。這頁是署方 2024 年的說明，"
            "介紹計畫規模與減輕租屋負擔的成效，沒有列出申請資格與流程；"
            "申請條件、金額與受理方式請以最新公告為準。"
        ),
        source_url="https://www.moi.gov.tw/News_Content.aspx?n=8&s=321167",
        source_date="2024-09-23",
        keywords=("租", "租屋", "租金", "房租", "房東", "租房", "住", "居住", "房子"),
    ),
    DemoWelfare(
        id=2,
        topic_id="housing",
        title="中央社會住宅 115 年第 3 季招租",
        agency="內政部國土管理署",
        summary=(
            "國土署公告 115 年第 3 季中央社會住宅招租，北中南共 6 案、約 1,500 戶。"
            "這一梯的申請期間為 115 年 8 月 14 日至 9 月 14 日，已經截止；"
            "之後的招租梯次請到國家住都中心查詢。"
        ),
        source_url="https://www.moi.gov.tw/News_Content.aspx?n=4&s=340244",
        source_date="2026-08-13",
        keywords=("社宅", "社會住宅", "租", "租屋", "住", "居住", "房子", "招租"),
    ),
    DemoWelfare(
        id=3,
        topic_id="parenting",
        title="育嬰留職停薪津貼",
        agency="勞動部勞工保險局",
        summary=(
            "依法辦理育嬰留職停薪的就業保險被保險人，可向勞保局申請育嬰留職停薪津貼，"
            "每名子女最長可領 6 個月，父母都可以申請。"
            "可透過勞保局 e 化服務系統線上申辦。實際資格與金額請以勞保局公告為準。"
        ),
        source_url="https://www.mol.gov.tw/1607/1632/1640/80990/",
        source_date="2025-06-27",
        keywords=("育嬰", "留職停薪", "育兒", "小孩", "孩子", "寶寶", "新生兒", "生小孩", "爸媽", "新手"),
    ),
    DemoWelfare(
        id=4,
        topic_id="elderly",
        title="長照 2.0 與 1966 長照服務專線",
        agency="衛生福利部長期照顧司",
        summary=(
            "長照 2.0 提供居家照顧、日間照顧、家庭托顧、輔具與喘息服務等。"
            "家中有失能的家人時，可撥打 1966 長照服務專線申請，"
            "照管專員會到家裡評估，再安排適合的服務。"
        ),
        source_url="https://mohw.gov.tw/cp-16-63417-1.html",
        source_date="2021-10-04",
        keywords=("長照", "照顧", "失能", "長輩", "老人", "爸媽", "家人", "喘息", "輔具", "1966"),
    ),
    DemoWelfare(
        id=5,
        topic_id="elderly",
        title="中低收入老人生活津貼",
        agency="衛生福利部社會及家庭署",
        summary=(
            "符合中低收入資格的長者可申請生活津貼，衛福部頁面列出每月 3,879 元或 7,759 元，"
            "依家庭收入情形不同。申請窗口是戶籍所在地的鄉（鎮、市、區）公所或社會局（處）。"
        ),
        source_url="https://www.mohw.gov.tw/cp-190-224-1.html",
        source_date="2026-10-07",
        keywords=("老人", "長輩", "長者", "退休", "生活津貼", "中低收入", "低收入", "老年"),
    ),
    DemoWelfare(
        id=6,
        topic_id="work",
        title="職業訓練生活津貼",
        agency="勞動部",
        summary=(
            "非自願離職者經公立就業服務機構安排參加全日制職業訓練，訓練期間可申請生活津貼，"
            "最長 6 個月，按平均月投保薪資 60% 計算，有受扶養家人可再加給。"
            "需在離職後 2 年內辦理求職登記；有工作收入時津貼會停止。"
        ),
        source_url="https://www.mol.gov.tw/1607/1632/1640/62116/",
        source_date="2023-08-18",
        keywords=("工作", "失業", "離職", "資遣", "裁員", "職訓", "職業訓練", "轉職", "找工作", "就業"),
    ),
)


def retrieve(query: str, topic_id: str | None = None, limit: int = MAX_SOURCES) -> list[DemoWelfare]:
    """依關鍵字命中數排序，回傳最多 limit 筆；完全沒命中的不回傳。

    分數未達第一名一半的也不回傳：避免「搬到台北工作，房租很貴」因為一個「工作」
    就把職訓津貼也交給模型，讓來源清單混進沒用到的資料。
    topic_id 只用來在「已經命中」的項目之間加分，不會把沒命中的資料硬塞進來。
    """
    scored: list[tuple[float, int, DemoWelfare]] = []
    for item in DEMO_WELFARES:
        hits = sum(1 for keyword in item.keywords if keyword in query)
        if hits == 0:
            continue
        bonus = 0.5 if topic_id and item.topic_id == topic_id else 0.0
        scored.append((hits + bonus, -item.id, item))
    if not scored:
        return []
    scored.sort(reverse=True)
    threshold = scored[0][0] * RELATIVE_THRESHOLD
    return [item for score, _, item in scored if score >= threshold][:limit]
