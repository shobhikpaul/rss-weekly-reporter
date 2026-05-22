#!/usr/bin/env python3
"""
main.py — Entry point for the RSS Weekly Reporter.

Usage:
  python main.py                  # Run once immediately
  python main.py --schedule       # Run on schedule defined in config.yaml
  python main.py --config PATH    # Use a custom config file path
"""

import argparse
import logging
import os
import sys
from pathlib import Path

import schedule
import time
import yaml
from dotenv import load_dotenv

from feed_reader import fetch_all_feeds
from summarizer import generate_executive_summary
from report_builder import build_report
from emailer import send_report


# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("reporter.log", mode="a"),
    ],
)
logger = logging.getLogger(__name__)


def load_config(path: str = "config/config.yaml") -> dict:
    """Load and return the YAML configuration."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        logger.error("Config file not found: %s", cfg_path)
        sys.exit(1)
    with open(cfg_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_pipeline(config: dict) -> str:
    """
    Full pipeline: fetch → summarize → build → email.

    Returns the path to the generated HTML report.
    """
    logger.info("=" * 60)
    logger.info("RSS WEEKLY REPORTER — starting pipeline")
    logger.info("=" * 60)

    # 1. Fetch feeds
    logger.info("STEP 1/4  Fetching RSS feeds …")
    articles = fetch_all_feeds(config)

    total = sum(len(v) for v in articles.values())
    logger.info("Total articles fetched: %d", total)

    # 2. Generate executive summary
    ai_cfg = config.get("ai", {})
    if ai_cfg.get("use_ai_summary", True):
        logger.info("STEP 2/4  Generating AI executive summary …")
    else:
        logger.info("STEP 2/4  AI summary disabled — using fallback.")
    summary = generate_executive_summary(articles, ai_cfg)

    # 3. Build HTML report
    logger.info("STEP 3/4  Building HTML report …")
    html_path = build_report(articles, summary, config)
    logger.info("Report saved to: %s", html_path)

    # 4. Send email
    logger.info("STEP 4/4  Sending email …")
    sent = send_report(html_path, summary, config)
    if sent:
        logger.info("Email delivered successfully.")
    else:
        logger.info("Email skipped (disabled or failed).")

    logger.info("=" * 60)
    logger.info("DONE  —  Report: %s", html_path)
    logger.info("=" * 60)

    return html_path


def run_scheduled(config: dict):
    """Set up and run the scheduler indefinitely."""
    sched_cfg = config.get("scheduler", {})
    day = sched_cfg.get("day_of_week", "monday").lower()
    run_time = sched_cfg.get("time", "07:00")

    # Map day string → schedule method
    day_map = {
        "monday": schedule.every().monday,
        "tuesday": schedule.every().tuesday,
        "wednesday": schedule.every().wednesday,
        "thursday": schedule.every().thursday,
        "friday": schedule.every().friday,
        "saturday": schedule.every().saturday,
        "sunday": schedule.every().sunday,
    }

    if day not in day_map:
        logger.error("Invalid scheduler day '%s'. Use monday–sunday.", day)
        sys.exit(1)

    day_map[day].at(run_time).do(run_pipeline, config=config)
    logger.info("Scheduler active — will run every %s at %s.", day.capitalize(), run_time)
    logger.info("Press Ctrl+C to stop.\n")

    while True:
        schedule.run_pending()
        time.sleep(30)


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="RSS Weekly Reporter — compile and email an intelligence briefing."
    )
    parser.add_argument(
        "--config",
        default="config/config.yaml",
        help="Path to config YAML file (default: config/config.yaml)",
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run on the schedule defined in config.yaml instead of running once.",
    )
    args = parser.parse_args()

    config = load_config(args.config)

    if args.schedule or config.get("scheduler", {}).get("enabled", False):
        run_scheduled(config)
    else:
        run_pipeline(config)


if __name__ == "__main__":
    main()
