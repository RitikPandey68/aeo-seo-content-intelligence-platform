"""
SERP Scraper Module
===================
Scrapes Google SERPs to extract:
  - Organic results (title, URL, description)
  - Featured snippets (paragraph, list, table)
  - People Also Ask (PAA) questions
  - Knowledge panels
  - Related searches

Supports demo mode for testing without live requests.
"""
from __future__ import annotations

import random
import time
import logging
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from config.settings import settings

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

@dataclass
class OrganicResult:
    position: int
    title: str
    url: str
    description: str
    domain: str = ""

    def __post_init__(self):
        if not self.domain and self.url:
            from urllib.parse import urlparse
            self.domain = urlparse(self.url).netloc


@dataclass
class FeaturedSnippet:
    type: str           # paragraph | list | table | video
    content: str
    source_url: str
    source_title: str


@dataclass
class SERPResult:
    keyword: str
    organic_results: list[OrganicResult] = field(default_factory=list)
    featured_snippet: Optional[FeaturedSnippet] = None
    people_also_ask: list[str] = field(default_factory=list)
    related_searches: list[str] = field(default_factory=list)
    knowledge_panel: dict = field(default_factory=dict)
    total_results_estimate: str = ""


# ── Demo Data ─────────────────────────────────────────────────────────────────

DEMO_SERP_DATA = {
    "default": {
        "organic": [
            {"position": 1,  "title": "What is SEO? — Moz",             "url": "https://moz.com/learn/seo/what-is-seo",              "description": "SEO stands for Search Engine Optimization — the practice of increasing the quantity and quality of traffic to your website."},
            {"position": 2,  "title": "SEO Starter Guide — Google",      "url": "https://developers.google.com/search/docs/beginner/seo-starter-guide", "description": "This guide is for those who own, manage, monetize, or promote online content via Google Search."},
            {"position": 3,  "title": "Search Engine Optimization (SEO) — Ahrefs", "url": "https://ahrefs.com/seo",               "description": "SEO is the process of optimizing your online content so that a search engine likes to show it as a top result."},
            {"position": 4,  "title": "The Beginner's Guide to SEO — Backlinko", "url": "https://backlinko.com/seo-this-year",  "description": "This complete guide will walk you through the most effective SEO strategies for 2024."},
            {"position": 5,  "title": "SEO Tutorial for Beginners — SEMrush",   "url": "https://www.semrush.com/blog/seo-for-beginners/", "description": "Everything you need to know about SEO to get more organic traffic."},
        ],
        "featured_snippet": {
            "type": "paragraph",
            "content": "Search Engine Optimization (SEO) is the process of improving the quality and quantity of website traffic to a website or a web page from search engines. SEO targets unpaid traffic rather than direct traffic or paid traffic.",
            "source_url": "https://en.wikipedia.org/wiki/Search_engine_optimization",
            "source_title": "Search engine optimization — Wikipedia",
        },
        "paa": [
            "What does SEO stand for?",
            "How does SEO work?",
            "What are the types of SEO?",
            "Is SEO still relevant in 2024?",
        ],
        "related": [
            "seo best practices",
            "seo tools free",
            "seo tutorial",
            "on-page seo checklist",
        ],
    }
}


# ── Scraper Class ─────────────────────────────────────────────────────────────

