"""
Unit tests for SERP Scraper module.
"""
from __future__ import annotations

import pytest
from core.serp_scraper import SERPScraper, SERPResult, OrganicResult, FeaturedSnippet

def test_serp_scraper_initialization():
    scraper = SERPScraper()
    assert scraper.session is not None

def test_serp_scraper_demo_mode():
    scraper = SERPScraper()
    keyword = "test query"
    result = scraper.scrape(keyword)
    
    assert isinstance(result, SERPResult)
    assert result.keyword == keyword
    assert len(result.organic_results) > 0
    assert all(isinstance(r, OrganicResult) for r in result.organic_results)
    
    # Verify organic results properties
    first_res = result.organic_results[0]
    assert first_res.position == 1
    assert first_res.title is not None
    assert first_res.url is not None
    assert first_res.description is not None
    assert first_res.domain != ""

    # Verify featured snippet
    assert result.featured_snippet is not None
    assert isinstance(result.featured_snippet, FeaturedSnippet)
    assert result.featured_snippet.type in ["paragraph", "list", "table", "video"]
    assert result.featured_snippet.content != ""
    assert result.featured_snippet.source_url != ""

def test_serp_scraper_batch():
    scraper = SERPScraper()
    keywords = ["keyword one", "keyword two"]
    results = scraper.scrape_batch(keywords)
    
    assert len(results) == 2
    assert results[0].keyword == "keyword one"
    assert results[1].keyword == "keyword two"
