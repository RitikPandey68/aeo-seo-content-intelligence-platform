"""
GEO Scorer — Generative Engine Optimization Score
==================================================
Calculates a 0-100 GEO content readiness score measuring
how likely content is to be cited by AI answer engines
(ChatGPT, Perplexity, Gemini, Claude, etc.)

Signals scored:
  - AI citation probability (brand mention in AI responses)
  - Conversational query readiness (natural language format)
  - E-E-A-T signals (Experience, Expertise, Authoritativeness, Trustworthiness)
  - Content freshness (recency of publication/update)
  - Brand mention visibility (across web + AI responses)
  - Source credibility signals (citations, statistics, research)
  - Content comprehensiveness vs AI training data

Score Bands:
  85-100 : AI-Ready — highly likely to be cited by AI engines
  65-84  : Good — solid GEO optimization with room to grow
  45-64  : Developing — moderate AI visibility
  25-44  : Poor — significant GEO work required
  0-24   : Not AI-Ready — content unlikely to appear in AI answers
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

from config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class GEOScoreBreakdown:
    ai_citation_probability: float      # 0-30
    conversational_readiness: float     # 0-25
    eeat_signals: float                 # 0-20
    content_freshness: float            # 0-15
    brand_mention_visibility: float     # 0-10
    total: float                        # 0-100
    grade: str
    band: str


@dataclass
class GEOReport:
    url: str
    keyword: str
    score: GEOScoreBreakdown
    eeat_signals_found: list[str]
    conversational_phrases: list[str]
    citation_signals: list[str]
    freshness_indicators: list[str]
    ai_mention_rate: float              # % of AI responses mentioning brand
    missing_signals: list[str]
    recommendations: list[str]
    competitor_ai_visibility: list[dict]


class GEOScorer:
    """
    Scores content for Generative Engine Optimization (GEO) readiness.
    """

    WEIGHTS = settings.GEO_SCORE_WEIGHTS

    # E-E-A-T signal patterns
    EEAT_PATTERNS = {
        "author_bio":           [r"<[^>]*author[^>]*>", r"written by", r"about the author"],
        "expert_credentials":   [r"phd|md|mba|professor|expert|specialist|certified", r"years of experience"],
        "citations":            [r"according to", r"research shows", r"study by", r"source:", r"\[\d+\]"],
        "statistics":           [r"\d+%", r"\d+ percent", r"survey of \d+", r"\d+ (users|customers|companies)"],
        "publication_date":     [r"published|updated|last modified|date:", r"\d{4}"],
        "organization_authority": [r"featured in|as seen in|award|recognized|certified"],
    }

    # Conversational content patterns (AI-friendly)
    CONVERSATIONAL_PATTERNS = [
        r"\byou (can|should|might|may|need to)\b",
        r"\blet('s| us)\b",
        r"\bhere('s| is)\b",
        r"\bthink of it (as|like)\b",
        r"\bin other words\b",
        r"\bsimply put\b",
        r"\bfor example\b",
        r"\bsuch as\b",
        r"\bthink about\b",
        r"\bimagine\b",
    ]

    def score(self, keyword: str, url: str = "",
              content: str = "", brand_name: str = "",
              ai_mention_rate: float = 0.0,
              publication_date: Optional[str] = None) -> GEOReport:
        """Calculate GEO score for a page."""

        # ── Signal Detection ──────────────────────────────────────────────────
        eeat_signals     = self._detect_eeat(content)
        conv_phrases     = self._detect_conversational(content)
        citation_signals = self._detect_citations(content)
        freshness_ind    = self._detect_freshness(content, publication_date)

        # ── Scoring ───────────────────────────────────────────────────────────
        citation_score  = self._score_citation_prob(ai_mention_rate, citation_signals) * 30
        conv_score      = min(1.0, len(conv_phrases) / 5) * 25
        eeat_score      = min(1.0, len(eeat_signals) / 4) * 20
        freshness_score = self._score_freshness(freshness_ind, publication_date) * 15
        brand_score     = min(1.0, ai_mention_rate * 2) * 10

        total = citation_score + conv_score + eeat_score + freshness_score + brand_score
        total = round(min(100, total), 1)

        breakdown = GEOScoreBreakdown(
            ai_citation_probability=round(citation_score, 1),
            conversational_readiness=round(conv_score, 1),
            eeat_signals=round(eeat_score, 1),
            content_freshness=round(freshness_score, 1),
            brand_mention_visibility=round(brand_score, 1),
            total=total,
            grade=self._grade(total),
            band=self._band(total),
        )

        missing  = self._find_missing(eeat_signals, conv_phrases, citation_signals, freshness_ind)
        recs     = self._get_recommendations(breakdown, missing)

        return GEOReport(
            url=url,
            keyword=keyword,
            score=breakdown,
            eeat_signals_found=list(eeat_signals.keys()),
            conversational_phrases=conv_phrases[:5],
            citation_signals=citation_signals[:5],
            freshness_indicators=freshness_ind,
            ai_mention_rate=ai_mention_rate,
            missing_signals=missing,
            recommendations=recs,
            competitor_ai_visibility=[],
        )

    def score_demo(self, keyword: str, url: str = "https://example.com") -> GEOReport:
        """Generate a demo GEO score."""
        import random
        demo_content = f"""
        Written by Dr. Sarah Johnson, SEO Expert with 12 years of experience.
        Last updated: June 2024.

        According to a recent study by Forrester Research, 67% of marketers
        now prioritize {keyword} as part of their digital strategy.

        You can think of {keyword} as a comprehensive framework that helps
        businesses improve their online visibility. Simply put, it combines
        traditional SEO with modern AI optimization techniques.

        Here's what the research shows: companies that implement {keyword}
        see an average of 45% increase in organic traffic within 6 months.
        For example, brands like HubSpot and SEMrush have successfully
        integrated these strategies.
        """
        return self.score(keyword, url, demo_content,
                          ai_mention_rate=round(random.uniform(0.1, 0.8), 2))

    # ── Detection Helpers ─────────────────────────────────────────────────────

    def _detect_eeat(self, content: str) -> dict[str, list[str]]:
        found: dict[str, list[str]] = {}
        content_lower = content.lower()
        for signal, patterns in self.EEAT_PATTERNS.items():
            matches = [p for p in patterns if re.search(p, content_lower, re.IGNORECASE)]
            if matches:
                found[signal] = matches
        return found

    def _detect_conversational(self, content: str) -> list[str]:
        found = []
        for pat in self.CONVERSATIONAL_PATTERNS:
            matches = re.findall(pat, content, re.IGNORECASE)
            found.extend(matches)
        return list(set(found))[:10]

    def _detect_citations(self, content: str) -> list[str]:
        patterns = [
            r'according to ([^,\n.]+)',
            r'(study|research|survey|report) by ([^,\n.]+)',
            r'\[(\d+)\]',
            r'(source|via|cited from):\s*([^\n]+)',
        ]
        citations = []
        for pat in patterns:
            matches = re.findall(pat, content, re.IGNORECASE)
            citations.extend([str(m) for m in matches])
        return citations[:10]

    def _detect_freshness(self, content: str,
                          pub_date: Optional[str]) -> list[str]:
        indicators = []
        from datetime import date
        year = str(date.today().year)
        if year in content:
            indicators.append(f"Contains current year ({year})")
        if pub_date:
            indicators.append(f"Publication date: {pub_date}")
        if re.search(r'updated|last modified|revised', content, re.IGNORECASE):
            indicators.append("Update timestamp present")
        if re.search(r'\b(new|latest|recent|current|2024|2025)\b', content, re.IGNORECASE):
            indicators.append("Recency language found")
        return indicators

    # ── Scoring Helpers ───────────────────────────────────────────────────────

    def _score_citation_prob(self, ai_mention_rate: float,
                             citation_signals: list) -> float:
        base = ai_mention_rate
        if citation_signals:
            base = min(1.0, base + len(citation_signals) * 0.1)
        return min(1.0, base + 0.2)  # Content-based minimum

    def _score_freshness(self, freshness_ind: list,
                         pub_date: Optional[str]) -> float:
        score = min(1.0, len(freshness_ind) / 3)
        if pub_date:
            try:
                from datetime import date
                pd = date.fromisoformat(pub_date[:10])
                days_old = (date.today() - pd).days
                if days_old < 90:
                    score = min(1.0, score + 0.3)
                elif days_old > 365:
                    score = max(0.1, score - 0.3)
            except Exception:
                pass
        return score

    def _grade(self, score: float) -> str:
        if score >= 85: return "A+"
        if score >= 75: return "A"
        if score >= 65: return "B"
        if score >= 55: return "C"
        if score >= 45: return "D"
        return "F"

    def _band(self, score: float) -> str:
        if score >= 85: return "AI-Ready"
        if score >= 65: return "Good"
        if score >= 45: return "Developing"
        if score >= 25: return "Poor"
        return "Not AI-Ready"

    def _find_missing(self, eeat: dict, conv: list,
                      citations: list, freshness: list) -> list[str]:
        missing = []
        if "author_bio" not in eeat:
            missing.append("Author bio with credentials (E-E-A-T)")
        if "citations" not in eeat and not citations:
            missing.append("Research citations and data references")
        if "statistics" not in eeat:
            missing.append("Supporting statistics and data points")
        if len(conv) < 3:
            missing.append("Conversational language patterns")
        if not freshness:
            missing.append("Publication/update date signals")
        return missing

    def _get_recommendations(self, breakdown: GEOScoreBreakdown,
                              missing: list[str]) -> list[str]:
        recs = []
        if breakdown.eeat_signals < 10:
            recs.append("👤 Add detailed author bio with credentials and expertise")
        if breakdown.ai_citation_probability < 15:
            recs.append("📊 Include original research, statistics, and data from credible sources")
        if breakdown.conversational_readiness < 12:
            recs.append("💬 Rewrite sections in conversational tone (AI systems prefer natural language)")
        if breakdown.content_freshness < 7:
            recs.append("📅 Add publication date and schedule regular content updates")
        if breakdown.brand_mention_visibility < 5:
            recs.append("🏢 Build brand authority through PR, guest posts, and expert mentions")
        recs.append("🔍 Monitor your brand in ChatGPT/Perplexity monthly to track AI visibility")
        return recs
