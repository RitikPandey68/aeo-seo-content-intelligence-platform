"""
FastAPI REST API
================
Exposes all platform modules as REST API endpoints:

  POST /api/audit          — Full site audit
  POST /api/keywords       — Keyword ranking & intent analysis
  POST /api/brief          — Content brief generation
  POST /api/score          — AEO + GEO + On-page scoring
  POST /api/schema         — Schema markup generation
  POST /api/meta           — Meta tag generation + audit
  POST /api/cwv            — Core Web Vitals check
  GET  /api/sitemap        — Sitemap generation
  GET  /api/robots         — robots.txt generation
  GET  /health             — Health check
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

# Core modules
from core.serp_scraper import SERPScraper
from core.ai_benchmarker import AIBenchmarker
from core.intent_classifier import IntentClassifier
from core.keyword_tracker import KeywordTracker
from core.content_brief_generator import ContentBriefGenerator
from core.schema_generator import SchemaGenerator
from core.meta_tag_generator import MetaTagGenerator
from core.cwv_checker import CWVChecker
from core.sitemap_generator import SitemapGenerator
from core.robots_generator import RobotsGenerator, RobotsConfig
from core.internal_linking import InternalLinkAnalyzer
from core.traffic_analyzer import TrafficAnalyzer

# Scoring
from scoring.aeo_scorer import AEOScorer
from scoring.geo_scorer import GEOScorer
from scoring.onpage_scorer import OnPageScorer

# Reports
from reports.report_generator import ReportGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── App Init ──────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AEO & SEO Content Intelligence Platform",
    description=(
        "Automated AEO/SEO audit platform: SERP scraping, "
        "AI summary benchmarking, keyword tracking, content briefs, "
        "schema generation, and GEO scoring."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Dashboard Static Files
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

dashboard_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dashboard")
if os.path.exists(dashboard_dir):
    app.mount("/dashboard", StaticFiles(directory=dashboard_dir), name="dashboard")

@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def serve_dashboard():
    index_path = os.path.join(dashboard_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>Dashboard index.html not found</h1>")



# ── Request / Response Models ─────────────────────────────────────────────────

class AuditRequest(BaseModel):
    url: str = Field(..., example="https://example.com")
    keywords: list[str] = Field(..., example=["seo tools", "aeo optimization"])
    brand_name: str = Field("", example="MyBrand")
    include_cwv: bool = True
    include_keywords: bool = True
    include_ai_benchmark: bool = True
    report_format: str = Field("json", example="json")  # json | html | markdown | csv


class KeywordRequest(BaseModel):
    keywords: list[str] = Field(..., example=["what is seo", "buy seo tools"])
    site_url: str = Field("", example="https://example.com")
    days: int = Field(28, ge=7, le=365)


class BriefRequest(BaseModel):
    keyword: str = Field(..., example="content marketing strategy")
    target_url: str = ""
    paa_questions: list[str] = []
    competitors: list[str] = []


class ScoreRequest(BaseModel):
    keyword: str
    url: str = ""
    html_content: str = ""
    schema_markup: str = ""
    brand_name: str = ""
    intent: str = "informational"
    cwv_score: int = 0


class SchemaRequest(BaseModel):
    schema_type: str = Field(..., example="FAQPage")
    title: str = ""
    url: str = ""
    description: str = ""
    faqs: Optional[list[dict]] = None


class MetaRequest(BaseModel):
    keyword: str
    url: str = "https://example.com"
    site_name: str = ""
    author: str = ""


class SitemapRequest(BaseModel):
    base_url: str = Field(..., example="https://example.com")
    urls: list[str] = []
    crawl: bool = False


class RobotsRequest(BaseModel):
    site_url: str = "https://example.com"
    block_ai_crawlers: bool = False
    sitemap_urls: list[str] = []


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "AEO & SEO Content Intelligence Platform",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
    }


@app.post("/api/audit")
async def full_audit(req: AuditRequest):
    """Run a complete AEO/SEO audit for a URL and keyword set."""
    try:
        audit_data: dict = {"url": req.url, "keywords": req.keywords}

        # SERP Scraping
        scraper = SERPScraper()
        serp_results = scraper.scrape_batch(req.keywords[:5])
        audit_data["serp_results"] = [
            {
                "keyword": r.keyword,
                "featured_snippet": r.featured_snippet.type if r.featured_snippet else None,
                "organic_count": len(r.organic_results),
                "paa_count": len(r.people_also_ask),
            }
            for r in serp_results
        ]

        # Intent Classification
        classifier = IntentClassifier()
        intent_results = classifier.classify_batch(req.keywords)
        audit_data["intent_analysis"] = {
            "results": [
                {"keyword": r.keyword, "intent": r.intent, "aeo_priority": r.aeo_priority}
                for r in intent_results
            ],
            "distribution": classifier.get_intent_distribution(intent_results),
        }

        # Keyword Tracking
        if req.include_keywords:
            tracker = KeywordTracker(req.url)
            kw_report = tracker.get_keyword_report(req.keywords)
            audit_data["keyword_report"] = {
                "total_clicks":      kw_report.total_clicks,
                "total_impressions": kw_report.total_impressions,
                "avg_ctr":           kw_report.avg_ctr,
                "avg_position":      kw_report.avg_position,
                "keywords": [
                    {"keyword": k.keyword, "position": k.position,
                     "clicks": k.clicks, "impressions": k.impressions, "ctr": k.ctr}
                    for k in kw_report.keywords[:20]
                ],
            }

        # AI Benchmarking
        if req.include_ai_benchmark and req.keywords:
            benchmarker = AIBenchmarker(req.url)
            bench = benchmarker.benchmark(req.keywords[0])
            audit_data["ai_benchmark"] = {
                "keyword": bench.keyword,
                "brand_mention_rate": bench.brand_mention_rate,
                "avg_confidence": bench.avg_confidence,
                "recommendation": bench.recommendation,
            }

        # AEO Score
        aeo_scorer = AEOScorer()
        aeo_report  = aeo_scorer.score_demo(req.keywords[0] if req.keywords else "", req.url)
        audit_data["aeo_score"] = {
            "total": aeo_report.score.total,
            "grade": aeo_report.score.grade,
            "band":  aeo_report.score.band,
            "recommendations": aeo_report.recommendations,
        }

        # GEO Score
        geo_scorer = GEOScorer()
        geo_report  = geo_scorer.score_demo(req.keywords[0] if req.keywords else "", req.url)
        audit_data["geo_score"] = {
            "total": geo_report.score.total,
            "grade": geo_report.score.grade,
            "band":  geo_report.score.band,
            "ai_mention_rate": geo_report.ai_mention_rate,
            "recommendations": geo_report.recommendations,
        }

        # On-Page Score
        onpage_scorer = OnPageScorer()
        onp_report    = onpage_scorer.score_demo(req.keywords[0] if req.keywords else "", req.url)
        audit_data["onpage_score"] = {
            "total": onp_report.score.total,
            "grade": onp_report.score.grade,
            "band":  onp_report.score.band,
        }

        # CWV
        if req.include_cwv:
            cwv = CWVChecker()
            cwv_report = cwv.check(req.url)
            audit_data["cwv"] = {
                "performance_score": cwv_report.performance_score,
                "seo_score": cwv_report.seo_score,
                "metrics": [
                    {"metric": m.metric, "value": m.value, "unit": m.unit, "rating": m.rating}
                    for m in cwv_report.metrics
                ],
                "recommendations": cwv_report.recommendations[:3],
            }

        audit_data["generated_at"] = datetime.now().isoformat()
        return {"success": True, "data": audit_data}

    except Exception as e:
        logger.error(f"Audit error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/keywords")
async def analyze_keywords(req: KeywordRequest):
    """Analyze keyword rankings and intent classification."""
    try:
        classifier = IntentClassifier()
        tracker    = KeywordTracker(req.site_url)

        intent_results = classifier.classify_batch(req.keywords)
        kw_report      = tracker.get_keyword_report(req.keywords, req.days)

        return {
            "success": True,
            "intent_analysis": {
                "results": [
                    {
                        "keyword": r.keyword,
                        "intent": r.intent,
                        "confidence": r.confidence,
                        "aeo_priority": r.aeo_priority,
                        "recommended_schema": r.recommended_schema,
                    }
                    for r in intent_results
                ],
                "distribution": classifier.get_intent_distribution(intent_results),
            },
            "rankings": {
                "total_clicks":      kw_report.total_clicks,
                "total_impressions": kw_report.total_impressions,
                "avg_ctr":           kw_report.avg_ctr,
                "avg_position":      kw_report.avg_position,
                "keywords": [
                    {
                        "keyword":    k.keyword,
                        "position":   k.position,
                        "change":     k.position_change,
                        "clicks":     k.clicks,
                        "impressions": k.impressions,
                        "ctr":        k.ctr,
                        "volume":     k.search_volume,
                        "difficulty": k.keyword_difficulty,
                    }
                    for k in kw_report.keywords
                ],
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/brief")
async def generate_brief(req: BriefRequest):
    """Generate a content brief for a keyword."""
    try:
        generator = ContentBriefGenerator()
        brief     = generator.generate(
            keyword=req.keyword,
            target_url=req.target_url,
            paa_questions=req.paa_questions,
            competitors=req.competitors,
        )
        return {
            "success": True,
            "brief": {
                "keyword": brief.keyword,
                "intent":  brief.intent,
                "title_tag": brief.title_tag,
                "meta_description": brief.meta_description,
                "h1": brief.h1,
                "target_word_count": brief.target_word_count,
                "tone": brief.tone,
                "schema_types": brief.schema_types,
                "sections": [
                    {
                        "level": s.heading_level,
                        "heading": s.heading_text,
                        "notes": s.content_notes,
                        "words": s.word_count_target,
                    }
                    for s in brief.sections
                ],
                "questions_to_answer": brief.questions_to_answer,
                "lsi_keywords": brief.lsi_keywords,
                "aeo_tips": brief.aeo_tips,
                "geo_tips": brief.geo_tips,
                "competitor_gaps": brief.competitor_content_gaps,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/score")
async def score_content(req: ScoreRequest):
    """Calculate AEO, GEO, and on-page scores for a page."""
    try:
        aeo_scorer = AEOScorer()
        geo_scorer = GEOScorer()
        onp_scorer = OnPageScorer()

        aeo = aeo_scorer.score(req.keyword, req.url, req.html_content, req.schema_markup)
        geo = geo_scorer.score(req.keyword, req.url, req.html_content, req.brand_name)
        onp = onp_scorer.score(req.keyword, req.url, req.html_content, req.cwv_score, req.intent)

        return {
            "success": True,
            "scores": {
                "aeo": {"total": aeo.score.total, "grade": aeo.score.grade, "band": aeo.score.band,
                        "breakdown": {
                            "featured_snippet": aeo.score.featured_snippet_eligible,
                            "faq_schema": aeo.score.faq_schema_present,
                            "howto_schema": aeo.score.howto_schema_present,
                            "answer_density": aeo.score.answer_density,
                        },
                        "recommendations": aeo.recommendations},
                "geo": {"total": geo.score.total, "grade": geo.score.grade, "band": geo.score.band,
                        "breakdown": {
                            "citation_probability": geo.score.ai_citation_probability,
                            "conversational_readiness": geo.score.conversational_readiness,
                            "eeat_signals": geo.score.eeat_signals,
                            "freshness": geo.score.content_freshness,
                        },
                        "recommendations": geo.recommendations},
                "onpage": {"total": onp.score.total, "grade": onp.score.grade, "band": onp.score.band,
                           "word_count": onp.word_count,
                           "keyword_density": onp.keyword_density_pct,
                           "recommendations": onp.recommendations},
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/schema")
async def generate_schema(req: SchemaRequest):
    """Generate JSON-LD schema markup."""
    try:
        gen = SchemaGenerator()
        output = gen.generate(
            req.schema_type,
            title=req.title,
            url=req.url,
            description=req.description,
            faqs=req.faqs,
        )
        return {
            "success": True,
            "schema_type": output.schema_type,
            "json_ld": output.json_ld,
            "html_snippet": output.html_snippet,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/meta")
async def generate_meta(req: MetaRequest):
    """Generate optimized meta tags."""
    try:
        gen = MetaTagGenerator()
        output = gen.generate(
            keyword=req.keyword,
            url=req.url,
            site_name=req.site_name,
            author=req.author,
        )
        return {
            "success": True,
            "title": output.title,
            "meta_description": output.description,
            "og_tags": output.og_tags,
            "twitter_tags": output.twitter_tags,
            "html_snippet": output.html_snippet,
            "quality_score": output.score,
            "recommendations": output.recommendations,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/cwv")
async def check_cwv(url: str = Query(..., example="https://example.com"),
                    strategy: str = Query("mobile", example="mobile")):
    """Check Core Web Vitals for a URL."""
    try:
        checker = CWVChecker()
        report  = checker.check(url, strategy)
        return {
            "success": True,
            "url": report.url,
            "performance_score": report.performance_score,
            "seo_score":         report.seo_score,
            "accessibility_score": report.accessibility_score,
            "metrics": [
                {"metric": m.metric, "value": m.value, "unit": m.unit,
                 "rating": m.rating, "description": m.description,
                 "recommendation": m.recommendation}
                for m in report.metrics
            ],
            "opportunities": report.opportunities,
            "recommendations": report.recommendations,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sitemap")
async def generate_sitemap(req: SitemapRequest):
    """Generate XML sitemap."""
    try:
        gen = SitemapGenerator()
        if req.crawl:
            output = gen.crawl_and_generate(req.base_url)
        elif req.urls:
            output = gen.generate_sitemap(req.urls, req.base_url)
        else:
            output = gen.generate_demo_sitemap(req.base_url)

        return {
            "success": True,
            "url_count": output.url_count,
            "sitemap_type": output.sitemap_type,
            "xml_content": output.xml_content,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/robots")
async def generate_robots(req: RobotsRequest):
    """Generate robots.txt file."""
    try:
        gen = RobotsGenerator()
        config = RobotsConfig(
            site_url=req.site_url,
            block_ai_crawlers=req.block_ai_crawlers,
            sitemap_urls=req.sitemap_urls,
        )
        output = gen.generate(config)
        return {
            "success": True,
            "content": output.content,
            "sitemap_count": output.sitemap_count,
            "disallow_count": output.disallow_count,
            "has_ai_blocker": output.has_ai_blocker,
            "recommendations": output.recommendations,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/serp")
async def scrape_serp(keyword: str = Query(..., example="what is aeo")):
    """Scrape SERP data for a keyword."""
    try:
        scraper = SERPScraper()
        result  = scraper.scrape(keyword)
        return {
            "success": True,
            "keyword": result.keyword,
            "featured_snippet": {
                "type":    result.featured_snippet.type,
                "content": result.featured_snippet.content[:300],
            } if result.featured_snippet else None,
            "organic_results": [
                {"position": r.position, "title": r.title, "url": r.url, "domain": r.domain}
                for r in result.organic_results[:10]
            ],
            "people_also_ask": result.people_also_ask,
            "related_searches": result.related_searches,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    from config.settings import settings
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
