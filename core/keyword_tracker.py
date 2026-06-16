"""
Keyword Tracker Module
======================
Tracks keyword rankings and organic traffic using:
  - Google Search Console (GSC) API — real rankings + clicks/impressions
  - SEMrush API — keyword difficulty, volume, CPC
  - Demo mode — realistic mock data for testing

Outputs: position history, CTR trends, traffic share analysis.
"""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

from config.settings import settings

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

@dataclass
class KeywordMetrics:
    keyword: str
    position: float               # Average SERP position
    position_change: float        # vs prior period (+/- positions)
    clicks: int
    impressions: int
    ctr: float                    # Click-through rate (%)
    search_volume: int            # Monthly searches (SEMrush)
    keyword_difficulty: float     # 0–100 (SEMrush)
    cpc: float                    # Cost-per-click USD
    intent: str = "informational"
    url: str = ""


@dataclass
class TrafficTrend:
    date: str
    clicks: int
    impressions: int
    ctr: float
    avg_position: float


@dataclass
class KeywordReport:
    site_url: str
    period_start: str
    period_end: str
    total_clicks: int
    total_impressions: int
    avg_ctr: float
    avg_position: float
    keywords: list[KeywordMetrics] = field(default_factory=list)
    traffic_trends: list[TrafficTrend] = field(default_factory=list)
    top_gainers: list[KeywordMetrics] = field(default_factory=list)
    top_losers: list[KeywordMetrics] = field(default_factory=list)


# ── Demo Data Generator ───────────────────────────────────────────────────────

def _generate_demo_keywords(keywords: list[str]) -> list[KeywordMetrics]:
    demo_data = []
    for kw in keywords:
        pos = round(random.uniform(1.5, 45.0), 1)
        vol = random.choice([100, 500, 1000, 2400, 5000, 12000, 33000])
        demo_data.append(KeywordMetrics(
            keyword=kw,
            position=pos,
            position_change=round(random.uniform(-5.0, 5.0), 1),
            clicks=random.randint(10, 2000),
            impressions=random.randint(500, 50000),
            ctr=round(random.uniform(1.5, 12.0), 2),
            search_volume=vol,
            keyword_difficulty=round(random.uniform(10.0, 85.0), 1),
            cpc=round(random.uniform(0.10, 8.50), 2),
        ))
    return demo_data


def _generate_demo_trends(days: int = 30) -> list[TrafficTrend]:
    trends = []
    base_clicks = 1200
    base_impressions = 25000
    for i in range(days):
        d = (date.today() - timedelta(days=days - i)).isoformat()
        clicks = max(0, int(base_clicks + random.gauss(0, 150)))
        impressions = max(0, int(base_impressions + random.gauss(0, 2000)))
        trends.append(TrafficTrend(
            date=d,
            clicks=clicks,
            impressions=impressions,
            ctr=round(clicks / impressions * 100, 2) if impressions else 0,
            avg_position=round(random.uniform(8.0, 22.0), 1),
        ))
    return trends


# ── Keyword Tracker ───────────────────────────────────────────────────────────

