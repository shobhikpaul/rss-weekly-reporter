"""
feed_reader.py — Fetches and parses RSS feeds from configured sources.
"""

import feedparser
import requests
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
import time

logger = logging.getLogger(__name__)


def _parse_entry_date(entry) -> Optional[datetime]:
    """Extract a timezone-aware datetime from a feed entry."""
    for attr in ("published_parsed", "updated_parsed", "created_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except Exception:
                continue
    return None


def fetch_feed(source: dict, max_age_days: int = 7) -> list[dict]:
    """
    Fetch a single RSS feed and return a list of article dicts.

    Args:
        source: dict with keys 'name' and 'url'
        max_age_days: ignore articles older than this

    Returns:
        List of article dicts with keys:
          title, url, summary, published, source_name
    """
    name = source.get("name", "Unknown")
    url = source.get("url", "")
    articles = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)

    if not url:
        logger.warning("Feed '%s' has no URL — skipping.", name)
        return articles

    try:
        logger.info("Fetching: %s (%s)", name, url)
        # feedparser handles most feed formats; pass a timeout via requests first
        headers = {"User-Agent": "Mozilla/5.0 (RSS Reader Bot/1.0)"}
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.text)

        for entry in parsed.entries:
            pub_date = _parse_entry_date(entry)

            # Skip if older than cutoff (only when we have a date)
            if pub_date and pub_date < cutoff:
                continue

            title = getattr(entry, "title", "No title").strip()
            link = getattr(entry, "link", "")
            # Prefer summary, fall back to content
            summary = ""
            if hasattr(entry, "summary"):
                summary = entry.summary
            elif hasattr(entry, "content"):
                summary = entry.content[0].get("value", "")

            # Strip basic HTML tags from summary
            import re
            summary = re.sub(r"<[^>]+>", " ", summary).strip()
            summary = re.sub(r"\s+", " ", summary)
            # Truncate very long summaries
            if len(summary) > 600:
                summary = summary[:597] + "…"

            articles.append(
                {
                    "title": title,
                    "url": link,
                    "summary": summary,
                    "published": pub_date.strftime("%b %d, %Y") if pub_date else "Date unknown",
                    "source_name": name,
                }
            )

        logger.info("  → %d articles from %s", len(articles), name)

    except requests.exceptions.Timeout:
        logger.warning("Timeout fetching '%s' — skipping.", name)
    except requests.exceptions.HTTPError as e:
        logger.warning("HTTP error for '%s': %s — skipping.", name, e)
    except Exception as e:
        logger.warning("Failed to fetch '%s': %s", name, e)

    return articles


def fetch_all_feeds(config: dict) -> dict[str, list[dict]]:
    """
    Fetch all feeds defined in config and return categorised articles.

    Returns:
        {
          "market_intelligence": [...],
          "finance": [...],
          "regulatory": [...],
          "environmental_news": [...],
        }
    """
    feeds_config = config.get("feeds", {})
    max_age = config.get("report", {}).get("article_age_days", 7)
    max_per_cat = config.get("report", {}).get("max_articles_per_category", 8)

    result: dict[str, list[dict]] = {}

    category_labels = {
        "market_intelligence": "Market Intelligence",
        "finance": "Finance",
        "regulatory": "Regulatory",
        "environmental_news": "Environmental News",
    }

    for cat_key, label in category_labels.items():
        sources = feeds_config.get(cat_key, [])
        all_articles: list[dict] = []

        for source in sources:
            fetched = fetch_feed(source, max_age_days=max_age)
            all_articles.extend(fetched)
            time.sleep(0.3)  # gentle rate limiting

        # De-duplicate by URL
        seen_urls: set[str] = set()
        unique: list[dict] = []
        for art in all_articles:
            if art["url"] not in seen_urls:
                seen_urls.add(art["url"])
                unique.append(art)

        # Cap at max per category
        result[cat_key] = unique[:max_per_cat]
        logger.info("Category '%s': %d articles (after dedup & cap)", label, len(result[cat_key]))

    return result
