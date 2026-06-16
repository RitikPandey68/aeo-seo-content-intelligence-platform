# AEO & SEO Content Intelligence Platform

An automated, production-grade intelligence platform that bridges traditional Search Engine Optimization (SEO) with modern Answer Engine Optimization (AEO) and Generative Engine Optimization (GEO). The platform scrapes search engine result pages (SERPs), performs query intent research, benchmarks AI-generated summaries across ChatGPT and Perplexity, analyzes Core Web Vitals, and produces content optimization briefs and readiness scores.

---

## 🚀 Key Features

### 1. SERP Scraper & Featured Snippet Analyzer
- Extract organic search results, featured snippets (paragraph, list, table, video), and People Also Ask (PAA) questions.
- Automated rate limiting and user-agent rotation to prevent blocking.
- Supports both **live scraping** (requests + BeautifulSoup) and a robust **simulation/demo fallback mode** for sandbox testing.

### 2. AI Benchmarking Module
- Generate ChatGPT (GPT-4o) and Perplexity summaries for target queries.
- Compare coverage, brand mention frequency, citation presence, and competitor visibility in generative summaries.

### 3. Query Intent Classifier
- Classify keywords into four distinct search intents:
  - `informational` (e.g., "how to do AEO")
  - `conversational` (e.g., "tell me about GEO")
  - `transactional` (e.g., "buy SEO tools")
  - `navigational` (e.g., "google search console login")
- Rule-based pattern matching with intelligent OpenAI API fallback for complex phrases.

### 4. AEO & GEO Scoring Engines
- **AEO Readiness Score (0-100)**: Evaluates structured data (FAQPage, HowTo JSON-LD), question-based headings (H2/H3), direct answer density (40-60 words), and featured snippet eligibility.
- **GEO / AI Citation Score (0-100)**: Rates citation probability, natural conversational flow, E-E-A-T indicators (author bios, expertise citations, citations, statistics), and content freshness.
- **On-Page SEO Score (0-100)**: Evaluates traditional metrics (title length, keyword density, meta descriptions, image alt tags, heading hierarchies).

### 5. Content Brief & Schema Generator
- Auto-generate complete writer briefs containing outline sections, target word counts, LSI keyword suggestions, questions to answer, schema templates, and AEO/GEO optimization tips.
- Generate valid, click-to-copy JSON-LD schema markups (FAQPage, HowTo, Article) and OG/Twitter meta tags.

### 6. Core Web Vitals & Technical SEO Checkers
- Automated Core Web Vitals auditing (Performance, LCP, CLS, FID, Speed Index) with detailed developer suggestions.
- Generate XML sitemaps and search engine crawlers-friendly `robots.txt` files (with options to block or allow AI web scrapers).

### 7. Interactive Glassmorphic Dashboard
- A state-of-the-art dark-mode dashboard with glassmorphism aesthetics, responsive Chart.js trends, score dials, brief generator, and schema tools.
- Serves directly from the FastAPI backend at `http://localhost:8000/`.

---

## 📁 Project Structure

```
aeo-seo-platform/
├── README.md
├── requirements.txt            # Package dependencies
├── .env.example                # Environment variables template
├── .gitignore                  # Git ignore file
├── setup.py                    # Package installation configuration
├── config/
│   ├── __init__.py
│   └── settings.py             # Global configuration & weights loader
├── core/
│   ├── __init__.py
│   ├── serp_scraper.py         # SERP parsing, snippet & PAA extraction
│   ├── ai_benchmarker.py       # ChatGPT & Perplexity summary benchmarking
│   ├── keyword_tracker.py      # Google Search Console ranking module
│   ├── traffic_analyzer.py     # Organic clicks & CTR analyzer
│   ├── intent_classifier.py    # Query intent classification (rule + AI)
│   ├── content_brief_generator.py # SEO/AEO content brief templates
│   ├── schema_generator.py     # JSON-LD Schema markup builder
│   ├── meta_tag_generator.py   # Meta title & description generator
│   ├── internal_linking.py     # Internal link suggestion builder
│   ├── sitemap_generator.py    # XML sitemap generator
│   ├── robots_generator.py     # robots.txt AI blocker generator
│   └── cwv_checker.py          # Core Web Vitals analyzer
├── scoring/
│   ├── __init__.py
│   ├── aeo_scorer.py           # AEO readiness metrics
│   ├── geo_scorer.py           # GEO / AI citation probability scorer
│   └── onpage_scorer.py        # Traditional on-page SEO analyzer
├── reports/
│   ├── __init__.py
│   └── report_generator.py     # Generates HTML, JSON, Markdown, and CSV audits
├── api/
│   ├── __init__.py
│   └── app.py                  # FastAPI server configuration & routing
├── dashboard/
│   ├── index.html              # Glassmorphic dashboard templates
│   ├── style.css               # Modern vanilla styling sheets
│   └── app.js                  # Frontend scripts & Chart.js controllers
├── cli/
│   ├── __init__.py
│   └── main.py                 # Command-Line Interface (CLI) entry point
└── tests/
    ├── __init__.py
    ├── test_serp.py            # Unit tests for SERPScraper
    ├── test_intent.py          # Unit tests for IntentClassifier
    └── test_scoring.py         # Unit tests for Scoring engines
```

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.9+
- `pip` or `pipenv`

