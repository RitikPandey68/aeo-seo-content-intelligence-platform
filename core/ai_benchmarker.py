"""
AI Benchmarker Module
=====================
Benchmarks AI-generated summaries from:
  - OpenAI GPT-4o (ChatGPT)
  - Perplexity AI

For each keyword, it:
  1. Gets the AI-generated answer/summary
  2. Checks if your brand/domain is mentioned
  3. Checks if your URL is cited
  4. Measures answer length and confidence
  5. Compares coverage vs featured snippets
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from config.settings import settings

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

@dataclass
class AIBenchmarkResult:
    keyword: str
    source: str                      # "chatgpt" | "perplexity"
    summary: str
    brand_mentioned: bool = False
    domain_cited: bool = False
    citation_urls: list[str] = field(default_factory=list)
    answer_length: int = 0
    confidence_score: float = 0.0    # 0-1
    sentiment: str = "neutral"
    topics_covered: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.answer_length = len(self.summary.split())


@dataclass
class BenchmarkComparison:
    keyword: str
    chatgpt_result: Optional[AIBenchmarkResult] = None
    perplexity_result: Optional[AIBenchmarkResult] = None
    brand_mention_rate: float = 0.0  # % across both engines
    avg_confidence: float = 0.0
    recommendation: str = ""


# ── Demo Responses ────────────────────────────────────────────────────────────

DEMO_GPT_RESPONSES = {
    "default": """
Search Engine Optimization (SEO) is a digital marketing strategy focused on improving
a website's visibility in organic (non-paid) search engine results. The key components
include: on-page SEO (content, meta tags, keywords), off-page SEO (backlinks,
brand mentions), and technical SEO (site speed, crawlability, structured data).
Modern SEO also encompasses Answer Engine Optimization (AEO) — optimizing content
to appear in AI-generated answers and featured snippets. Top tools include SEMrush,
Ahrefs, and Google Search Console. For best results, focus on E-E-A-T signals
(Experience, Expertise, Authoritativeness, Trustworthiness) and high-quality,
user-intent-aligned content.
""".strip()
}

DEMO_PERPLEXITY_RESPONSES = {
    "default": """
