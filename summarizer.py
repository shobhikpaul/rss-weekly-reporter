"""
summarizer.py — Generates an AI executive summary using the Anthropic API.
"""

import os
import logging
from typing import Optional
import anthropic

logger = logging.getLogger(__name__)

CATEGORY_LABELS = {
    "market_intelligence": "Market Intelligence",
    "finance": "Finance",
    "regulatory": "Regulatory",
    "environmental_news": "Environmental News",
}


def _build_prompt(articles_by_category: dict, ai_config: dict) -> str:
    """Build the prompt sent to Claude."""
    focus_themes = ai_config.get("focus_themes", [])
    summary_length = ai_config.get("summary_length", "concise")

    lines = ["You are a senior analyst writing an executive briefing for a C-suite audience.\n"]
    lines.append("Below are this week's top news articles grouped by category.\n")
    lines.append("=" * 60)

    for cat_key, label in CATEGORY_LABELS.items():
        articles = articles_by_category.get(cat_key, [])
        if not articles:
            continue
        lines.append(f"\n## {label}\n")
        for i, art in enumerate(articles, 1):
            lines.append(f"{i}. [{art['source_name']}] {art['title']}")
            if art.get("summary"):
                lines.append(f"   {art['summary'][:300]}")
            lines.append("")

    lines.append("=" * 60)
    lines.append("\nInstructions:")
    lines.append(
        f"Write a {'concise 3-4 paragraph' if summary_length == 'concise' else 'detailed 5-7 paragraph'} "
        "executive summary of the most important developments across all categories."
    )
    if focus_themes:
        lines.append(f"Pay particular attention to these themes: {', '.join(focus_themes)}.")
    lines.append(
        "Highlight cross-category signals, emerging risks, and notable opportunities. "
        "Use plain English — no bullet points, no headers. "
        "Speak directly to a CEO who has 90 seconds to read this."
    )

    return "\n".join(lines)


def generate_executive_summary(
    articles_by_category: dict,
    ai_config: dict,
    api_key: Optional[str] = None,
) -> str:
    """
    Call the Anthropic API and return an executive summary string.

    Falls back to a placeholder if the API key is missing or call fails.
    """
    key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
    if not key:
        logger.warning("No ANTHROPIC_API_KEY found — skipping AI summary.")
        return _fallback_summary(articles_by_category)

    prompt = _build_prompt(articles_by_category, ai_config)

    try:
        client = anthropic.Anthropic(api_key=key)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )
        summary = message.content[0].text.strip()
        logger.info("AI executive summary generated (%d chars).", len(summary))
        return summary

    except Exception as e:
        logger.error("AI summary failed: %s", e)
        return _fallback_summary(articles_by_category)


def _fallback_summary(articles_by_category: dict) -> str:
    """Plain-text fallback when AI is unavailable."""
    total = sum(len(v) for v in articles_by_category.values())
    parts = []
    for cat_key, label in CATEGORY_LABELS.items():
        n = len(articles_by_category.get(cat_key, []))
        if n:
            parts.append(f"{n} {label} article{'s' if n != 1 else ''}")
    counts = ", ".join(parts)
    return (
        f"This week's briefing compiled {total} articles across all monitored categories "
        f"({counts}). AI summary generation was unavailable — please review the articles "
        "below for the full picture. To enable AI summaries, add your ANTHROPIC_API_KEY "
        "to the .env file."
    )
