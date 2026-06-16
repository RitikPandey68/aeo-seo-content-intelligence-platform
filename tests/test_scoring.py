"""
Unit tests for AEO, GEO, and On-page Scorers.
"""
from __future__ import annotations

import pytest
from scoring.aeo_scorer import AEOScorer, AEOReport
from scoring.geo_scorer import GEOScorer, GEOReport
from scoring.onpage_scorer import OnPageScorer, OnPageReport

def test_aeo_scorer():
    scorer = AEOScorer()
    
    # Test demo scoring
    demo_report = scorer.score_demo("seo strategy")
    assert isinstance(demo_report, AEOReport)
    assert demo_report.keyword == "seo strategy"
    assert 0 <= demo_report.score.total <= 100
    
    # Test scoring with dummy HTML content
    html = """
    <h1>Optimizing for Search</h1>
    <h2>What is SEO?</h2>
    <p>SEO refers to search engine optimization. It is the process of improving visibility on search engines.</p>
    <h2>How to optimize?</h2>
    <p>Step 1: Write good headings. Step 2: Use FAQ schemas.</p>
    """
    schema = '{"@type": "FAQPage"}'
    report = scorer.score("SEO", url="https://example.com/seo", content=html, schema_markup=schema)
    
    assert report.has_faq_schema is True
    assert len(report.question_headings) > 0
    assert report.score.total > 0

def test_geo_scorer():
    scorer = GEOScorer()
    
    # Test demo
    demo_report = scorer.score_demo("payment gateway")
    assert isinstance(demo_report, GEOReport)
    assert 0 <= demo_report.score.total <= 100
    
    # Test score with E-E-A-T signals
    html = """
    <p>Written by Dr. Sarah Lee, Finance Expert with 10 years of experience.</p>
    <p>According to a research study by Forrester, payment gate click rate is increasing.</p>
    <p>You can think of it as a bridge between banks. For example, Stripe and PayPal.</p>
    """
    report = scorer.score("payment", url="https://example.com", content=html, brand_name="Stripe", ai_mention_rate=0.4)
    
    assert "author_bio" in report.eeat_signals_found or "expert_credentials" in report.eeat_signals_found
    assert len(report.conversational_phrases) > 0
    assert report.score.total > 20

def test_onpage_scorer():
    scorer = OnPageScorer()
    
    # Test demo
    demo_report = scorer.score_demo("credit card")
    assert isinstance(demo_report, OnPageReport)
    assert 0 <= demo_report.score.total <= 100
    
    # Test live scoring logic
    html = """
    <html>
      <head>
        <title>Best Credit Card Reviews and Offers — 2024</title>
        <meta name="description" content="Find the best credit card offers and reviews. Compare rates and benefits to apply today.">
      </head>
      <body>
        <h1>Best Credit Cards</h1>
        <p>This is a guide to help you find the best credit card. Credit cards are useful financial tools.</p>
        <img src="card.png" alt="Visa credit card mockup">
      </body>
    </html>
    """
    report = scorer.score("credit card", url="https://example.com/best-credit-cards", html_content=html, cwv_score=90)
    
    assert report.title == "Best Credit Card Reviews and Offers — 2024"
    assert "best credit card" in report.meta_description.lower()
    assert report.h1_text == "Best Credit Cards"
    assert report.image_count == 1
    assert report.images_missing_alt == 0
    assert report.score.total > 50
