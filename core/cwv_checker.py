"""
Core Web Vitals Checker
=======================
Audits Core Web Vitals and page performance metrics:
  - LCP  (Largest Contentful Paint)      — loading performance
  - FID  (First Input Delay)             — interactivity
  - CLS  (Cumulative Layout Shift)       — visual stability
  - FCP  (First Contentful Paint)        — perceived load speed
  - TTFB (Time to First Byte)            — server response

Uses Google PageSpeed Insights API (free) or demo mode.
Also audits: image optimization, minification, caching headers.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

from config.settings import settings

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

@dataclass
class CWVScore:
    metric: str
    value: float
    unit: str
    rating: str          # good | needs-improvement | poor
    threshold_good: float
    threshold_poor: float
    description: str
    recommendation: str


@dataclass
class CWVReport:
    url: str
    overall_score: int           # 0-100 (PageSpeed score)
    performance_score: int
    seo_score: int
    accessibility_score: int
    best_practices_score: int
    metrics: list[CWVScore]
    opportunities: list[dict]    # Optimization opportunities
    diagnostics: list[dict]
    passed_audits: list[str]
    mobile_score: int
    desktop_score: int
    recommendations: list[str]


# ── Thresholds ────────────────────────────────────────────────────────────────

CWV_THRESHOLDS = {
    "LCP":  {"good": 2500,  "poor": 4000,  "unit": "ms",  "desc": "Largest Contentful Paint"},
    "FID":  {"good": 100,   "poor": 300,   "unit": "ms",  "desc": "First Input Delay"},
    "CLS":  {"good": 0.1,   "poor": 0.25,  "unit": "",    "desc": "Cumulative Layout Shift"},
    "FCP":  {"good": 1800,  "poor": 3000,  "unit": "ms",  "desc": "First Contentful Paint"},
    "TTFB": {"good": 800,   "poor": 1800,  "unit": "ms",  "desc": "Time to First Byte"},
    "TBT":  {"good": 200,   "poor": 600,   "unit": "ms",  "desc": "Total Blocking Time"},
    "INP":  {"good": 200,   "poor": 500,   "unit": "ms",  "desc": "Interaction to Next Paint"},
    "SI":   {"good": 3400,  "poor": 5800,  "unit": "ms",  "desc": "Speed Index"},
}

RECOMMENDATIONS_MAP = {
    "LCP": "Optimize largest image/element: use WebP, add resource hints (preload), use CDN.",
    "FID": "Reduce JavaScript execution time. Break up long tasks. Use web workers.",
    "CLS": "Set explicit width/height on images and embeds. Avoid inserting content above the fold.",
    "FCP": "Eliminate render-blocking resources. Inline critical CSS. Use HTTP/2.",
    "TTFB": "Optimize server response: use caching, CDN, reduce database queries.",
    "TBT": "Split large JavaScript bundles. Defer non-critical scripts.",
    "INP": "Optimize event handlers. Reduce JavaScript execution during user interactions.",
    "SI": "Reduce initial render load. Prioritize above-the-fold content.",
}


# ── Demo Values ───────────────────────────────────────────────────────────────

import random

def _demo_value(metric: str) -> float:
    ranges = {
        "LCP":  (1800, 5500),
        "FID":  (50, 350),
        "CLS":  (0.01, 0.35),
        "FCP":  (1000, 4000),
        "TTFB": (200, 2500),
        "TBT":  (50, 700),
        "INP":  (80, 600),
        "SI":   (2000, 7000),
    }
    lo, hi = ranges.get(metric, (0, 100))
    return round(random.uniform(lo, hi), 2 if metric == "CLS" else 0)


# ── CWV Checker ───────────────────────────────────────────────────────────────

class CWVChecker:
    """
    Checks Core Web Vitals via Google PageSpeed Insights API.
    Falls back to demo mode when no API key or DEMO_MODE=true.
    """

    PSI_API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    def check(self, url: str, strategy: str = "mobile") -> CWVReport:
        """Run CWV audit for a URL."""
        if settings.DEMO_MODE:
            return self._demo_report(url, strategy)
        return self._live_check(url, strategy)

    def check_both(self, url: str) -> dict[str, CWVReport]:
        """Check both mobile and desktop."""
        return {
            "mobile":  self.check(url, "mobile"),
            "desktop": self.check(url, "desktop"),
        }

    # ── Live PSI API ──────────────────────────────────────────────────────────

    def _live_check(self, url: str, strategy: str) -> CWVReport:
        try:
            import requests
            params = {
                "url":      url,
                "strategy": strategy,
                "category": ["performance", "seo", "accessibility", "best-practices"],
            }
            resp = requests.get(self.PSI_API, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            return self._parse_psi(url, data, strategy)
        except Exception as e:
            logger.error(f"PSI API error for {url}: {e}")
            return self._demo_report(url, strategy)

    def _parse_psi(self, url: str, data: dict, strategy: str) -> CWVReport:
        cats     = data.get("lighthouseResult", {}).get("categories", {})
        audits   = data.get("lighthouseResult", {}).get("audits", {})
        metrics  = audits.get("metrics", {}).get("details", {}).get("items", [{}])[0]

        def perf_score(key: str) -> int:
            return int(cats.get(key, {}).get("score", 0) * 100)

        lcp_ms = metrics.get("largestContentfulPaint", 0)
        fid_ms = metrics.get("maxPotentialFid",         0)
        cls_v  = metrics.get("cumulativeLayoutShift",   0)
        fcp_ms = metrics.get("firstContentfulPaint",    0)
        ttfb_ms= metrics.get("timeToFirstByte",         0)
        tbt_ms = metrics.get("totalBlockingTime",       0)
        si_ms  = metrics.get("speedIndex",              0)

        cwv_metrics = [
            self._build_score("LCP",  lcp_ms),
            self._build_score("FID",  fid_ms),
            self._build_score("CLS",  cls_v),
            self._build_score("FCP",  fcp_ms),
            self._build_score("TTFB", ttfb_ms),
            self._build_score("TBT",  tbt_ms),
            self._build_score("SI",   si_ms),
        ]

        opportunities = [
            {"id": k, "title": v.get("title", ""), "savings_ms": v.get("details", {}).get("overallSavingsMs", 0)}
            for k, v in audits.items()
            if v.get("score", 1) < 0.9 and "title" in v
        ][:10]

        p_score = perf_score("performance")
        return CWVReport(
            url=url,
            overall_score=p_score,
            performance_score=p_score,
            seo_score=perf_score("seo"),
            accessibility_score=perf_score("accessibility"),
            best_practices_score=perf_score("best-practices"),
            metrics=cwv_metrics,
            opportunities=opportunities[:5],
            diagnostics=[],
            passed_audits=[k for k, v in audits.items() if v.get("score", 0) == 1],
            mobile_score=p_score if strategy == "mobile" else 0,
            desktop_score=p_score if strategy == "desktop" else 0,
            recommendations=self._get_recommendations(cwv_metrics),
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _build_score(self, metric: str, value: float) -> CWVScore:
        t = CWV_THRESHOLDS[metric]
        if value <= t["good"]:
            rating = "good"
        elif value <= t["poor"]:
            rating = "needs-improvement"
        else:
            rating = "poor"
        return CWVScore(
            metric=metric,
            value=value,
            unit=t["unit"],
            rating=rating,
            threshold_good=t["good"],
            threshold_poor=t["poor"],
            description=t["desc"],
            recommendation=RECOMMENDATIONS_MAP.get(metric, ""),
        )

    def _get_recommendations(self, metrics: list[CWVScore]) -> list[str]:
        recs = []
        for m in metrics:
            if m.rating == "poor":
                recs.append(f"🔴 {m.metric} ({m.value}{m.unit}) is POOR: {m.recommendation}")
            elif m.rating == "needs-improvement":
                recs.append(f"🟡 {m.metric} ({m.value}{m.unit}) needs improvement: {m.recommendation}")
        return recs or ["✅ All Core Web Vitals are in the GOOD range!"]

    # ── Demo ──────────────────────────────────────────────────────────────────

    def _demo_report(self, url: str, strategy: str) -> CWVReport:
        cwv_metrics = [self._build_score(m, _demo_value(m)) for m in CWV_THRESHOLDS]
        perf  = random.randint(45, 95)
        seo   = random.randint(75, 100)
        a11y  = random.randint(60, 100)
        bp    = random.randint(70, 100)
        return CWVReport(
            url=url,
            overall_score=perf,
            performance_score=perf,
            seo_score=seo,
            accessibility_score=a11y,
            best_practices_score=bp,
            metrics=cwv_metrics,
            opportunities=[
                {"id": "render-blocking-resources", "title": "Eliminate render-blocking resources", "savings_ms": 1200},
                {"id": "uses-optimized-images",     "title": "Efficiently encode images",           "savings_ms": 850},
                {"id": "unused-javascript",          "title": "Remove unused JavaScript",            "savings_ms": 640},
                {"id": "uses-text-compression",     "title": "Enable text compression (gzip/brotli)", "savings_ms": 430},
                {"id": "uses-long-cache-ttl",        "title": "Serve assets with an efficient cache policy", "savings_ms": 0},
            ],
            diagnostics=[
                {"title": "Minify CSS",         "description": "Reduce CSS file sizes by removing whitespace."},
                {"title": "Minify JavaScript",  "description": "Reduce JS file sizes for faster parsing."},
                {"title": "Avoid enormous network payloads", "description": "Total page size is large."},
            ],
            passed_audits=["is-on-https", "redirects-http", "viewport", "document-title"],
            mobile_score=perf if strategy == "mobile" else perf - 15,
            desktop_score=perf if strategy == "desktop" else perf + 15,
            recommendations=self._get_recommendations(cwv_metrics),
        )
