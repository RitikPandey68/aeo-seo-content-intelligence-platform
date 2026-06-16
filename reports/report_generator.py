"""
Report Generator
================
Generates comprehensive audit reports in:
  - HTML (rich, visual report with charts)
  - JSON (machine-readable, for API consumption)
  - Markdown (for documentation/GitHub)
  - CSV (for spreadsheet analysis)

Combines all module outputs into a unified audit report.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, Any

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).parent / "output"


def _to_dict(obj: Any) -> Any:
    """Recursively convert dataclasses and objects to dicts."""
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _to_dict(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [_to_dict(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _to_dict(v) for k, v in obj.items()}
    return obj


class ReportGenerator:
    """Generates multi-format audit reports from analysis results."""

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir) if output_dir else REPORTS_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_full_report(self, audit_data: dict, format: str = "json") -> str:
        """
        Generate a full audit report.
        audit_data: dict containing keys from all audit modules.
        Returns path to generated report file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        url_slug  = audit_data.get("url", "report").replace("https://", "").replace("/", "_")[:30]
        filename  = f"audit_{url_slug}_{timestamp}"

        if format == "json":
            return self._generate_json(audit_data, filename)
        elif format == "html":
            return self._generate_html(audit_data, filename)
        elif format == "markdown":
            return self._generate_markdown(audit_data, filename)
        elif format == "csv":
            return self._generate_csv(audit_data, filename)
        else:
            return self._generate_json(audit_data, filename)

    # ── JSON Report ───────────────────────────────────────────────────────────

    def _generate_json(self, data: dict, filename: str) -> str:
        path = self.output_dir / f"{filename}.json"
        serializable = {k: _to_dict(v) for k, v in data.items()}
        serializable["generated_at"] = datetime.now().isoformat()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(serializable, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"JSON report: {path}")
        return str(path)

    # ── Markdown Report ───────────────────────────────────────────────────────

    def _generate_markdown(self, data: dict, filename: str) -> str:
        path  = self.output_dir / f"{filename}.md"
        lines = [
            "# AEO & SEO Audit Report",
            f"**Generated:** {datetime.now().strftime('%B %d, %Y %H:%M')}",
            f"**URL:** {data.get('url', 'N/A')}",
            f"**Keywords:** {', '.join(data.get('keywords', []))}",
            "",
            "---",
            "",
        ]

        # Score Summary
        if scores := data.get("scores", {}):
            lines += ["## 📊 Score Summary", ""]
            lines += ["| Metric | Score | Grade | Band |", "|--------|-------|-------|------|"]
            for name, report in scores.items():
                if hasattr(report, "score"):
                    s = report.score
                    lines.append(f"| {name.upper()} | {s.total}/100 | {s.grade} | {s.band} |")
            lines.append("")

        # AEO Report
        if aeo := data.get("aeo_report"):
            lines += [
                "## 🎯 AEO Analysis",
                f"**Score:** {aeo.score.total}/100 ({aeo.score.band})",
                f"**FAQ Schema:** {'✅' if aeo.has_faq_schema else '❌'}",
                f"**HowTo Schema:** {'✅' if aeo.has_howto_schema else '❌'}",
                "",
                "### Recommendations",
            ]
            for rec in aeo.recommendations:
                lines.append(f"- {rec}")
            lines.append("")

        # GEO Report
        if geo := data.get("geo_report"):
            lines += [
                "## 🤖 GEO Analysis",
                f"**Score:** {geo.score.total}/100 ({geo.score.band})",
                f"**AI Mention Rate:** {geo.ai_mention_rate * 100:.1f}%",
                "",
                "### Recommendations",
            ]
            for rec in geo.recommendations:
                lines.append(f"- {rec}")
            lines.append("")

        # Keywords
        if kw_report := data.get("keyword_report"):
            lines += [
                "## 🔑 Keyword Rankings",
                f"**Total Clicks:** {kw_report.total_clicks:,}",
                f"**Total Impressions:** {kw_report.total_impressions:,}",
                f"**Avg CTR:** {kw_report.avg_ctr}%",
                f"**Avg Position:** {kw_report.avg_position}",
                "",
                "| Keyword | Position | Clicks | Impressions | CTR |",
                "|---------|----------|--------|-------------|-----|",
            ]
            for kw in kw_report.keywords[:10]:
                lines.append(f"| {kw.keyword} | {kw.position} | {kw.clicks:,} | {kw.impressions:,} | {kw.ctr}% |")
            lines.append("")

        # CWV
        if cwv := data.get("cwv_report"):
            lines += [
                "## ⚡ Core Web Vitals",
                f"**Performance Score:** {cwv.performance_score}/100",
                "",
                "| Metric | Value | Rating |",
                "|--------|-------|--------|",
            ]
            for m in cwv.metrics:
                emoji = "🟢" if m.rating == "good" else "🟡" if m.rating == "needs-improvement" else "🔴"
                lines.append(f"| {m.description} | {m.value}{m.unit} | {emoji} {m.rating} |")
            lines.append("")

        content = "\n".join(lines)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Markdown report: {path}")
        return str(path)

    # ── HTML Report ───────────────────────────────────────────────────────────

    def _generate_html(self, data: dict, filename: str) -> str:
        path  = self.output_dir / f"{filename}.html"
        url   = data.get("url", "N/A")
        kws   = ", ".join(data.get("keywords", []))
        now   = datetime.now().strftime("%B %d, %Y %H:%M")

        aeo   = data.get("aeo_report")
        geo   = data.get("geo_report")
        onp   = data.get("onpage_report")
        cwv   = data.get("cwv_report")
        kwr   = data.get("keyword_report")

        aeo_score = aeo.score.total if aeo else 0
        geo_score = geo.score.total if geo else 0
        onp_score = onp.score.total if onp else 0
        cwv_score = cwv.performance_score if cwv else 0

        def score_color(s: float) -> str:
            if s >= 80: return "#00d4aa"
            if s >= 60: return "#f59e0b"
            return "#ef4444"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AEO & SEO Audit Report — {url}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
  :root {{
    --bg: #0f0f1a; --card: #1a1a2e; --border: #2d2d4e;
    --text: #e2e8f0; --muted: #94a3b8;
    --accent: #6366f1; --green: #00d4aa; --yellow: #f59e0b; --red: #ef4444;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }}
  .container {{ max-width: 1200px; margin: 0 auto; padding: 2rem; }}
  header {{ text-align: center; padding: 3rem 0 2rem; border-bottom: 1px solid var(--border); margin-bottom: 2rem; }}
  header h1 {{ font-size: 2rem; font-weight: 700; background: linear-gradient(135deg, #6366f1, #8b5cf6, #06b6d4); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  header p {{ color: var(--muted); margin-top: 0.5rem; }}
  .scores-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; margin-bottom: 2rem; }}
  .score-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 1.5rem; text-align: center; transition: transform 0.2s; }}
  .score-card:hover {{ transform: translateY(-4px); }}
  .score-circle {{ width: 90px; height: 90px; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin: 0 auto 1rem; font-size: 1.6rem; font-weight: 700; }}
  .score-label {{ font-size: 0.85rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .section {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem; }}
  .section h2 {{ font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th {{ background: rgba(99,102,241,0.1); padding: 0.6rem 1rem; text-align: left; font-size: 0.8rem; color: var(--muted); text-transform: uppercase; }}
  td {{ padding: 0.6rem 1rem; border-top: 1px solid var(--border); font-size: 0.9rem; }}
  .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }}
  .badge-good {{ background: rgba(0,212,170,0.15); color: #00d4aa; }}
  .badge-warn {{ background: rgba(245,158,11,0.15); color: #f59e0b; }}
  .badge-bad  {{ background: rgba(239,68,68,0.15); color: #ef4444; }}
  .rec-list {{ list-style: none; }}
  .rec-list li {{ padding: 0.5rem 0; border-top: 1px solid var(--border); font-size: 0.9rem; }}
  .rec-list li:first-child {{ border-top: none; }}
  footer {{ text-align: center; color: var(--muted); font-size: 0.8rem; padding: 2rem 0; border-top: 1px solid var(--border); margin-top: 2rem; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>AEO & SEO Content Intelligence Report</h1>
    <p><strong>{url}</strong> &nbsp;|&nbsp; Keywords: {kws} &nbsp;|&nbsp; Generated: {now}</p>
  </header>

  <!-- Score Cards -->
  <div class="scores-grid">
    <div class="score-card">
      <div class="score-circle" style="background:radial-gradient(circle, {score_color(aeo_score)}22, {score_color(aeo_score)}11); border: 3px solid {score_color(aeo_score)};">
        {aeo_score}
      </div>
      <div class="score-label">AEO Score</div>
      <div style="color:{score_color(aeo_score)};font-weight:600;margin-top:0.3rem">{aeo.score.band if aeo else 'N/A'}</div>
    </div>
    <div class="score-card">
      <div class="score-circle" style="background:radial-gradient(circle, {score_color(geo_score)}22, {score_color(geo_score)}11); border: 3px solid {score_color(geo_score)};">
        {geo_score}
      </div>
      <div class="score-label">GEO Score</div>
      <div style="color:{score_color(geo_score)};font-weight:600;margin-top:0.3rem">{geo.score.band if geo else 'N/A'}</div>
    </div>
    <div class="score-card">
      <div class="score-circle" style="background:radial-gradient(circle, {score_color(onp_score)}22, {score_color(onp_score)}11); border: 3px solid {score_color(onp_score)};">
        {onp_score}
      </div>
      <div class="score-label">On-Page Score</div>
      <div style="color:{score_color(onp_score)};font-weight:600;margin-top:0.3rem">{onp.score.band if onp else 'N/A'}</div>
    </div>
    <div class="score-card">
      <div class="score-circle" style="background:radial-gradient(circle, {score_color(cwv_score)}22, {score_color(cwv_score)}11); border: 3px solid {score_color(cwv_score)};">
        {cwv_score}
      </div>
      <div class="score-label">CWV Score</div>
      <div style="color:{score_color(cwv_score)};font-weight:600;margin-top:0.3rem">{'Good' if cwv_score >= 80 else 'Fair' if cwv_score >= 50 else 'Poor'}</div>
    </div>
  </div>

  <!-- CWV Metrics -->
  {self._html_cwv_section(cwv)}

  <!-- Keyword Rankings -->
  {self._html_keywords_section(kwr)}

  <!-- Recommendations -->
  {self._html_recs_section(aeo, geo, onp)}

  <footer>
    <p>Generated by <strong>AEO & SEO Content Intelligence Platform</strong> | github.com/RitikPandey68</p>
  </footer>
</div>
</body>
</html>"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        logger.info(f"HTML report: {path}")
        return str(path)

    def _html_cwv_section(self, cwv) -> str:
        if not cwv:
            return ""
        rows = ""
        for m in cwv.metrics:
            badge = "badge-good" if m.rating == "good" else "badge-warn" if m.rating == "needs-improvement" else "badge-bad"
            rows += f"<tr><td>{m.description}</td><td>{m.value}{m.unit}</td><td><span class='badge {badge}'>{m.rating}</span></td></tr>"
        return f"""<div class="section">
<h2>⚡ Core Web Vitals</h2>
<table><tr><th>Metric</th><th>Value</th><th>Rating</th></tr>{rows}</table>
</div>"""

    def _html_keywords_section(self, kwr) -> str:
        if not kwr:
            return ""
        rows = ""
        for kw in (kwr.keywords or [])[:10]:
            badge = "badge-good" if kw.position <= 5 else "badge-warn" if kw.position <= 20 else "badge-bad"
            rows += f"<tr><td>{kw.keyword}</td><td><span class='badge {badge}'>#{kw.position}</span></td><td>{kw.clicks:,}</td><td>{kw.impressions:,}</td><td>{kw.ctr}%</td></tr>"
        return f"""<div class="section">
<h2>🔑 Keyword Rankings</h2>
<table><tr><th>Keyword</th><th>Position</th><th>Clicks</th><th>Impressions</th><th>CTR</th></tr>{rows}</table>
</div>"""

    def _html_recs_section(self, aeo, geo, onp) -> str:
        all_recs = []
        if aeo:
            all_recs.extend(aeo.recommendations[:3])
        if geo:
            all_recs.extend(geo.recommendations[:3])
        if onp:
            all_recs.extend(onp.recommendations[:3])
        if not all_recs:
            return ""
        items = "".join(f"<li>{r}</li>" for r in all_recs)
        return f"""<div class="section">
<h2>📋 Top Recommendations</h2>
<ul class="rec-list">{items}</ul>
</div>"""

    # ── CSV ───────────────────────────────────────────────────────────────────

    def _generate_csv(self, data: dict, filename: str) -> str:
        import csv
        path = self.output_dir / f"{filename}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Metric", "Value"])
            writer.writerow(["URL", data.get("url", "")])
            writer.writerow(["Generated", datetime.now().isoformat()])
            if aeo := data.get("aeo_report"):
                writer.writerow(["AEO Score", aeo.score.total])
                writer.writerow(["AEO Grade", aeo.score.grade])
                writer.writerow(["AEO Band", aeo.score.band])
            if geo := data.get("geo_report"):
                writer.writerow(["GEO Score", geo.score.total])
                writer.writerow(["GEO Band", geo.score.band])
            if onp := data.get("onpage_report"):
                writer.writerow(["OnPage Score", onp.score.total])
                writer.writerow(["Word Count", onp.word_count])
                writer.writerow(["Keyword Density", onp.keyword_density_pct])
            if kwr := data.get("keyword_report"):
                writer.writerow([])
                writer.writerow(["Keyword", "Position", "Clicks", "Impressions", "CTR"])
                for kw in kwr.keywords[:20]:
                    writer.writerow([kw.keyword, kw.position, kw.clicks, kw.impressions, kw.ctr])
        logger.info(f"CSV report: {path}")
        return str(path)