class KeywordTracker:
    """
    Tracks keyword positions and traffic metrics.
    Integrates with Google Search Console and SEMrush APIs.
    """

    def __init__(self, site_url: str = ""):
        self.site_url = site_url or settings.GSC_SITE_URL
        self._gsc_service = None

    # ── Public API ────────────────────────────────────────────────────────────

    def get_keyword_report(self, keywords: list[str], days: int = 28) -> KeywordReport:
        """Generate full keyword ranking report."""
        if settings.DEMO_MODE:
            return self._demo_report(keywords, days)
        return self._live_report(keywords, days)

    def get_position(self, keyword: str) -> Optional[float]:
        """Get current SERP position for a single keyword."""
        report = self.get_keyword_report([keyword], days=7)
        if report.keywords:
            return report.keywords[0].position
        return None

    # ── GSC Live ─────────────────────────────────────────────────────────────

    def _live_report(self, keywords: list[str], days: int) -> KeywordReport:
        gsc_data  = self._fetch_gsc(keywords, days)
        semrush   = self._fetch_semrush(keywords)
        merged    = self._merge(gsc_data, semrush)
        trends    = self._fetch_gsc_trends(days)
        gainers   = sorted(merged, key=lambda k: k.position_change)[:5]
        losers    = sorted(merged, key=lambda k: -k.position_change)[:5]
        end_date  = date.today().isoformat()
        start_date= (date.today() - timedelta(days=days)).isoformat()
        total_clicks      = sum(k.clicks for k in merged)
        total_impressions = sum(k.impressions for k in merged)
        avg_ctr      = (total_clicks / total_impressions * 100) if total_impressions else 0
        avg_position = sum(k.position for k in merged) / len(merged) if merged else 0

        return KeywordReport(
            site_url=self.site_url,
            period_start=start_date,
            period_end=end_date,
            total_clicks=total_clicks,
            total_impressions=total_impressions,
            avg_ctr=round(avg_ctr, 2),
            avg_position=round(avg_position, 1),
            keywords=merged,
            traffic_trends=trends,
            top_gainers=gainers,
            top_losers=losers,
        )

    def _fetch_gsc(self, keywords: list[str], days: int) -> list[dict]:
        """Fetch Search Console data via Google API."""
        try:
            service = self._get_gsc_service()
            end_date   = date.today().isoformat()
            start_date = (date.today() - timedelta(days=days)).isoformat()
            body = {
                "startDate": start_date,
                "endDate":   end_date,
                "dimensions": ["query"],
                "dimensionFilterGroups": [{
                    "filters": [{"dimension": "query",
                                 "operator": "contains",
                                 "expression": kw}]
                }] if keywords else [],
                "rowLimit": min(len(keywords) * 2, 1000),
            }
            resp = service.searchanalytics().query(siteUrl=self.site_url, body=body).execute()
            return resp.get("rows", [])
        except Exception as e:
            logger.error(f"GSC fetch error: {e}")
            return []

    def _fetch_gsc_trends(self, days: int) -> list[TrafficTrend]:
        """Fetch daily traffic trends from GSC."""
        try:
            service    = self._get_gsc_service()
            end_date   = date.today().isoformat()
            start_date = (date.today() - timedelta(days=days)).isoformat()
            body = {
                "startDate": start_date,
                "endDate":   end_date,
                "dimensions": ["date"],
                "rowLimit": days + 5,
            }
            resp = service.searchanalytics().query(siteUrl=self.site_url, body=body).execute()
            trends = []
            for row in resp.get("rows", []):
                trends.append(TrafficTrend(
                    date=row["keys"][0],
                    clicks=int(row.get("clicks", 0)),
                    impressions=int(row.get("impressions", 0)),
                    ctr=round(row.get("ctr", 0) * 100, 2),
                    avg_position=round(row.get("position", 0), 1),
                ))
            return trends
        except Exception as e:
            logger.error(f"GSC trends error: {e}")
            return _generate_demo_trends(days)

    def _fetch_semrush(self, keywords: list[str]) -> dict:
        """Fetch keyword metrics from SEMrush API."""
        metrics = {}
        if not settings.SEMRUSH_API_KEY:
            return metrics
        try:
            import requests as req
            for kw in keywords:
                url = (f"https://api.semrush.com/?type=phrase_this&key={settings.SEMRUSH_API_KEY}"
                       f"&phrase={kw}&export_columns=Ph,Nq,Cp,Co&database=us")
                resp = req.get(url, timeout=10)
                if resp.ok:
                    lines = resp.text.strip().split("\n")
                    if len(lines) > 1:
                        parts = lines[1].split(";")
                        metrics[kw] = {
                            "volume": int(parts[1]) if len(parts) > 1 else 0,
                            "cpc":    float(parts[2]) if len(parts) > 2 else 0.0,
                            "difficulty": float(parts[3]) if len(parts) > 3 else 0.0,
                        }
        except Exception as e:
            logger.error(f"SEMrush error: {e}")
        return metrics

    def _merge(self, gsc_rows: list[dict], semrush: dict) -> list[KeywordMetrics]:
        results = []
        for row in gsc_rows:
            kw = row["keys"][0]
            sem = semrush.get(kw, {})
            results.append(KeywordMetrics(
                keyword=kw,
                position=round(row.get("position", 0), 1),
                position_change=0.0,
                clicks=int(row.get("clicks", 0)),
                impressions=int(row.get("impressions", 0)),
                ctr=round(row.get("ctr", 0) * 100, 2),
                search_volume=sem.get("volume", 0),
                keyword_difficulty=sem.get("difficulty", 0),
                cpc=sem.get("cpc", 0),
            ))
        return results

    def _get_gsc_service(self):
        if self._gsc_service:
            return self._gsc_service
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
        flow = InstalledAppFlow.from_client_secrets_file(
            settings.GSC_CREDENTIALS_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        self._gsc_service = build("searchconsole", "v1", credentials=creds)
        return self._gsc_service

    # ── Demo Mode ─────────────────────────────────────────────────────────────

    def _demo_report(self, keywords: list[str], days: int) -> KeywordReport:
        kw_metrics = _generate_demo_keywords(keywords)
        trends     = _generate_demo_trends(days)
        gainers    = sorted(kw_metrics, key=lambda k: k.position_change)[:3]
        losers     = sorted(kw_metrics, key=lambda k: -k.position_change)[:3]
        total_clicks      = sum(k.clicks for k in kw_metrics)
        total_impressions = sum(k.impressions for k in kw_metrics)
        end_date   = date.today().isoformat()
        start_date = (date.today() - timedelta(days=days)).isoformat()
        return KeywordReport(
            site_url=self.site_url,
            period_start=start_date,
            period_end=end_date,
            total_clicks=total_clicks,
            total_impressions=total_impressions,
            avg_ctr=round(total_clicks / total_impressions * 100, 2) if total_impressions else 0,
            avg_position=round(sum(k.position for k in kw_metrics) / len(kw_metrics), 1) if kw_metrics else 0,
            keywords=kw_metrics,
            traffic_trends=trends,
            top_gainers=gainers,
            top_losers=losers,
        )
