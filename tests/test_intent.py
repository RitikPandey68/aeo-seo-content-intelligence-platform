"""
Unit tests for Query Intent Classifier.
"""
from __future__ import annotations

import pytest
from core.intent_classifier import IntentClassifier, IntentResult

def test_intent_classification():
    classifier = IntentClassifier()
    
    # Informational queries
    info_res = classifier.classify("how to learn python coding")
    assert info_res.intent == "informational"
    assert info_res.aeo_priority == "high"
    assert "FAQPage" in info_res.recommended_schema
    
    # Navigational queries
    nav_res = classifier.classify("facebook login portal")
    assert nav_res.intent == "navigational"
    assert nav_res.aeo_priority == "low"
    
    # Transactional queries
    trans_res = classifier.classify("buy cheap macbook online")
    assert trans_res.intent == "transactional"
    assert trans_res.aeo_priority == "medium"
    
    # Conversational queries
    conv_res = classifier.classify("tell me about the best payment gateways")
    assert conv_res.intent == "conversational"
    assert conv_res.aeo_priority == "high"

def test_intent_batch_and_distribution():
    classifier = IntentClassifier()
    keywords = [
        "what is aeo",
        "buy aeo tools",
        "login to dashboard",
        "can you suggest a good seo course"
    ]
    
    results = classifier.classify_batch(keywords)
    assert len(results) == 4
    
    dist = classifier.get_intent_distribution(results)
    assert dist["informational"]["count"] == 1
    assert dist["transactional"]["count"] == 1
    assert dist["navigational"]["count"] == 1
    assert dist["conversational"]["count"] == 1
    
    assert dist["informational"]["pct"] == 25.0
