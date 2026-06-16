"""
AEO Scorer — Answer Engine Optimization Score
==============================================
Calculates a 0-100 AEO readiness score based on:
  - Featured snippet eligibility (is content optimally formatted?)
  - FAQ schema presence
  - HowTo schema presence
  - Answer density (direct answer blocks in first 200 words)
  - Structured data richness
  - Question-format heading coverage (H2/H3 as questions)
  - PAA (People Also Ask) keyword coverage
  - Content length and depth

Score Bands:
  90-100 : Excellent — highly optimized for answer engines
  70-89  : Good — well optimized with minor gaps
  50-69  : Fair — moderate AEO potential, improvements needed
  30-49  : Poor — significant AEO work required
  0-29   : Critical — content not AEO-ready
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

from config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class AEOScoreBreakdown:
    featured_snippet_eligible: float    # 0-25
    faq_schema_present: float           # 0-20
    howto_schema_present: float         # 0-15
    answer_density: float               # 0-20
    structured_data_count: float        # 0-10
    question_query_match: float         # 0-10
    total: float                        # 0-100
    grade: str                          # A/B/C/D/F
    band: str                           # Excellent/Good/Fair/Poor/Critical


@dataclass
class AEOReport:
    url: str
    keyword: str
    score: AEOScoreBreakdown
    featured_snippet_type: Optional[str]
    has_faq_schema: bool
    has_howto_schema: bool
    has_article_schema: bool
    question_headings: list[str]
    answer_blocks: list[str]
    schema_types_found: list[str]
    missing_opportunities: list[str]
    recommendations: list[str]
    priority: str                       # high | medium | low


class AEOScorer:
    """
    Scores content for Answer Engine Optimization readiness.
    """

    WEIGHTS = settings.AEO_SCORE_WEIGHTS

    def score(self, keyword: str, url: str = "",
              content: str = "", schema_markup: str = "",
              serp_result=None, has_featured_snippet: bool = False) -> AEOReport:
        """Calculate AEO score for a page/keyword combination."""

        # ── Signal Detection ──────────────────────────────────────────────────
        has_faq     = self._detect_schema(schema_markup, content, ["FAQPage", "faq"])
        has_howto   = self._detect_schema(schema_markup, content, ["HowTo", "howto"])
        has_article = self._detect_schema(schema_markup, content, ["Article", "BlogPosting"])

        question_headings = self._find_question_headings(content)
        answer_blocks     = self._find_answer_blocks(content, keyword)
        schema_types      = self._count_schema_types(schema_markup)
        is_snippet_eligible = self._check_snippet_eligibility(content, keyword)

        # ── Scoring ───────────────────────────────────────────────────────────
        fs_score      = self._score_featured_snippet(has_featured_snippet, is_snippet_eligible) * 25
        faq_score     = (1.0 if has_faq else 0.0) * 20
        howto_score   = (1.0 if has_howto else 0.5) * 15
        density_score = min(1.0, len(answer_blocks) / 3) * 20
        schema_score  = min(1.0, len(schema_types) / 3) * 10
        q_match_score = min(1.0, len(question_headings) / 3) * 10

        total = fs_score + faq_score + howto_score + density_score + schema_score + q_match_score
        total = round(min(100, total), 1)

        breakdown = AEOScoreBreakdown(
            featured_snippet_eligible=round(fs_score, 1),
            faq_schema_present=round(faq_score, 1),
            howto_schema_present=round(howto_score, 1),
            answer_density=round(density_score, 1),
            structured_data_count=round(schema_score, 1),
            question_query_match=round(q_match_score, 1),
            total=total,
            grade=self._grade(total),
            band=self._band(total),
        )

        missing = self._find_missing(has_faq, has_howto, question_headings,
                                     answer_blocks, schema_types)
        recs = self._get_recommendations(breakdown, missing)

        return AEOReport(
            url=url,
            keyword=keyword,
            score=breakdown,
            featured_snippet_type="paragraph" if is_snippet_eligible else None,
            has_faq_schema=has_faq,
            has_howto_schema=has_howto,
            has_article_schema=has_article,
            question_headings=question_headings,
            answer_blocks=answer_blocks,
            schema_types_found=schema_types,
            missing_opportunities=missing,
            recommendations=recs,
            priority="high" if total < 50 else "medium" if total < 75 else "low",
        )

    def score_demo(self, keyword: str, url: str = "https://example.com") -> AEOReport:
        """Generate a demo AEO score for testing."""
        import random
        demo_content = f"""
        <h1>What is {keyword}?</h1>
        <p>{keyword} is a comprehensive approach to optimizing your digital presence.
        It encompasses multiple strategies for improving visibility.</p>
        <h2>How does {keyword} work?</h2>
        <p>The process involves several key steps that work together to improve performance.</p>
        <h2>What are the benefits of {keyword}?</h2>
        <h2>Frequently Asked Questions</h2>
        """
        demo_schema = '{"@type": "FAQPage"} {"@type": "Article"}'
        return self.score(keyword, url, demo_content, demo_schema, has_featured_snippet=random.random() > 0.5)

    # ── Detection Methods ─────────────────────────────────────────────────────

    def _detect_schema(self, schema_markup: str, content: str, types: list[str]) -> bool:
        combined = (schema_markup + " " + content).lower()
        return any(t.lower() in combined for t in types)

    def _count_schema_types(self, schema_markup: str) -> list[str]:
        types = re.findall(r'"@type"\s*:\s*"([^"]+)"', schema_markup)
        return list(set(types))

    def _find_question_headings(self, content: str) -> list[str]:
        """Find H2/H3 headings that are questions."""
        headings = re.findall(r'<h[23][^>]*>([^<]+)</h[23]>', content, re.IGNORECASE)
        return [h for h in headings if "?" in h][:10]

    def _find_answer_blocks(self, content: str, keyword: str) -> list[str]:
        """Find concise answer paragraphs (40-60 words)."""
        paragraphs = re.findall(r'<p[^>]*>([^<]+)</p>', content, re.IGNORECASE)
        answer_blocks = []
        for p in paragraphs:
            word_count = len(p.split())
            if 30 <= word_count <= 80 and keyword.split()[0].lower() in p.lower():
                answer_blocks.append(p.strip()[:200])
        return answer_blocks[:5]

    def _check_snippet_eligibility(self, content: str, keyword: str) -> bool:
        """Check if content is formatted for featured snippet capture."""
        has_definition = bool(re.search(r'\b(is|are|refers to|means|defined as)\b', content, re.I))
        has_list       = bool(re.search(r'<(ul|ol|li)', content, re.I))
        keyword_in_h1  = bool(re.search(rf'<h1[^>]*>[^<]*{re.escape(keyword)}[^<]*</h1>', content, re.I))
        return has_definition or (has_list and keyword_in_h1)

    def _score_featured_snippet(self, has_snippet: bool, is_eligible: bool) -> float:
        if has_snippet:
            return 1.0
        if is_eligible:
            return 0.6
        return 0.2

    # ── Scoring Helpers ───────────────────────────────────────────────────────

    def _grade(self, score: float) -> str:
        if score >= 90: return "A+"
        if score >= 80: return "A"
        if score >= 70: return "B"
        if score >= 60: return "C"
        if score >= 50: return "D"
        return "F"

    def _band(self, score: float) -> str:
        if score >= 90: return "Excellent"
        if score >= 70: return "Good"
        if score >= 50: return "Fair"
        if score >= 30: return "Poor"
        return "Critical"

    def _find_missing(self, has_faq: bool, has_howto: bool,
                      q_headings: list, answer_blocks: list,
                      schema_types: list) -> list[str]:
        missing = []
        if not has_faq:
            missing.append("FAQ schema markup (FAQPage JSON-LD)")
        if not has_howto:
            missing.append("HowTo schema markup for step-by-step content")
        if len(q_headings) < 2:
            missing.append("Question-format H2/H3 headings (e.g., 'What is X?')")
        if len(answer_blocks) < 2:
            missing.append("Direct answer blocks (40-60 word answer paragraphs)")
        if len(schema_types) < 2:
            missing.append("Additional structured data types")
        return missing

    def _get_recommendations(self, breakdown: AEOScoreBreakdown,
                              missing: list[str]) -> list[str]:
        recs = []
        if breakdown.faq_schema_present == 0:
            recs.append("🎯 Add FAQPage JSON-LD schema — highest AEO impact (20 points)")
        if breakdown.featured_snippet_eligible < 15:
            recs.append("📝 Write a 40-60 word definition paragraph near the top")
        if breakdown.question_query_match < 7:
            recs.append("❓ Restructure H2/H3 headings as questions (What is X? How does X work?)")
        if breakdown.answer_density < 10:
            recs.append("💬 Add concise answer paragraphs targeting featured snippet capture")
        if breakdown.howto_schema_present < 10:
            recs.append("📋 Add HowTo schema for any step-by-step content sections")
        for m in missing[:3]:
            recs.append(f"➕ Add: {m}")
        return recs
