"""
Schema Markup Generator
=======================
Generates JSON-LD structured data markup for:
  - Article / BlogPosting
  - FAQPage
  - HowTo
  - Product / Offer
  - BreadcrumbList
  - Organization / WebSite
  - LocalBusiness
  - QAPage
  - VideoObject
  - SoftwareApplication
"""
from __future__ import annotations

import json
from datetime import date
from dataclasses import dataclass
from typing import Optional


@dataclass
class SchemaOutput:
    schema_type: str
    json_ld: str
    html_snippet: str


class SchemaGenerator:
    """Generates schema.org JSON-LD structured data."""

    def generate(self, schema_type: str, **kwargs) -> SchemaOutput:
        """Generate schema markup for a given type."""
        generators = {
            "Article":           self.article,
            "BlogPosting":       self.article,
            "FAQPage":           self.faq_page,
            "HowTo":             self.how_to,
            "Product":           self.product,
            "BreadcrumbList":    self.breadcrumb,
            "Organization":      self.organization,
            "WebSite":           self.website,
            "LocalBusiness":     self.local_business,
            "QAPage":            self.qa_page,
            "SoftwareApplication": self.software_app,
        }
        gen_func = generators.get(schema_type, self.article)
        schema_dict = gen_func(**kwargs)
        json_ld = json.dumps(schema_dict, indent=2, ensure_ascii=False)
        html = f'<script type="application/ld+json">\n{json_ld}\n</script>'
        return SchemaOutput(schema_type=schema_type, json_ld=json_ld, html_snippet=html)

    # ── Schema Types ──────────────────────────────────────────────────────────

    def article(self, title: str = "Article Title",
                url: str = "https://example.com/article",
                description: str = "Article description",
                author: str = "Author Name",
                date_published: str = "",
                date_modified: str = "",
                image: str = "https://example.com/image.jpg",
                publisher_name: str = "Publisher",
                publisher_logo: str = "https://example.com/logo.png",
                **_) -> dict:
        today = date.today().isoformat()
        return {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "description": description,
            "url": url,
            "image": image,
            "datePublished": date_published or today,
            "dateModified": date_modified or today,
            "author": {
                "@type": "Person",
                "name": author,
            },
            "publisher": {
                "@type": "Organization",
                "name": publisher_name,
                "logo": {
                    "@type": "ImageObject",
                    "url": publisher_logo,
                },
            },
            "mainEntityOfPage": {
                "@type": "WebPage",
                "@id": url,
            },
        }

    def faq_page(self, faqs: Optional[list[dict]] = None, url: str = "", **_) -> dict:
        """FAQPage schema. faqs = [{'question': '...', 'answer': '...'}]"""
        if faqs is None:
            faqs = [
                {"question": "What is AEO?",
                 "answer": "AEO (Answer Engine Optimization) is the practice of optimizing content to appear in AI-generated answers."},
                {"question": "How does GEO work?",
                 "answer": "GEO (Generative Engine Optimization) helps content rank in AI tools like ChatGPT and Perplexity."},
                {"question": "What is the difference between SEO and AEO?",
                 "answer": "SEO targets traditional search engines while AEO targets AI-powered answer engines."},
            ]
        return {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": faq["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": faq["answer"],
                    },
                }
                for faq in faqs
            ],
        }

    def how_to(self, name: str = "How to Optimize for AEO",
               description: str = "Step-by-step guide",
               steps: Optional[list[dict]] = None,
               total_time: str = "PT30M",
               **_) -> dict:
        if steps is None:
            steps = [
                {"name": "Research target queries",    "text": "Identify question-based keywords your audience is searching."},
                {"name": "Structure content as answers", "text": "Format content with direct, concise answers to common questions."},
                {"name": "Add FAQ schema",             "text": "Implement FAQPage JSON-LD markup on your pages."},
                {"name": "Optimize for featured snippets", "text": "Write 40-60 word answer blocks targeting each question."},
                {"name": "Monitor AI visibility",       "text": "Track your brand mentions in ChatGPT and Perplexity responses."},
            ]
        return {
            "@context": "https://schema.org",
            "@type": "HowTo",
            "name": name,
            "description": description,
            "totalTime": total_time,
            "step": [
                {
                    "@type": "HowToStep",
                    "name": s["name"],
                    "text": s["text"],
                    "position": i + 1,
                }
                for i, s in enumerate(steps)
            ],
        }

    def product(self, name: str = "Product Name",
                description: str = "Product description",
                url: str = "https://example.com/product",
                image: str = "https://example.com/product.jpg",
                price: str = "99.99",
                currency: str = "USD",
                availability: str = "InStock",
                brand: str = "Brand Name",
                rating_value: float = 4.5,
                review_count: int = 128,
                **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": name,
            "description": description,
            "url": url,
            "image": image,
            "brand": {"@type": "Brand", "name": brand},
            "offers": {
                "@type": "Offer",
                "price": price,
                "priceCurrency": currency,
                "availability": f"https://schema.org/{availability}",
                "url": url,
            },
            "aggregateRating": {
                "@type": "AggregateRating",
                "ratingValue": str(rating_value),
                "reviewCount": str(review_count),
            },
        }

    def breadcrumb(self, items: Optional[list[dict]] = None, **_) -> dict:
        """items = [{'name': 'Home', 'url': 'https://example.com'}, ...]"""
        if items is None:
            items = [
                {"name": "Home",     "url": "https://example.com"},
                {"name": "Blog",     "url": "https://example.com/blog"},
                {"name": "SEO Tips", "url": "https://example.com/blog/seo-tips"},
            ]
        return {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "name": item["name"],
                    "item": item["url"],
                }
                for i, item in enumerate(items)
            ],
        }

    def organization(self, name: str = "Organization Name",
                     url: str = "https://example.com",
                     logo: str = "https://example.com/logo.png",
                     description: str = "",
                     social_profiles: Optional[list[str]] = None,
                     **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": name,
            "url": url,
            "logo": logo,
            "description": description,
            "sameAs": social_profiles or [
                "https://twitter.com/example",
                "https://linkedin.com/company/example",
            ],
        }

    def website(self, name: str = "Website Name",
                url: str = "https://example.com",
                search_url: str = "https://example.com/search?q={search_term_string}",
                **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": name,
            "url": url,
            "potentialAction": {
                "@type": "SearchAction",
                "target": {
                    "@type": "EntryPoint",
                    "urlTemplate": search_url,
                },
                "query-input": "required name=search_term_string",
            },
        }

    def local_business(self, name: str = "Business Name",
                       address: str = "123 Main St",
                       city: str = "City",
                       state: str = "State",
                       zip_code: str = "12345",
                       country: str = "US",
                       phone: str = "+1-555-000-0000",
                       url: str = "https://example.com",
                       business_type: str = "LocalBusiness",
                       **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": business_type,
            "name": name,
            "url": url,
            "telephone": phone,
            "address": {
                "@type": "PostalAddress",
                "streetAddress": address,
                "addressLocality": city,
                "addressRegion": state,
                "postalCode": zip_code,
                "addressCountry": country,
            },
        }

    def qa_page(self, question: str = "What is SEO?",
                answer: str = "SEO stands for Search Engine Optimization.",
                url: str = "https://example.com/qa",
                **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": "QAPage",
            "mainEntity": {
                "@type": "Question",
                "name": question,
                "answerCount": 1,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": answer,
                    "url": url,
                },
            },
        }

    def software_app(self, name: str = "App Name",
                     description: str = "App description",
                     url: str = "https://example.com",
                     operating_system: str = "Web",
                     category: str = "WebApplication",
                     price: str = "0",
                     currency: str = "USD",
                     rating: float = 4.5,
                     review_count: int = 250,
                     **_) -> dict:
        return {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": name,
            "description": description,
            "url": url,
            "operatingSystem": operating_system,
            "applicationCategory": category,
            "offers": {
                "@type": "Offer",
                "price": price,
                "priceCurrency": currency,
            },
            "aggregateRating": {
                "@type": "AggregateRating",
                "ratingValue": str(rating),
                "reviewCount": str(review_count),
            },
        }

    def generate_all(self, keyword: str, url: str = "https://example.com",
                     faqs: Optional[list[dict]] = None) -> dict[str, SchemaOutput]:
        """Generate multiple relevant schema types for a page."""
        schemas: dict[str, SchemaOutput] = {}
        schemas["Article"] = self.generate("Article", title=keyword.title(), url=url)
        schemas["FAQPage"] = self.generate("FAQPage", faqs=faqs)
        schemas["HowTo"]   = self.generate("HowTo", name=f"How to {keyword.title()}")
        schemas["BreadcrumbList"] = self.generate("BreadcrumbList")
        return schemas
