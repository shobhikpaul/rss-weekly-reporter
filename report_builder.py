"""
report_builder.py — Renders the weekly HTML report from a Jinja2 template.
"""

import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

CATEGORY_META = {
    "market_intelligence": {
        "label": "Market Intelligence",
        "short_label": "Market Intel",
        "color": "#1a3a5c",
        "tag_bg": "#e8edf5",
    },
    "finance": {
        "label": "Finance",
        "short_label": "Finance",
        "color": "#1e5631",
        "tag_bg": "#e6f0ea",
    },
    "regulatory": {
        "label": "Regulatory",
        "short_label": "Regulatory",
        "color": "#6b2d2d",
        "tag_bg": "#f5e8e8",
    },
    "environmental_news": {
        "label": "Environmental News",
        "short_label": "Environment",
        "color": "#2d5a3d",
        "tag_bg": "#e8f0eb",
    },
}


def build_report(
    articles_by_category: dict,
    executive_summary: str,
    config: dict,
) -> str:
    """
    Render the HTML report and write it to the output directory.

    Returns the path to the saved HTML file.
    """
    report_cfg = config.get("report", {})
    title = report_cfg.get("title", "Weekly Intelligence Briefing")
    company = report_cfg.get("company_name", "")
    output_dir = report_cfg.get("output_dir", "output")

    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    week_label = f"Week of {now.strftime('%B %d, %Y')}"
    generated_at = now.strftime("%b %d, %Y at %H:%M UTC")

    # Build category context list
    categories = []
    total = 0
    for cat_key, meta in CATEGORY_META.items():
        arts = articles_by_category.get(cat_key, [])
        total += len(arts)
        categories.append(
            {
                "key": cat_key,
                "label": meta["label"],
                "short_label": meta["short_label"],
                "color": meta["color"],
                "tag_bg": meta["tag_bg"],
                "count": len(arts),
                "articles": arts,
            }
        )

    # Jinja2 environment — templates live next to this file
    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=True)
    template = env.get_template("report.html.jinja2")

    html = template.render(
        report_title=title,
        company_name=company,
        week_label=week_label,
        generated_at=generated_at,
        executive_summary=executive_summary,
        categories=categories,
        total_articles=total,
    )

    # Write to file
    filename = f"report_{now.strftime('%Y-%m-%d')}.html"
    output_path = Path(output_dir) / filename

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info("Report saved: %s", output_path)
    return str(output_path)
