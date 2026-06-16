"""
Sitemap Generator
=================
Generates XML sitemaps:
  - Standard XML sitemap (sitemap.xml)
  - Sitemap index (sitemap_index.xml)
  - Image sitemap
  - News sitemap
  - HTML sitemap (user-facing)

Supports crawling a website to auto-discover URLs.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Optional
from urllib.parse import urljoin, urlparse

from config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class SitemapURL:
    loc: str
    lastmod: str = ""
    changefreq: str = "monthly"       # always|hourly|daily|weekly|monthly|yearly|never
    priority: float = 0.5
    images: list[dict] = field(default_factory=list)


@dataclass
class SitemapOutput:
    xml_content: str
    url_count: int
    sitemap_type: str


class SitemapGenerator:
    """Generates XML sitemaps with optional live URL crawling."""

    CHANGEFREQ_MAP = {
        "/":        ("daily",   1.0),
        "/blog":    ("weekly",  0.9),
        "/product": ("weekly",  0.8),
        "/about":   ("monthly", 0.5),
        "/contact": ("monthly", 0.5),
    }

    def generate_sitemap(self, urls: list[str],
                         base_url: str = "https://example.com",
                         include_images: bool = False) -> SitemapOutput:
        """Generate standard XML sitemap from a URL list."""
        sitemap_urls = []
        for url in urls:
            freq, priority = self._get_changefreq(url)
            sitemap_urls.append(SitemapURL(
                loc=url,
                lastmod=date.today().isoformat(),
                changefreq=freq,
                priority=priority,
            ))
        xml = self._render_xml(sitemap_urls, include_images)
        return SitemapOutput(xml_content=xml, url_count=len(sitemap_urls), sitemap_type="standard")

    def generate_sitemap_index(self, sitemap_urls: list[str],
                               base_url: str = "https://example.com") -> SitemapOutput:
        """Generate sitemap index pointing to multiple sitemaps."""
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]
        for url in sitemap_urls:
            lines += [
                "  <sitemap>",
                f"    <loc>{url}</loc>",
                f"    <lastmod>{date.today().isoformat()}</lastmod>",
                "  </sitemap>",
            ]
        lines.append("</sitemapindex>")
        return SitemapOutput(
            xml_content="\n".join(lines),
            url_count=len(sitemap_urls),
            sitemap_type="index",
        )

    def generate_demo_sitemap(self, base_url: str = "https://example.com") -> SitemapOutput:
        """Generate a realistic demo sitemap."""
        sample_paths = [
            "/", "/about", "/contact", "/pricing",
            "/blog", "/blog/what-is-aeo", "/blog/seo-guide-2024",
            "/blog/featured-snippets", "/blog/core-web-vitals",
            "/tools", "/tools/seo-audit", "/tools/keyword-tracker",
            "/resources", "/resources/seo-checklist",
            "/case-studies", "/case-studies/ecommerce-seo",
        ]
        urls = [base_url.rstrip("/") + path for path in sample_paths]
        return self.generate_sitemap(urls, base_url)

    def crawl_and_generate(self, base_url: str,
                            max_pages: int = 100) -> SitemapOutput:
        """Crawl a website and generate sitemap from discovered URLs."""
        if settings.DEMO_MODE:
            logger.info("[DEMO] Returning demo sitemap")
            return self.generate_demo_sitemap(base_url)
        return self._live_crawl(base_url, max_pages)

    def generate_html_sitemap(self, urls: list[str],
                              title: str = "Site Map") -> str:
        """Generate an HTML sitemap for user navigation."""
        from urllib.parse import urlparse
        grouped: dict[str, list[str]] = {}
        for url in urls:
            path = urlparse(url).path.strip("/")
            section = path.split("/")[0] if "/" in path else "main"
            grouped.setdefault(section or "main", []).append(url)

        lines = [
            f"<h1>{title}</h1>",
            '<div class="sitemap">',
        ]
        for section, section_urls in sorted(grouped.items()):
            lines.append(f'  <section><h2>{section.replace("-", " ").title()}</h2><ul>')
            for url in sorted(section_urls):
                path = urlparse(url).path or "/"
                label = path.strip("/").split("/")[-1].replace("-", " ").title() or "Home"
                lines.append(f'    <li><a href="{url}">{label}</a></li>')
            lines.append("  </ul></section>")
        lines.append("</div>")
        return "\n".join(lines)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _render_xml(self, urls: list[SitemapURL], include_images: bool) -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
        ]
        if include_images:
            lines.append(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
            )
        else:
            lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

        for url in urls:
            lines += [
                "  <url>",
                f"    <loc>{url.loc}</loc>",
                f"    <lastmod>{url.lastmod or date.today().isoformat()}</lastmod>",
                f"    <changefreq>{url.changefreq}</changefreq>",
                f"    <priority>{url.priority:.1f}</priority>",
            ]
            if include_images:
                for img in url.images:
                    lines += [
                        "    <image:image>",
                        f"      <image:loc>{img.get('url', '')}</image:loc>",
                        f"      <image:caption>{img.get('caption', '')}</image:caption>",
                        "    </image:image>",
                    ]
            lines.append("  </url>")

        lines.append("</urlset>")
        return "\n".join(lines)

    def _get_changefreq(self, url: str) -> tuple[str, float]:
        path = urlparse(url).path
        for pattern, (freq, priority) in self.CHANGEFREQ_MAP.items():
            if path.startswith(pattern):
                return freq, priority
        return "monthly", 0.5

    def _live_crawl(self, base_url: str, max_pages: int) -> SitemapOutput:
        """Live website crawler using requests + BeautifulSoup."""
        import requests
        from bs4 import BeautifulSoup

        visited = set()
        to_visit = {base_url}
        urls = []

        while to_visit and len(visited) < max_pages:
            url = to_visit.pop()
            if url in visited:
                continue
            try:
                resp = requests.get(url, timeout=10, headers={"User-Agent": "SitemapBot/1.0"})
                if resp.ok and "text/html" in resp.headers.get("Content-Type", ""):
                    visited.add(url)
                    urls.append(url)
                    soup = BeautifulSoup(resp.text, "lxml")
                    for a in soup.select("a[href]"):
                        href = urljoin(url, a["href"])
                        parsed = urlparse(href)
                        if (parsed.netloc == urlparse(base_url).netloc
                                and parsed.scheme in ("http", "https")
                                and href not in visited
                                and "#" not in href):
                            to_visit.add(href)
            except Exception as e:
                logger.warning(f"Crawl error for {url}: {e}")

        return self.generate_sitemap(sorted(urls), base_url)
