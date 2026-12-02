"""Contract review workflow built on the local statute cache."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from .review_rules import DEFAULT_REVIEW_RULES
from .review_rules import ReviewRule
from .review_rules import RuleHit
from .review_rules import load_llm_checklist
from .review_rules import risk_theme_citations
from .review_rules import triggered_rules
from .statute_cache import contract_type_labels
from .statute_lookup import StatuteLookupService
from .statute_tools import StatuteRetrievalTool
from .statutes import StatuteArticle

if TYPE_CHECKING:
    from .llm import LLMProvider, ModelConfig

# Contract types come from contract_scope_seed.json, the one place they are listed.
CONTRACT_TYPE_LABELS = {**contract_type_labels(), "unknown": "無法判斷"}
CONTRACT_TYPES = tuple(contract_type_labels())

REVIEW_PERSPECTIVE_LABELS = {
    "neutral": "中立審查",
    "party_a": "甲方立場",
    "party_b": "乙方立場",
}

CONTRACT_TYPE_KEYWORDS = {
    "labor": ("雇主", "勞工", "薪資", "工資", "加班", "工作時間", "職務", "離職"),
    "lease": ("出租人", "承租人", "租金", "押金", "租賃", "房屋", "修繕", "租期"),
    "sale": ("買方", "賣方", "價金", "標的物", "交付", "驗收", "瑕疵", "保固"),
    # Distinctive party names and terms only: 報酬, 驗收 and 承攬 also appear in
    # other types (承攬 shows up in labor contracts that disguise employment).
    "work": ("承攬人", "定作人", "承攬契約", "完工", "工程款", "工作物", "委託製作"),
    "mandate": ("委任人", "受任人", "委任契約", "委任事務", "顧問費", "代辦"),
    "loan": ("借款人", "貸與人", "借用人", "出借人", "借款", "借貸", "本金", "清償"),
}

# Party names decide the type when shared words tie: a 承攬 contract also says
# 交付, 驗收 and 保固. Each party name found counts PARTY_WEIGHT keywords.
CONTRACT_TYPE_PARTIES = {
    "labor": ("雇主", "勞工", "僱用人", "受僱人"),
    "lease": ("出租人", "承租人"),
    "sale": ("買方", "賣方", "出賣人", "買受人"),
    "work": ("承攬人", "定作人"),
    "mandate": ("委任人", "受任人"),
    "loan": ("借款人", "貸與人", "借用人", "出借人"),
}
PARTY_WEIGHT = 3

REQUIRED_KEYWORDS = {
    "sale": {
        "標的物": ("標的", "商品", "貨物"),
        "價金或付款方式": ("價金", "付款", "款項"),
        "交付或驗收": ("交付", "交貨", "驗收"),
        "瑕疵或保固責任": ("瑕疵", "保固", "退換"),
        "終止或解除": ("終止", "解除"),
    },
    "labor": {
        "職稱或工作內容": ("職稱", "職務", "工作內容"),
        "工作地點": ("工作地點", "地點"),
        "工時或休假": ("工時", "工作時間", "休假", "例假"),
        "薪資或加班費": ("薪資", "工資", "加班費"),
        "離職或終止": ("離職", "終止", "資遣"),
    },
    "lease": {
        "租賃標的": ("房屋", "租賃物", "地址"),
        "租金": ("租金", "租費"),
        "押金": ("押金", "保證金"),
        "修繕責任": ("修繕", "維修"),
        "租期或終止": ("租期", "終止", "期限"),
    },
    "work": {
        "工作內容或成果": ("工作內容", "工作項目", "成果", "規格", "工程"),
        "報酬": ("報酬", "價金", "工程款", "費用"),
        "完成期限": ("完成", "完工", "交付", "期限"),
        "驗收或瑕疵": ("驗收", "瑕疵", "保固", "修補"),
        "終止或解除": ("終止", "解除"),
    },
    "mandate": {
        "委任事務": ("委任事務", "委任範圍", "服務內容", "處理事項", "委任事項"),
        "報酬": ("報酬", "顧問費", "服務費", "費用"),
        "報告": ("報告", "回報", "進度"),
        "終止": ("終止", "解除"),
    },
    "loan": {
        "借款金額": ("借款金額", "本金", "借款新臺幣", "借款"),
        "利息": ("利息", "利率", "年息", "無息"),
        "清償期限": ("清償", "還款", "償還", "返還"),
        "遲延或違約": ("遲延", "違約", "逾期"),
    },
}

TOPIC_LABELS = {
    "penalty": "違約金與賠償",
    "termination": "終止與解除",
    "standard_terms": "定型化條款",
    "warranty": "瑕疵與保固",
    "working_hours": "工時與加班",
    "wage": "薪資",
    "repair": "修繕",
    "rent": "租金與押金",
}

CONFIDENCE_LABELS = {
    "high": "高（已指定合約類型）",
    "low": "低（未指定合約類型，未比對必要條款）",
}

TOPIC_KEYWORDS = {
    "penalty": ("違約金", "賠償"),
    "termination": ("終止", "解除", "離職", "資遣"),
    "standard_terms": ("定型化", "不得異議", "概不負責"),
    "warranty": ("瑕疵", "保固", "退換"),
    "working_hours": ("工時", "工作時間", "加班"),
    "wage": ("薪資", "工資", "加班費"),
    "repair": ("修繕", "維修"),
    "rent": ("租金", "押金"),
}

# Public rule constants are derived from seed data so tests and callers keep the
# same import surface while review rules can also be stored in SQLite.
RISK_THEME_CITATIONS = risk_theme_citations(DEFAULT_REVIEW_RULES)


@dataclass(frozen=True)
class RiskFinding:
    """One matched review rule: the clause that triggered it and its own legal basis."""

    rule_id: str
    theme: str
    level: str
    clause_excerpt: str
    articles: tuple[StatuteArticle, ...]
    suggestion: str
    basis_note: str = ""
    # The model decides whether this is a risk (see ReviewRule.llm_review).
    llm_review: bool = False

    @property
    def citations(self) -> str:
        if not self.articles:
            return "本地快取未命中規則所列法條，需人工補查"
        return "、".join(article.citation for article in self.articles)


@dataclass(frozen=True)
class ReviewContext:
    contract_text: str
    contract_type: str
    confidence: str
    related_articles: tuple[StatuteArticle, ...]
    missing_items: tuple[str, ...]
    focus_topics: tuple[str, ...]
    risk_level: str
    risk_reasons: tuple[str, ...]
    risk_themes: tuple[str, ...]
    prompt: str
    model_config: "ModelConfig"
    contract_mode: str = "unknown"
    extracted_keywords: tuple[str, ...] = ()
    candidate_articles: tuple[dict, ...] = ()
    review_perspective: str = "neutral"
    risk_findings: tuple[RiskFinding, ...] = ()
    # Items the rules cannot judge from wording; the model checks them.
    llm_checklist: tuple[str, ...] = ()
    # risk_level counts every rule hit. This is the level when the model judges
    # every llm_review finding to be low risk; the model's answer lies between.
    risk_level_without_llm_review: str = ""

    @property
    def contract_type_label(self) -> str:
        return CONTRACT_TYPE_LABELS.get(self.contract_type, self.contract_type)

    @property
    def confidence_label(self) -> str:
        return CONFIDENCE_LABELS.get(self.confidence, self.confidence)

    @property
    def focus_topic_labels(self) -> tuple[str, ...]:
        """Chinese names for focus_topics; the codes stay for statute topic search."""
        return tuple(TOPIC_LABELS.get(topic, topic) for topic in self.focus_topics)

    @property
    def review_perspective_label(self) -> str:
        return REVIEW_PERSPECTIVE_LABELS.get(
            self.review_perspective,
            self.review_perspective,
        )


@dataclass(frozen=True)
class ContractReviewService:
    statute_lookup: StatuteLookupService = field(default_factory=StatuteLookupService)

    def initialize(self) -> None:
        self.statute_lookup.initialize()

    def build_context(
        self,
        contract_text: str,
        contract_type: str | None = None,
        review_perspective: str = "neutral",
    ) -> ReviewContext:
        # Retrieval and the LLM read this text too, not only the rules.
        normalized = strip_frontmatter(contract_text.strip()).strip()
        detected_type = contract_type or "unknown"
        confidence = "high" if contract_type else "low"
        focus_topics = detect_focus_topics(normalized)
        missing_items = detect_missing_items(normalized, detected_type)
        retrieval_tool = StatuteRetrievalTool(self.statute_lookup)
        candidate_result = retrieval_tool.retrieve_candidate_articles(
            normalized,
            contract_mode=None if detected_type == "unknown" else detected_type,
            limit=12,
        )
        review_rules = self.statute_lookup.cache.list_review_rules() or DEFAULT_REVIEW_RULES
        risk_level, risk_reasons = estimate_risk_level(
            normalized, detected_type, missing_items, review_rules
        )
        level_without_llm_review, _ = estimate_risk_level(
            normalized,
            detected_type,
            missing_items,
            [rule for rule in review_rules if not rule.llm_review],
        )
        risk_themes = detect_risk_themes(normalized, review_rules, detected_type)
        risk_findings = detect_risk_findings(
            normalized, review_rules, self.statute_lookup, detected_type
        )
        articles = collect_related_articles(
            self.statute_lookup,
            detected_type,
            focus_topics,
            risk_themes,
            risk_theme_citations(review_rules),
            candidate_result.get("articles", []),
            [article for finding in risk_findings for article in finding.articles],
        )

        from .llm import REPORT_SYSTEM_PROMPT, ModelConfig

        return ReviewContext(
            contract_text=normalized,
            contract_type=detected_type,
            confidence=confidence,
            related_articles=tuple(articles),
            missing_items=tuple(missing_items),
            focus_topics=tuple(focus_topics),
            risk_level=risk_level,
            risk_reasons=tuple(risk_reasons),
            risk_themes=tuple(risk_themes),
            prompt=REPORT_SYSTEM_PROMPT,
            model_config=ModelConfig(),
            contract_mode=detected_type,
            extracted_keywords=tuple(candidate_result.get("keywords", [])),
            candidate_articles=tuple(candidate_result.get("articles", [])),
            review_perspective=review_perspective,
            risk_findings=tuple(risk_findings),
            llm_checklist=load_llm_checklist(detected_type),
            risk_level_without_llm_review=level_without_llm_review,
        )

    def generate_markdown_report(
        self,
        contract_text: str,
        contract_type: str | None = None,
        review_perspective: str = "neutral",
        llm_provider: "LLMProvider | None" = None,
        model_config: "ModelConfig | None" = None,
    ) -> str:
        from .llm import NoopLLMProvider

        context = self.build_context(
            contract_text,
            contract_type=contract_type,
            review_perspective=review_perspective,
        )
        if model_config is not None:
            context = replace(context, model_config=model_config)
        provider = llm_provider or NoopLLMProvider(model_config=context.model_config)
        return provider.generate_report(context)


def classify_contract_type(contract_text: str) -> str:
    contract_text = strip_frontmatter(contract_text)
    scores = {
        contract_type: sum(1 for keyword in keywords if keyword in contract_text)
        + PARTY_WEIGHT
        * sum(1 for party in CONTRACT_TYPE_PARTIES[contract_type] if party in contract_text)
        for contract_type, keywords in CONTRACT_TYPE_KEYWORDS.items()
    }
    best_type, best_score = max(scores.items(), key=lambda item: item[1])
    return best_type if best_score > 0 else "unknown"


def detect_focus_topics(contract_text: str) -> list[str]:
    contract_text = strip_frontmatter(contract_text)
    return [
        topic
        for topic, keywords in TOPIC_KEYWORDS.items()
        if any(keyword in contract_text for keyword in keywords)
    ]


def detect_missing_items(contract_text: str, contract_type: str) -> list[str]:
    contract_text = strip_frontmatter(contract_text)
    required = REQUIRED_KEYWORDS.get(contract_type, {})
    return [
        item
        for item, keywords in required.items()
        if not any(keyword in contract_text for keyword in keywords)
    ]


def _rule_hits(
    contract_text: str, rules: list[ReviewRule] | None, contract_type: str | None
) -> list[RuleHit]:
    """Rules triggered by the whole contract (frontmatter removed)."""
    return triggered_rules(
        strip_frontmatter(contract_text), rules or DEFAULT_REVIEW_RULES, contract_type
    )


HIGH_RISK_MIN_RULES = 3


def estimate_risk_level(
    contract_text: str,
    contract_type: str,
    missing_items: list[str],
    rules: list[ReviewRule] | None = None,
) -> tuple[str, list[str]]:
    """High risk takes HIGH_RISK_MIN_RULES distinct high-risk rules; one or two
    make the contract medium risk (each still listed as a reason)."""
    hits = _rule_hits(contract_text, rules, contract_type)
    high = [hit.rule.risk_theme for hit in hits if hit.rule.risk_level == "高風險"]
    medium = [hit.rule.risk_theme for hit in hits if hit.rule.risk_level == "中風險"]
    if len(high) >= HIGH_RISK_MIN_RULES:
        return "高風險", high
    if high or medium:
        return "中風險", high + medium

    if len(missing_items) >= 3:
        return "中風險", ["多個必要條款未以關鍵字明確呈現"]

    return "低風險", ["無明顯高風險；仍應人工複核"]


def detect_risk_themes(
    contract_text: str,
    rules: list[ReviewRule] | None = None,
    contract_type: str | None = None,
) -> list[str]:
    themes = [hit.rule.risk_theme for hit in _rule_hits(contract_text, rules, contract_type)]
    return themes or ["無明顯高風險；仍應人工複核"]


MISSING_EXCERPT = "（合約中未見相關約定）"


def detect_risk_findings(
    contract_text: str,
    rules: list[ReviewRule],
    statute_lookup: StatuteLookupService,
    contract_type: str | None = None,
) -> list[RiskFinding]:
    """Pair every triggered rule with the clause that triggered it and its own articles.

    Order follows risk_themes (rule order), so the two lists line up. Articles
    come only from the rule's legal_basis, never from another rule's position.
    A "missing" rule has no clause; its excerpt says so.
    """
    text = strip_frontmatter(contract_text)
    findings: list[RiskFinding] = []
    for hit in _rule_hits(contract_text, rules, contract_type):
        rule = hit.rule
        articles = []
        for law_name, article_no in rule.legal_basis:
            result = statute_lookup.lookup(law_name, article_no, allow_live_query=False)
            if result.article is not None:
                articles.append(result.article)
        excerpt = (
            clause_excerpt(text, hit.match.start(), hit.match.end())
            if hit.match is not None
            else MISSING_EXCERPT
        )
        findings.append(
            RiskFinding(
                rule_id=rule.rule_id,
                theme=rule.risk_theme,
                level=rule.risk_level,
                clause_excerpt=excerpt,
                articles=tuple(articles),
                suggestion=rule.suggestion,
                basis_note=rule.basis_note,
                llm_review=rule.llm_review,
            )
        )
    return findings


_SENTENCE_BREAKS = "。；;\n"


def clause_excerpt(text: str, start: int, end: int, max_length: int = 120) -> str:
    """Return the sentence around a match; long sentences are trimmed around it."""
    left = max(text.rfind(mark, 0, start) for mark in _SENTENCE_BREAKS) + 1
    right_candidates = [text.find(mark, end) for mark in _SENTENCE_BREAKS]
    right = min((index for index in right_candidates if index != -1), default=len(text))
    sentence = text[left : right + 1].strip()
    if len(sentence) <= max_length:
        return sentence
    offset = start - left - (len(text[left:start]) - len(text[left:start].lstrip()))
    half = max_length // 2
    begin = max(0, offset - half)
    excerpt = sentence[begin : begin + max_length]
    return ("…" if begin > 0 else "") + excerpt + ("…" if begin + max_length < len(sentence) else "")


# A leading YAML header (`---` / `key: value` lines / `---`), as in the testpack
# files whose header holds the expected answer. The first line inside must look
# like a YAML key, so a contract that merely opens with a `---` rule keeps its text.
_FRONTMATTER_RE = re.compile(
    r"\A﻿?---[ \t]*\r?\n[A-Za-z_][\w-]*[ \t]*:.*?\r?\n---[ \t]*(?:\r?\n|\Z)", re.S
)


def strip_frontmatter(contract_text: str) -> str:
    return _FRONTMATTER_RE.sub("", contract_text, count=1)


RELATED_ARTICLE_LIMIT = 8


def collect_related_articles(
    statute_lookup: StatuteLookupService,
    contract_type: str,
    topics: list[str],
    risk_themes: list[str] | None = None,
    citation_map: dict[str, tuple[tuple[str, str], ...]] | None = None,
    candidate_articles: list[dict] | None = None,
    finding_articles: list[StatuteArticle] | None = None,
) -> list[StatuteArticle]:
    """finding_articles: the triggered rules' own legal basis. With the theme
    citations they are the required articles, kept in full."""
    seen: set[tuple[str, str]] = set()
    articles: list[StatuteArticle] = []
    citations = citation_map or RISK_THEME_CITATIONS

    for article in finding_articles or []:
        key = (article.law_name, article.article_no)
        if key not in seen:
            seen.add(key)
            articles.append(article)

    for theme in risk_themes or []:
        for law_name, article_no in citations.get(theme, ()):
            result = statute_lookup.lookup(law_name, article_no, allow_live_query=False)
            if result.article is None:
                continue
            key = (result.article.law_name, result.article.article_no)
            if key not in seen:
                seen.add(key)
                articles.append(result.article)
    required_count = len(articles)

    for topic in topics:
        for article in statute_lookup.search_by_contract_and_topic(contract_type, topic):
            key = (article.law_name, article.article_no)
            if key not in seen:
                seen.add(key)
                articles.append(article)

    for candidate in candidate_articles or []:
        law_name = str(candidate.get("law_name", ""))
        article_no = str(candidate.get("article_no", ""))
        result = statute_lookup.lookup(law_name, article_no, allow_live_query=False)
        if result.article is None:
            continue
        key = (result.article.law_name, result.article.article_no)
        if key not in seen:
            seen.add(key)
            articles.append(result.article)

    if len(articles) < 5:
        for article in statute_lookup.search_by_contract_type(contract_type):
            key = (article.law_name, article.article_no)
            if key not in seen:
                seen.add(key)
                articles.append(article)
            if len(articles) >= RELATED_ARTICLE_LIMIT:
                break

    # Articles cited by triggered rules come first and are never cut: the prompt
    # asks the model to cite each finding's own articles, so their text must be
    # there. Only the supplementary articles after them share the limit.
    return articles[: max(RELATED_ARTICLE_LIMIT, required_count)]
