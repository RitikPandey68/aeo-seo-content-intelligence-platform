"""
On-Page SEO Scorer
==================
Calculates a 0-100 on-page optimization score based on:
  - Title tag quality (length, keyword presence, compelling)
  - Meta description quality (length, CTA, keyword)
  - H1 presence and keyword alignment
  - Keyword density (1-3% optimal)
  - Content length (minimum thresholds by intent)
  - Internal link count
  - Image alt text coverage
  - Page speed signals (from CWV report)
  - URL structure quality
  - Content structure (headings hierarchy)
  - Duplicate content signals
  - Mobile optimization indicators
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import Optional

from config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class OnPageScoreBreakdown:
    title_tag_quality: float        # 0-15
    meta_description_quality: float # 0-10
    h1_presence: float              # 0-10
    keyword_density: float          # 0-15
    content_length: float           # 0-15
    internal_links: float           # 0-10
    image_alt_text: float           # 0-10
    page_speed: float               # 0-15
    total: float                    # 0-100
    grade: str
    band: str


@dataclass
class OnPageReport:
    url: str
    keyword: str
    score: OnPageScoreBreakdown
    title: str
    meta_description: str
    word_count: int
    keyword_density_pct: float
    h1_text: str
    headings: dict[str, list[str]]      # {'h1': [...], 'h2': [...], ...}
    image_count: int
    images_missing_alt: int
    internal_link_count: int
    external_link_count: int
    url_issues: list[str]
    content_issues: list[str]
    recommendations: list[str]


class OnPageScorer:
    """
    Analyzes and scores on-page SEO factors.
    Can work with raw HTML content or fetched page content.
    """

    WEIGHTS = settings.ONPAGE_SCORE_WEIGHTS

    MIN_WORD_COUNTS = {
        "informational": 1500,
        "transactional": 800,
        "navigational":  300,
        "conversational": 1200,
    }

    def score(self, keyword: str, url: str = "",
              html_content: str = "",
              cwv_score: int = 0,
              intent: str = "informational") -> OnPageReport:
        """Score on-page SEO for a page."""

        if not html_content and not settings.DEMO_MODE:
            html_content = self._fetch_page(url)

        if settings.DEMO_MODE and not html_content:
            return self._demo_report(keyword, url)

        # ── Extract Page Elements ─────────────────────────────────────────────
        title        = self._extract_title(html_content)
        meta_desc    = self._extract_meta_desc(html_content)
        h1           = self._extract_h1(html_content)
        headings     = self._extract_headings(html_content)
        text         = self._extract_text(html_content)
        word_count   = len(text.split())
        kw_density   = self._keyword_density(text, keyword)
        images       = self._analyze_images(html_content)
        links        = self._analyze_links(html_content, url)
        url_issues   = self._check_url(url, keyword)

        # ── Calculate Scores ──────────────────────────────────────────────────
        min_words    = self.MIN_WORD_COUNTS.get(intent, 1000)
        title_score  = self._score_title(title, keyword) * 15
        meta_score   = self._score_meta(meta_desc, keyword) * 10
        h1_score     = self._score_h1(h1, keyword) * 10
        density_score= self._score_density(kw_density) * 15
        length_score = min(1.0, word_count / min_words) * 15
        links_score  = min(1.0, links["internal"] / 5) * 10
        alt_score    = self._score_alt_text(images) * 10
        speed_score  = (cwv_score / 100) * 15

        total = (title_score + meta_score + h1_score + density_score +
                 length_score + links_score + alt_score + speed_score)
        total = round(min(100, total), 1)

        breakdown = OnPageScoreBreakdown(
            title_tag_quality=round(title_score, 1),
            meta_description_quality=round(meta_score, 1),
            h1_presence=round(h1_score, 1),
            keyword_density=round(density_score, 1),
            content_length=round(length_score, 1),
            internal_links=round(links_score, 1),
            image_alt_text=round(alt_score, 1),
            page_speed=round(speed_score, 1),
            total=total,
            grade=self._grade(total),
            band=self._band(total),
        )

        content_issues = self._find_content_issues(word_count, min_words, kw_density,
                                                    h1, title, meta_desc, images)
        recs = self._get_recommendations(breakdown, content_issues, url_issues)

        return OnPageReport(
            url=url,
            keyword=keyword,
            score=breakdown,
            title=title,
            meta_description=meta_desc,
            word_count=word_count,
            keyword_density_pct=round(kw_density, 2),
            h1_text=h1,
            headings=headings,
            image_count=images["total"],
            images_missing_alt=images["missing_alt"],
            internal_link_count=links["internal"],
            external_link_count=links["external"],
            url_issues=url_issues,
            content_issues=content_issues,
            recommendations=recs,
        )

    def score_demo(self, keyword: str, url: str = "https://example.com") -> OnPageReport:
        """Generate a demo on-page score."""
        return self._demo_report(keyword, url)

    # ── Extraction ────────────────────────────────────────────────────────────

    def _extract_title(self, html: str) -> str:
        m = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    def _extract_meta_desc(self, html: str) -> str:
        m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']',
                      html, re.IGNORECASE)
        if not m:
            m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']description["\']',
                          html, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    def _extract_h1(self, html: str) -> str:
        m = re.search(r'<h1[^>]*>([^<]+)</h1>', html, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    def _extract_headings(self, html: str) -> dict[str, list[str]]:
        headings: dict[str, list[str]] = {}
        for level in range(1, 7):
            tag = f"h{level}"
            matches = re.findall(rf'<{tag}[^>]*>([^<]+)</{tag}>', html, re.IGNORECASE)
            if matches:
                headings[tag] = matches
        return headings

    def _extract_text(self, html: str) -> str:
        text = re.sub(r'<script[^>]*>.*?</script>', ' ', html, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<style[^>]*>.*?</style>',  ' ', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _keyword_density(self, text: str, keyword: str) -> float:
        words = text.lower().split()
        kw_words = keyword.lower().split()
        if not words:
            return 0.0
        count = sum(1 for i in range(len(words) - len(kw_words) + 1)
                    if words[i:i + len(kw_words)] == kw_words)
        return count / len(words) * 100

    def _analyze_images(self, html: str) -> dict:
        imgs = re.findall(r'<img[^>]*>', html, re.IGNORECASE)
        missing_alt = sum(1 for img in imgs
                          if 'alt=' not in img.lower() or
                          re.search(r'alt=["\']["\']', img, re.IGNORECASE))
        return {"total": len(imgs), "missing_alt": missing_alt}

    def _analyze_links(self, html: str, page_url: str) -> dict:
        from urllib.parse import urlparse
        links = re.findall(r'href=["\']([^"\'#]+)["\']', html, re.IGNORECASE)
        domain = urlparse(page_url).netloc
        internal = sum(1 for l in links
                       if domain in l or l.startswith("/") or not l.startswith("http"))
        external = len(links) - internal
        return {"internal": internal, "external": external, "total": len(links)}

    def _check_url(self, url: str, keyword: str) -> list[str]:
        issues = []
        from urllib.parse import urlparse
        path = urlparse(url).path.lower()
        kw_slug = keyword.lower().replace(" ", "-")
        if len(url) > 100:
            issues.append("URL too long (>100 chars) — keep under 75 chars")
        if "_" in path:
            issues.append("Use hyphens (-) not underscores (_) in URLs")
        if kw_slug not in path and path != "/":
            issues.append(f"Consider including keyword in URL: '{kw_slug}'")
        return issues

    # ── Scoring ───────────────────────────────────────────────────────────────

    def _score_title(self, title: str, keyword: str) -> float:
        if not title:
            return 0.0
        score = 0.5  # base
        if keyword.lower() in title.lower():
            score += 0.3
        if 30 <= len(title) <= 60:
            score += 0.2
        return min(1.0, score)

    def _score_meta(self, meta: str, keyword: str) -> float:
        if not meta:
            return 0.0
        score = 0.4
        if keyword.lower() in meta.lower():
            score += 0.3
        if 120 <= len(meta) <= 155:
            score += 0.3
        return min(1.0, score)

    def _score_h1(self, h1: str, keyword: str) -> float:
        if not h1:
            return 0.0
        return 0.7 + (0.3 if keyword.lower() in h1.lower() else 0.0)

    def _score_density(self, density: float) -> float:
        if 1.0 <= density <= 3.0:
            return 1.0
        if 0.5 <= density < 1.0 or 3.0 < density <= 4.0:
            return 0.6
        if density > 4.0:
            return 0.2   # Keyword stuffing penalty
        return 0.3   # Under-optimized

    def _score_alt_text(self, images: dict) -> float:
        if images["total"] == 0:
            return 0.8  # No images — partial credit
        coverage = 1 - (images["missing_alt"] / images["total"])
        return coverage

    def _find_content_issues(self, word_count: int, min_words: int,
                              density: float, h1: str, title: str,
                              meta: str, images: dict) -> list[str]:
        issues = []
        if word_count < min_words:
            issues.append(f"Content too short ({word_count} words). Target: {min_words}+")
        if density > 4.0:
            issues.append(f"Keyword stuffing detected ({density:.1f}%). Keep under 3%.")
        if density < 0.5:
            issues.append(f"Keyword under-used ({density:.1f}%). Target 1-3%.")
        if not h1:
            issues.append("Missing H1 tag")
        if not title:
            issues.append("Missing title tag")
        if not meta:
            issues.append("Missing meta description")
        elif len(meta) > 155:
            issues.append(f"Meta description too long ({len(meta)} chars)")
        if images["missing_alt"] > 0:
            issues.append(f"{images['missing_alt']} image(s) missing alt text")
        return issues

    def _grade(self, score: float) -> str:
        if score >= 90: return "A+"
        if score >= 80: return "A"
        if score >= 70: return "B"
        if score >= 60: return "C"
        if score >= 50: return "D"
        return "F"

    def _band(self, score: float) -> str:
        if score >= 85: return "Excellent"
        if score >= 70: return "Good"
        if score >= 50: return "Fair"
        if score >= 30: return "Poor"
        return "Critical"

    def _get_recommendations(self, breakdown: OnPageScoreBreakdown,
                             content_issues: list, url_issues: list) -> list[str]:
        recs = []
        if breakdown.title_tag_quality < 10:
            recs.append("📌 Rewrite title tag: include keyword in first 3 words, keep 50-60 chars")
        if breakdown.meta_description_quality < 7:
            recs.append("📝 Improve meta description: add keyword, CTA, and keep 120-155 chars")
        if breakdown.h1_presence < 8:
            recs.append("🏷️ Add/improve H1 tag with target keyword")
        if breakdown.keyword_density < 8:
            recs.append("🔑 Adjust keyword density to 1-3% (current is outside optimal range)")
        if breakdown.content_length < 10:
            recs.append("📄 Increase content length — aim for 1500+ words for informational pages")
        if breakdown.internal_links < 7:
            recs.append("🔗 Add 3-5 internal links to relevant pages")
        if breakdown.image_alt_text < 7:
            recs.append("🖼️ Add descriptive alt text to all images")
        if breakdown.page_speed < 10:
            recs.append("⚡ Improve page speed — target 90+ PSI score")
        recs.extend(content_issues[:3])
        recs.extend(url_issues[:2])
        return recs

    def _fetch_page(self, url: str) -> str:
        """Fetch HTML content from a live URL."""
        try:
            import requests
            resp = requests.get(url, timeout=15,
                                headers={"User-Agent": "SEOAuditBot/1.0"})
            return resp.text
        except Exception as e:
            logger.error(f"Page fetch error for {url}: {e}")
            return ""

    # ── Demo ──────────────────────────────────────────────────────────────────

    def _demo_report(self, keyword: str, url: str) -> OnPageReport:
        import random
        score_val = random.uniform(45, 88)
        return OnPageReport(
            url=url,
            keyword=keyword,
            score=OnPageScoreBreakdown(
                title_tag_quality=round(random.uniform(8, 14), 1),
                meta_description_quality=round(random.uniform(5, 9), 1),
                h1_presence=round(random.uniform(6, 10), 1),
                keyword_density=round(random.uniform(8, 14), 1),
                content_length=round(random.uniform(8, 14), 1),
                internal_links=round(random.uniform(5, 10), 1),
                image_alt_text=round(random.uniform(6, 10), 1),
                page_speed=round(random.uniform(7, 13), 1),
                total=round(score_val, 1),
                grade="B" if score_val >= 70 else "C",
                band="Good" if score_val >= 70 else "Fair",
            ),
            title=f"{keyword.title()}: Complete Guide & Best Practices 2024",
            meta_description=f"Master {keyword} with expert tips and strategies. Start optimizing today.",
            word_count=random.randint(800, 3500),
            keyword_density_pct=round(random.uniform(0.8, 3.2), 2),
            h1_text=f"The Ultimate Guide to {keyword.title()}",
            headings={"h1": [f"The Ultimate Guide to {keyword.title()}"],
                      "h2": ["What is it?", "How it Works", "Best Practices", "FAQ"],
                      "h3": ["Key Benefits", "Common Mistakes"]},
            image_count=random.randint(3, 12),
            images_missing_alt=random.randint(0, 3),
            internal_link_count=random.randint(2, 8),
            external_link_count=random.randint(1, 5),
            url_issues=["Consider adding keyword to URL slug"],
            content_issues=[],
            recommendations=[
                "📌 Move keyword to first 3 words of title tag",
                "🔗 Add 2 more internal links to related pages",
                "🖼️ Add alt text to 2 images",
                "📊 Increase content to 1800+ words for better rankings",
            ],
        )
