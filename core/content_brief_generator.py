"""
Content Brief Generator
=======================
Auto-generates comprehensive SEO/AEO content briefs including:
  - H1-H6 heading outline
  - Target keyword + LSI keywords
  - Recommended word count
  - Schema markup type
  - Internal linking suggestions
  - Meta tag templates
  - Key questions to answer (PAA coverage)
  - Competitor content gaps
  - Tone & style guidelines
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from config.settings import settings
from core.intent_classifier import IntentClassifier, IntentResult

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

@dataclass
class ContentSection:
    heading_level: int      # 1-6
    heading_text: str
    content_notes: str
    word_count_target: int
    keywords_to_include: list[str] = field(default_factory=list)


@dataclass
class ContentBrief:
    keyword: str
    intent: str
    title_tag: str
    meta_description: str
    h1: str
    target_word_count: int
    reading_level: str
    tone: str
    schema_types: list[str]
    sections: list[ContentSection]
    questions_to_answer: list[str]
    internal_links: list[dict]
    lsi_keywords: list[str]
    competitor_content_gaps: list[str]
    aeo_tips: list[str]
    geo_tips: list[str]


# ── Brief Generator ───────────────────────────────────────────────────────────

class ContentBriefGenerator:
    """
    Generates SEO/AEO content briefs.
    Uses OpenAI GPT-4o for AI-powered briefs or falls back to rule-based.
    """

    def __init__(self):
        self.intent_classifier = IntentClassifier()

    def generate(self, keyword: str,
                 target_url: str = "",
                 competitors: Optional[list[str]] = None,
                 paa_questions: Optional[list[str]] = None) -> ContentBrief:
        """Generate a full content brief for a keyword."""
        intent_result = self.intent_classifier.classify(keyword)

        if settings.DEMO_MODE or not settings.OPENAI_API_KEY:
            return self._rule_based_brief(keyword, intent_result,
                                          paa_questions or [], competitors or [])
        return self._ai_brief(keyword, intent_result,
                              paa_questions or [], competitors or [])

    # ── AI-Powered Brief ──────────────────────────────────────────────────────

    def _ai_brief(self, keyword: str, intent: IntentResult,
                  paa: list[str], competitors: list[str]) -> ContentBrief:
        try:
            import openai
            client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

            prompt = f"""
Create a detailed SEO/AEO content brief for the keyword: "{keyword}"
Intent: {intent.intent}

Return a JSON object with these fields:
- title_tag (60 chars max)
- meta_description (155 chars max)
- h1 (compelling headline)
- target_word_count (integer)
- reading_level (e.g., "Grade 8 - General audience")
- tone (e.g., "Educational, authoritative, conversational")
- schema_types (array of schema.org types)
- sections (array of {{heading_level, heading_text, content_notes, word_count_target, keywords_to_include}})
- questions_to_answer (array of strings)
- lsi_keywords (array of 10 related keywords)
- competitor_content_gaps (array of 5 content gap opportunities)
- aeo_tips (5 AEO optimization tips)
- geo_tips (5 GEO/AI optimization tips)

