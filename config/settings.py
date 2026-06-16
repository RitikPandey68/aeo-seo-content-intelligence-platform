"""
Global configuration and settings loader.
Reads from .env file or environment variables.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if it exists
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
else:
    # Try to load .env.example in demo mode
    example_path = Path(__file__).parent.parent / ".env.example"
    if example_path.exists():
        load_dotenv(example_path)

class Settings:
    """Central configuration object."""

    # ── API Keys ──────────────────────────────────────────
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    PERPLEXITY_API_KEY: str = os.getenv("PERPLEXITY_API_KEY", "")
    GSC_CREDENTIALS_FILE: str = os.getenv("GSC_CREDENTIALS_FILE", "credentials.json")
    GSC_SITE_URL: str = os.getenv("GSC_SITE_URL", "https://example.com")
    SEMRUSH_API_KEY: str = os.getenv("SEMRUSH_API_KEY", "")
    AHREFS_API_KEY: str = os.getenv("AHREFS_API_KEY", "")

    # ── App Behaviour ─────────────────────────────────────
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() == "true"
    MAX_KEYWORDS: int = int(os.getenv("MAX_KEYWORDS", "50"))
    RATE_LIMIT_DELAY: float = float(os.getenv("RATE_LIMIT_DELAY", "2"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ── Server ────────────────────────────────────────────
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))

    # ── SERP Scraping ─────────────────────────────────────
    USER_AGENTS: list = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    ]

    # ── Scoring Weights ───────────────────────────────────
    AEO_SCORE_WEIGHTS: dict = {
        "featured_snippet_eligible": 0.25,
        "faq_schema_present":        0.20,
        "howto_schema_present":      0.15,
        "answer_density":            0.20,
        "structured_data_count":     0.10,
        "question_query_match":      0.10,
    }

    GEO_SCORE_WEIGHTS: dict = {
        "ai_citation_probability":   0.30,
        "conversational_readiness":  0.25,
        "eeat_signals":              0.20,
        "content_freshness":         0.15,
        "brand_mention_visibility":  0.10,
    }

    ONPAGE_SCORE_WEIGHTS: dict = {
        "title_tag_quality":         0.15,
        "meta_description_quality":  0.10,
        "h1_presence":               0.10,
        "keyword_density":           0.15,
        "content_length":            0.15,
        "internal_links":            0.10,
        "image_alt_text":            0.10,
        "page_speed":                0.15,
    }


settings = Settings()
