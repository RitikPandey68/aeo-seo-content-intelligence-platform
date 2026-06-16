"""
Query Intent Classifier
=======================
Classifies search queries into four intent categories:
  - informational   : User wants to learn something ("what is", "how to", "why")
  - navigational    : User wants to reach a specific site ("login", brand name)
  - transactional   : User wants to buy/do something ("buy", "price", "discount")
  - conversational  : Natural language / AI-style queries ("tell me about", "explain")

Uses rule-based pattern matching with optional OpenAI fallback for edge cases.
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass
from typing import Literal

from config.settings import settings

logger = logging.getLogger(__name__)

IntentType = Literal["informational", "navigational", "transactional", "conversational"]


# ── Intent Patterns ───────────────────────────────────────────────────────────

INFORMATIONAL_PATTERNS = [
    r"\bwhat (is|are|was|were|does|do)\b",
    r"\bhow (to|do|does|can|should|would)\b",
    r"\bwhy (is|are|does|do|did|should)\b",
    r"\bwhen (is|was|did|does)\b",
    r"\bwhere (is|are|can|do)\b",
    r"\bwho (is|are|was|were)\b",
    r"\bwhich (is|are)\b",
    r"\bdefine\b",
    r"\bmeaning of\b",
    r"\bexample(s)? of\b",
    r"\bguide\b",
    r"\btutorial\b",
    r"\blearn\b",
    r"\bexplain\b",
    r"\bvs\b",
    r"\bcomparison\b",
    r"\bdifference between\b",
    r"\bbest (way|practices?|tools?)\b",
    r"\btips\b",
    r"\bhow it works\b",
]

NAVIGATIONAL_PATTERNS = [
    r"\blogin\b",
    r"\bsign ?in\b",
    r"\bsign ?up\b",
    r"\bofficial (site|website|page)\b",
    r"\bhomepage\b",
    r"\bportal\b",
    r"\bdashboard\b",
    r"\baccount\b",
    r"\bapp download\b",
    r"\.com\b",
    r"\.io\b",
    r"\b(facebook|instagram|twitter|linkedin|youtube|github)\b",
]

TRANSACTIONAL_PATTERNS = [
    r"\bbuy\b",
    r"\bpurchase\b",
    r"\border\b",
    r"\bshop\b",
    r"\bdiscount\b",
    r"\bcoupon\b",
    r"\bpromo\b",
    r"\bprice\b",
    r"\bcost\b",
    r"\bcheap\b",
    r"\baffordable\b",
    r"\bdeal\b",
    r"\boffer\b",
    r"\bfree trial\b",
    r"\bsubscri(be|ption)\b",
    r"\bdownload\b",
    r"\binstall\b",
    r"\bget started\b",
    r"\bsign up for\b",
    r"\bnear me\b",
    r"\bhire\b",
    r"\bservice\b",
]

CONVERSATIONAL_PATTERNS = [
    r"\btell me (about|more|how)\b",
    r"\bcan you\b",
    r"\bwould you\b",
    r"\bi (want|need|am looking)\b",
    r"\bhelp me\b",
    r"\bgive me\b",
    r"\bshow me\b",
    r"\bsuggest\b",
    r"\brecommend\b",
    r"\bwhat('s| is) the best\b",
    r"\bsomething like\b",
    r"\bsimilar to\b",
]


# ── Data Model ────────────────────────────────────────────────────────────────

@dataclass
class IntentResult:
    keyword: str
    intent: IntentType
    confidence: float           # 0.0 – 1.0
    matched_patterns: list[str]
    aeo_priority: str           # high | medium | low
    recommended_content_type: str
    recommended_schema: str


# ── Classifier ────────────────────────────────────────────────────────────────

class IntentClassifier:
    """
    Rule-based intent classifier with optional AI fallback.
    Provides AEO priority and content-type recommendations per intent.
    """

    # AEO content recommendations per intent
    CONTENT_MAP = {
        "informational": {
            "aeo_priority": "high",
            "content_type": "In-depth article / How-to guide / FAQ page",
            "schema": "Article, FAQPage, HowTo",
        },
        "navigational": {
            "aeo_priority": "low",
            "content_type": "Brand homepage / Product page / Login page",
            "schema": "WebSite, Organization, BreadcrumbList",
        },
        "transactional": {
            "aeo_priority": "medium",
            "content_type": "Product / Service / Pricing page",
            "schema": "Product, Offer, LocalBusiness",
        },
        "conversational": {
            "aeo_priority": "high",
            "content_type": "Conversational blog / Q&A / Comparison page",
            "schema": "FAQPage, QAPage, Conversation",
        },
    }

    def classify(self, keyword: str) -> IntentResult:
        """Classify a single keyword."""
        kw_lower = keyword.lower().strip()

        # Score each intent category
        scores = {
            "informational":  self._score(kw_lower, INFORMATIONAL_PATTERNS),
            "navigational":   self._score(kw_lower, NAVIGATIONAL_PATTERNS),
            "transactional":  self._score(kw_lower, TRANSACTIONAL_PATTERNS),
            "conversational": self._score(kw_lower, CONVERSATIONAL_PATTERNS),
        }

        best_intent = max(scores, key=lambda k: scores[k]["count"])
        best_score  = scores[best_intent]

        # If no patterns match, default to informational
        if best_score["count"] == 0:
            best_intent = self._ai_classify(keyword)
            matched     = []
            confidence  = 0.5
        else:
            matched    = best_score["matched"]
            total_pats = max(len(INFORMATIONAL_PATTERNS),
                             len(TRANSACTIONAL_PATTERNS))
            confidence = min(1.0, best_score["count"] / 3)

        meta = self.CONTENT_MAP[best_intent]
        return IntentResult(
            keyword=keyword,
            intent=best_intent,
            confidence=round(confidence, 2),
            matched_patterns=matched,
            aeo_priority=meta["aeo_priority"],
            recommended_content_type=meta["content_type"],
            recommended_schema=meta["schema"],
        )

    def classify_batch(self, keywords: list[str]) -> list[IntentResult]:
        return [self.classify(kw) for kw in keywords]

    # ── Internal ──────────────────────────────────────────────────────────────

    def _score(self, text: str, patterns: list[str]) -> dict:
        matched = []
        for pat in patterns:
            if re.search(pat, text, re.IGNORECASE):
                matched.append(pat)
        return {"count": len(matched), "matched": matched}

    def _ai_classify(self, keyword: str) -> IntentType:
        """Fallback: use OpenAI to classify ambiguous queries."""
        if settings.DEMO_MODE or not settings.OPENAI_API_KEY:
            # Heuristic: if it's long (>4 words), it's conversational
            if len(keyword.split()) > 4:
                return "conversational"
            return "informational"

        try:
            import openai
            client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content":
                     "Classify the search query intent. Reply with exactly one word: "
                     "informational, navigational, transactional, or conversational."},
                    {"role": "user", "content": keyword},
                ],
                max_tokens=5,
                temperature=0,
            )
            intent = resp.choices[0].message.content.strip().lower()
            if intent in ("informational", "navigational", "transactional", "conversational"):
                return intent
        except Exception as e:
            logger.error(f"AI classification error: {e}")

        return "informational"

    def get_intent_distribution(self, results: list[IntentResult]) -> dict:
        """Get distribution summary of intents from a batch."""
        dist: dict[str, int] = {
            "informational": 0,
            "navigational": 0,
            "transactional": 0,
            "conversational": 0,
        }
        for r in results:
            dist[r.intent] += 1
        total = len(results) or 1
        return {k: {"count": v, "pct": round(v / total * 100, 1)} for k, v in dist.items()}