PAA questions to cover: {paa}
"""
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert SEO/AEO strategist. Return valid JSON only."},
                    {"role": "user",   "content": prompt},
                ],
                max_tokens=2000,
                temperature=0.4,
                response_format={"type": "json_object"},
            )
            import json
            data = json.loads(resp.choices[0].message.content)
            return self._parse_ai_brief(keyword, intent, data)
        except Exception as e:
            logger.error(f"AI brief generation error: {e}")
            return self._rule_based_brief(keyword, intent, paa, competitors)

    def _parse_ai_brief(self, keyword: str, intent: IntentResult, data: dict) -> ContentBrief:
        sections = [
            ContentSection(
                heading_level=s.get("heading_level", 2),
                heading_text=s.get("heading_text", ""),
                content_notes=s.get("content_notes", ""),
                word_count_target=s.get("word_count_target", 200),
                keywords_to_include=s.get("keywords_to_include", []),
            )
            for s in data.get("sections", [])
        ]
        return ContentBrief(
            keyword=keyword,
            intent=intent.intent,
            title_tag=data.get("title_tag", f"{keyword.title()} — Complete Guide"),
            meta_description=data.get("meta_description", ""),
            h1=data.get("h1", keyword.title()),
            target_word_count=data.get("target_word_count", 1500),
            reading_level=data.get("reading_level", "Grade 8"),
            tone=data.get("tone", "Educational"),
            schema_types=data.get("schema_types", ["Article"]),
            sections=sections,
            questions_to_answer=data.get("questions_to_answer", []),
            internal_links=[],
            lsi_keywords=data.get("lsi_keywords", []),
            competitor_content_gaps=data.get("competitor_content_gaps", []),
            aeo_tips=data.get("aeo_tips", []),
            geo_tips=data.get("geo_tips", []),
        )

    # ── Rule-Based Brief ──────────────────────────────────────────────────────

    def _rule_based_brief(self, keyword: str, intent: IntentResult,
                          paa: list[str], competitors: list[str]) -> ContentBrief:
        kw_title = keyword.title()
        intent_name = intent.intent

        # Word count by intent
        word_count_map = {
            "informational": 2000,
            "conversational": 1800,
            "transactional": 1000,
            "navigational": 600,
        }
        word_count = word_count_map.get(intent_name, 1500)

        # Schema by intent
        schema_map = {
            "informational": ["Article", "FAQPage", "HowTo"],
            "conversational": ["FAQPage", "QAPage"],
            "transactional":  ["Product", "Offer", "BreadcrumbList"],
            "navigational":   ["WebSite", "Organization"],
        }

        # Build sections
        sections = self._build_sections(keyword, intent_name, paa)

        # Generate LSI keywords
        lsi = self._generate_lsi(keyword)

        return ContentBrief(
            keyword=keyword,
            intent=intent_name,
            title_tag=f"{kw_title}: Complete Guide [{self._current_year()}]",
            meta_description=(f"Discover everything about {keyword}. "
                              f"Expert insights, tips, and best practices to help you succeed. "
                              f"Updated for {self._current_year()}."),
            h1=f"The Ultimate Guide to {kw_title}",
            target_word_count=word_count,
            reading_level="Grade 8–10 (General Audience)",
            tone="Educational, authoritative, conversational",
            schema_types=schema_map.get(intent_name, ["Article"]),
            sections=sections,
            questions_to_answer=paa or self._default_questions(keyword),
            internal_links=self._suggest_internal_links(keyword),
            lsi_keywords=lsi,
            competitor_content_gaps=[
                f"In-depth {keyword} case studies",
                f"{kw_title} vs alternatives comparison",
                f"Common {keyword} mistakes to avoid",
                f"Advanced {keyword} strategies for 2025",
                f"{kw_title} tools and resources roundup",
            ],
            aeo_tips=[
                "Add a clear, concise definition paragraph in the first 100 words",
                "Structure content with question-based H2/H3 headings",
                "Include a dedicated FAQ section with schema markup",
                "Use bullet points and numbered lists for scannable answers",
                "Target featured snippet with a 40-60 word direct answer block",
            ],
            geo_tips=[
                "Write in a conversational tone that AI can directly quote",
                "Include original statistics, data, and expert quotes",
                "Add author bio with credentials (E-E-A-T signals)",
                "Use structured data to help AI understand content context",
                "Keep content updated (freshness is a GEO ranking signal)",
            ],
        )

    def _build_sections(self, keyword: str, intent: str,
                        paa: list[str]) -> list[ContentSection]:
        kw = keyword.title()
        base_sections = [
            ContentSection(1, f"The Ultimate Guide to {kw}", "Hook, overview, value proposition", 150, [keyword]),
            ContentSection(2, f"What is {kw}?", "Clear definition + context", 200, [keyword, f"definition of {keyword}"]),
            ContentSection(2, f"Why {kw} Matters in {self._current_year()}", "Industry relevance, stats", 200, [f"{keyword} importance"]),
            ContentSection(2, f"How {kw} Works", "Step-by-step breakdown", 300, [f"how {keyword} works"]),
            ContentSection(2, f"Key Benefits of {kw}", "Bulleted list, concrete benefits", 200, [f"{keyword} benefits"]),
            ContentSection(2, f"Best Practices for {kw}", "Expert tips, do's and don'ts", 300, [f"{keyword} best practices"]),
        ]
        # Add PAA sections
        for q in paa[:3]:
            base_sections.append(
                ContentSection(2, q, f"Direct answer to: {q}", 150, [keyword])
            )
        # Add FAQ & conclusion
        base_sections += [
            ContentSection(2, "Frequently Asked Questions", "FAQ schema block — Q&A format", 200, [keyword]),
            ContentSection(2, f"{kw}: Final Thoughts", "Summary, CTA, next steps", 100, [keyword]),
        ]
        return base_sections

    def _generate_lsi(self, keyword: str) -> list[str]:
        """Generate latent semantic indexing keywords."""
        words = keyword.lower().split()
        base = [
            f"{keyword} guide",
            f"{keyword} tutorial",
            f"best {keyword}",
            f"{keyword} examples",
            f"{keyword} tips",
            f"how to {keyword}",
            f"{keyword} strategy",
            f"{keyword} tools",
            f"{keyword} checklist",
            f"free {keyword}",
        ]
        return base[:10]

    def _suggest_internal_links(self, keyword: str) -> list[dict]:
        """Suggest internal links based on keyword topic."""
        return [
            {"anchor": f"Learn about {keyword} basics", "target": "/blog/beginners-guide"},
            {"anchor": f"{keyword} case studies",        "target": "/case-studies"},
            {"anchor": "Free SEO audit tool",            "target": "/tools/seo-audit"},
            {"anchor": "Content optimization checklist", "target": "/resources/checklist"},
        ]

    def _default_questions(self, keyword: str) -> list[str]:
        return [
            f"What is {keyword}?",
            f"How does {keyword} work?",
            f"What are the benefits of {keyword}?",
            f"How to get started with {keyword}?",
            f"What are the best {keyword} tools?",
        ]

    @staticmethod
    def _current_year() -> str:
        from datetime import date
        return str(date.today().year)