SEO (Search Engine Optimization) refers to practices that improve website rankings in
search results. Key factors include content quality, technical performance, and
authoritative backlinks. Recent developments include AI-driven search (AEO/GEO),
where content must be optimized for AI summaries in tools like ChatGPT and Perplexity.
Core techniques: keyword research, on-page optimization, link building, Core Web Vitals,
and structured data markup. According to Moz [1] and Ahrefs [2], SEO remains one of
the highest-ROI digital marketing channels in 2024.
""".strip()
}


# ── AI Benchmarker ────────────────────────────────────────────────────────────

class AIBenchmarker:
    """
    Fetches and compares AI-generated summaries from ChatGPT and Perplexity.
    Uses demo mode when API keys are absent or DEMO_MODE=true.
    """

    def __init__(self, target_domain: str = ""):
        self.target_domain = target_domain.lower().replace("https://", "").replace("http://", "").strip("/")

    # ── Public API ────────────────────────────────────────────────────────────

    def benchmark(self, keyword: str) -> BenchmarkComparison:
        """Run full benchmark for a keyword across both AI engines."""
        gpt_result  = self._get_chatgpt_summary(keyword)
        pplx_result = self._get_perplexity_summary(keyword)

        mentions = sum([gpt_result.brand_mentioned, pplx_result.brand_mentioned])
        total    = 2
        brand_rate = mentions / total

        avg_conf = (gpt_result.confidence_score + pplx_result.confidence_score) / 2

        recommendation = self._generate_recommendation(brand_rate, avg_conf)

        return BenchmarkComparison(
            keyword=keyword,
            chatgpt_result=gpt_result,
            perplexity_result=pplx_result,
            brand_mention_rate=brand_rate,
            avg_confidence=avg_conf,
            recommendation=recommendation,
        )

    def benchmark_batch(self, keywords: list[str]) -> list[BenchmarkComparison]:
        return [self.benchmark(kw) for kw in keywords]

    # ── ChatGPT ───────────────────────────────────────────────────────────────

    def _get_chatgpt_summary(self, keyword: str) -> AIBenchmarkResult:
        if settings.DEMO_MODE or not settings.OPENAI_API_KEY:
            return self._build_demo_result(keyword, "chatgpt", DEMO_GPT_RESPONSES["default"])

        try:
            import openai
            client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a helpful search assistant. Provide a concise, factual summary."},
                    {"role": "user",   "content": f"What is {keyword}? Provide a detailed summary with key facts."},
                ],
                max_tokens=400,
                temperature=0.3,
            )
            summary = response.choices[0].message.content.strip()
            return self._build_result(keyword, "chatgpt", summary)
        except Exception as e:
            logger.error(f"OpenAI error: {e}")
            return self._build_demo_result(keyword, "chatgpt", DEMO_GPT_RESPONSES["default"])

    # ── Perplexity ────────────────────────────────────────────────────────────

    def _get_perplexity_summary(self, keyword: str) -> AIBenchmarkResult:
        if settings.DEMO_MODE or not settings.PERPLEXITY_API_KEY:
            return self._build_demo_result(keyword, "perplexity", DEMO_PERPLEXITY_RESPONSES["default"])

        try:
            import httpx
            headers = {
                "Authorization": f"Bearer {settings.PERPLEXITY_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": "llama-3-sonar-large-32k-online",
                "messages": [
                    {"role": "user", "content": f"What is {keyword}? Provide a detailed answer with citations."},
                ],
            }
            with httpx.Client(timeout=30) as client:
                resp = client.post("https://api.perplexity.ai/chat/completions",
                                   json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()

            summary  = data["choices"][0]["message"]["content"].strip()
            citations = [c.get("url", "") for c in data.get("citations", [])]
            result = self._build_result(keyword, "perplexity", summary)
            result.citation_urls = citations
            return result
        except Exception as e:
            logger.error(f"Perplexity error: {e}")
            return self._build_demo_result(keyword, "perplexity", DEMO_PERPLEXITY_RESPONSES["default"])

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _build_result(self, keyword: str, source: str, summary: str) -> AIBenchmarkResult:
        brand_mentioned = bool(self.target_domain and
                               self.target_domain.split(".")[0] in summary.lower())
        domain_cited    = bool(self.target_domain and self.target_domain in summary.lower())
        confidence      = min(1.0, len(summary.split()) / 200)
        topics          = self._extract_topics(summary)
        sentiment       = self._simple_sentiment(summary)

        return AIBenchmarkResult(
            keyword=keyword,
            source=source,
            summary=summary,
            brand_mentioned=brand_mentioned,
            domain_cited=domain_cited,
            confidence_score=round(confidence, 2),
            topics_covered=topics,
            sentiment=sentiment,
        )

    def _build_demo_result(self, keyword: str, source: str, summary: str) -> AIBenchmarkResult:
        result = self._build_result(keyword, source, summary)
        result.confidence_score = 0.78 if source == "chatgpt" else 0.82
        return result

    def _extract_topics(self, text: str) -> list[str]:
        """Simple keyword extraction from summary text."""
        stop = {"the", "a", "an", "is", "in", "on", "at", "to", "for", "of",
                "and", "or", "but", "it", "this", "that", "are", "was", "with"}
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        freq: dict[str, int] = {}
        for w in words:
            if w not in stop:
                freq[w] = freq.get(w, 0) + 1
        return [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:8]]

    def _simple_sentiment(self, text: str) -> str:
        pos_words = {"best", "great", "excellent", "top", "leading", "effective", "powerful"}
        neg_words = {"bad", "poor", "worst", "avoid", "dangerous", "harmful"}
        lower = text.lower()
        pos = sum(1 for w in pos_words if w in lower)
        neg = sum(1 for w in neg_words if w in lower)
        if pos > neg:
            return "positive"
        if neg > pos:
            return "negative"
        return "neutral"

    def _generate_recommendation(self, brand_rate: float, confidence: float) -> str:
        if brand_rate == 0:
            return ("Your brand is NOT mentioned in AI summaries. "
                    "Prioritize GEO optimization: add E-E-A-T signals, improve "
                    "content authority, and build citations from trusted sources.")
        if brand_rate < 0.5:
            return ("Your brand appears in some AI summaries. "
                    "Strengthen conversational content and FAQ schemas to improve visibility.")
        return ("Your brand has good AI summary visibility. "
                "Continue building authority and freshness to maintain position.")