### Steps
1. Clone this repository to your local workspace:
   ```bash
   git clone https://github.com/RitikPandey68/aeo-seo-content-intelligence.git
   cd "AEO & SEO Content Intelligence Platform"
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your environment variables:
   Copy `.env.example` to `.env` and configure your API keys:
   ```bash
   cp .env.example .env
   ```
   Modify `.env` variables:
   ```env
   OPENAI_API_KEY=your-openai-api-key
   PERPLEXITY_API_KEY=your-perplexity-api-key
   SEMRUSH_API_KEY=your-semrush-api-key
   AHREFS_API_KEY=your-ahrefs-api-key
   DEMO_MODE=true # Set to false to run live API calls
   ```

4. Install the package in editable mode:
   ```bash
   pip install -e .
   ```

---

## 💻 CLI Usage

The command-line interface provides three core operations:

### 1. Run a Complete Audit
Execute search & answer engine diagnostics on a URL for target keywords:
```bash
python -m cli.main audit --url https://example.com --keywords "seo tools,aeo optimization" --format html
```
Reports will be saved to `reports/output/` in the format specified (`html`, `json`, `markdown`, `csv`).

### 2. Generate a Content Brief
Generate structured guidelines for writers to rank on search and answer engines:
```bash
python -m cli.main brief --keyword "best payment gateway" --output brief.md
```

### 3. Diagnose Page Scores
Quickly calculate AEO, GEO, and On-Page scores for an existing live webpage:
```bash
python -m cli.main score --url https://example.com --keyword "seo tools"
```

---

## 🌐 FastAPI Server & Interactive Dashboard

The REST API exposes all platform operations and hosts the visual dashboard:

### Start the Server
```bash
python -m api.app
```
By default, the server runs on `http://localhost:8000`.

### Endpoints
- **GET `/` or `/dashboard`**: Serves the visual glassmorphism dashboard.
- **POST `/api/audit`**: Executes a complete SEO/AEO/GEO audit.
- **POST `/api/brief`**: Generates structured content briefs.
- **POST `/api/score`**: Evaluates AEO, GEO, and on-page optimization.
- **POST `/api/schema`**: Generates schema markups.
- **POST `/api/meta`**: Suggests optimized titles and OG tags.
- **POST `/api/cwv`**: Measures performance and Core Web Vitals.
- **GET `/docs`**: Explorable API documentation (FastAPI Swagger interface).

---

## 🧪 Running Unit Tests

Run the test suite using `pytest` to verify the scraper, classifier, and scorers function properly:
```bash
python -m pytest tests/ -v
```

---

## 📊 Evaluation & Scoring Criteria

### AEO Score Weights
- **Featured Snippet Eligibility (25%)**: Formatted definition lists, matching headings.
- **FAQ Schema Present (20%)**: JSON-LD schema matching FAQ pages.
- **HowTo Schema Present (15%)**: Step-by-step schema markup.
- **Answer Density (20%)**: Placement of high-density direct answers in the top 200 words.
- **Structured Data Count (10%)**: Presence of other schema types (e.g. Article, Organization).
- **Question Heading Match (10%)**: H2/H3 elements structured as conversational queries.

### GEO / AI Summary Score Weights
- **AI Citation Probability (30%)**: Visibility in generated summaries.
- **Conversational Readiness (25%)**: Conversational language patterns.
- **E-E-A-T Signals (20%)**: Credentials, author bios, external data source citation structures.
- **Content Freshness (15%)**: Clear dates, update timestamps, recency words.
- **Brand Mention Visibility (10%)**: Authority parameters.