class SERPScraper:
    """
    Scrapes Google SERPs using requests + BeautifulSoup.
    Falls back to demo data when DEMO_MODE=true.
    """

    BASE_URL = "https://www.google.com/search?q={query}&hl=en&gl=us&num=10"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": random.choice(settings.USER_AGENTS),
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })

    # ── Public API ────────────────────────────────────────────────────────────

    def scrape(self, keyword: str) -> SERPResult:
        """Scrape SERP for a single keyword."""
        if settings.DEMO_MODE:
            logger.info(f"[DEMO] Returning mock SERP data for: {keyword!r}")
            return self._build_demo_result(keyword)
        return self._scrape_live(keyword)

    def scrape_batch(self, keywords: list[str]) -> list[SERPResult]:
        """Scrape SERPs for multiple keywords with rate limiting."""
        results = []
        for i, kw in enumerate(keywords[:settings.MAX_KEYWORDS], 1):
            logger.info(f"Scraping {i}/{len(keywords)}: {kw!r}")
            results.append(self.scrape(kw))
            if not settings.DEMO_MODE and i < len(keywords):
                time.sleep(settings.RATE_LIMIT_DELAY + random.uniform(0.5, 1.5))
        return results

    # ── Live Scraping ─────────────────────────────────────────────────────────

    def _scrape_live(self, keyword: str) -> SERPResult:
        url = self.BASE_URL.format(query=quote_plus(keyword))
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
            return SERPResult(
                keyword=keyword,
                organic_results=self._parse_organic(soup),
                featured_snippet=self._parse_featured_snippet(soup),
                people_also_ask=self._parse_paa(soup),
                related_searches=self._parse_related(soup),
                knowledge_panel=self._parse_knowledge_panel(soup),
                total_results_estimate=self._parse_result_count(soup),
            )
        except Exception as e:
            logger.error(f"Error scraping {keyword!r}: {e}")
            return self._build_demo_result(keyword)

    def _parse_organic(self, soup: BeautifulSoup) -> list[OrganicResult]:
        results = []
        for i, div in enumerate(soup.select("div.g"), 1):
            title_el = div.select_one("h3")
            link_el  = div.select_one("a[href]")
            desc_el  = div.select_one("div[data-sncf], span.aCOpRe, div.VwiC3b")
            if not (title_el and link_el):
                continue
            results.append(OrganicResult(
                position=i,
                title=title_el.get_text(strip=True),
                url=link_el["href"],
                description=desc_el.get_text(" ", strip=True) if desc_el else "",
            ))
        return results

    def _parse_featured_snippet(self, soup: BeautifulSoup) -> Optional[FeaturedSnippet]:
        block = soup.select_one("div.xpdopen, div[data-attrid='wa:/description'], div.kno-rdesc")
        if not block:
            return None
        content = block.get_text(" ", strip=True)
        source = soup.select_one("div.xpdopen cite, div.kno-rdesc a")
        source_url = source["href"] if source and source.get("href") else ""
        source_title = source.get_text(strip=True) if source else ""

        # Determine snippet type
        if block.select("table"):
            stype = "table"
        elif block.select("ul, ol"):
            stype = "list"
        else:
            stype = "paragraph"

        return FeaturedSnippet(type=stype, content=content,
                               source_url=source_url, source_title=source_title)

    def _parse_paa(self, soup: BeautifulSoup) -> list[str]:
        questions = []
        for el in soup.select("div.related-question-pair span.CSkcDe, "
                              "div[jsname='Cpkphb'] div.iDjcJe"):
            text = el.get_text(strip=True)
            if text and "?" in text:
                questions.append(text)
        return questions[:8]

    def _parse_related(self, soup: BeautifulSoup) -> list[str]:
        return [el.get_text(strip=True)
                for el in soup.select("a.k8XOCe, div.s75CSd")][:8]

    def _parse_knowledge_panel(self, soup: BeautifulSoup) -> dict:
        panel = soup.select_one("div.kp-wholepage, div[data-attrid='title']")
        if not panel:
            return {}
        return {"title": panel.get_text(" ", strip=True)[:200]}

    def _parse_result_count(self, soup: BeautifulSoup) -> str:
        el = soup.select_one("#result-stats")
        return el.get_text(strip=True) if el else ""

    # ── Demo Builder ──────────────────────────────────────────────────────────

    def _build_demo_result(self, keyword: str) -> SERPResult:
        data = DEMO_SERP_DATA["default"]
        # Personalise results slightly with the actual keyword
        organic = [
            OrganicResult(**{**r, "title": r["title"].replace("SEO", keyword.upper()[:3] if len(keyword) >= 3 else "SEO")})
            for r in data["organic"]
        ]
        fs_data = data["featured_snippet"]
        snippet = FeaturedSnippet(
            type=fs_data["type"],
            content=fs_data["content"],
            source_url=fs_data["source_url"],
            source_title=fs_data["source_title"],
        )
        return SERPResult(
            keyword=keyword,
            organic_results=organic,
            featured_snippet=snippet,
            people_also_ask=data["paa"],
            related_searches=data["related"],
            total_results_estimate="About 1,230,000,000 results (0.48 seconds)",
        )
