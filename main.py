"""
Entry point for the Russian UAE influencer scraper.

Usage:
    python main.py                          # all platforms
    python main.py --platform instagram
    python main.py --platform tiktok
    python main.py --platform telegram
    python main.py --dry-run               # print results, skip sheet write
    python main.py --no-sheets             # local Excel only
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Force UTF-8 output so Cyrillic hashtags print correctly on Windows
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")

from dotenv import load_dotenv

load_dotenv()

# Ensure data/ and output/ directories exist
Path("data").mkdir(exist_ok=True)
Path("output").mkdir(exist_ok=True)


def _check_env(keys: list[str]) -> list[str]:
    return [k for k in keys if not os.environ.get(k)]


def run(platforms: list[str], dry_run: bool, no_sheets: bool, verbose: bool) -> None:
    all_records: list[dict] = []

    # ── Instagram ─────────────────────────────────────────────────────────────
    if "instagram" in platforms:
        missing = _check_env(["APIFY_API_TOKEN"])
        if missing:
            print("[Instagram] Skipping — APIFY_API_TOKEN not set in .env")
        else:
            from scrapers.instagram_scraper import scrape_instagram
            records = scrape_instagram(verbose=verbose)
            all_records.extend(records)

    # ── TikTok ────────────────────────────────────────────────────────────────
    if "tiktok" in platforms:
        from scrapers.tiktok_scraper import scrape_tiktok
        records = scrape_tiktok(verbose=verbose)
        all_records.extend(records)

    # ── Telegram ──────────────────────────────────────────────────────────────
    if "telegram" in platforms:
        missing = _check_env(["TELEGRAM_API_ID", "TELEGRAM_API_HASH"])
        if missing:
            print(f"[Telegram] Skipping — missing env vars: {', '.join(missing)}")
        else:
            from scrapers.telegram_scraper import scrape_telegram
            records = scrape_telegram(verbose=verbose)
            all_records.extend(records)

    if not all_records:
        print("\nNo profiles collected. Check credentials and config.")
        return

    # ── Deduplicate across platforms ──────────────────────────────────────────
    seen: set[str] = set()
    deduped: list[dict] = []
    for r in all_records:
        key = f"{r['Platform']}::{r['Username']}"
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    print(f"\n{'='*60}")
    print(f"Total unique profiles collected: {len(deduped)}")
    with_email = sum(1 for r in deduped if r.get("Email") or r.get("Business Email"))
    with_phone = sum(1 for r in deduped if r.get("Phone") or r.get("Business Phone"))
    print(f"  With email:   {with_email}")
    print(f"  With phone:   {with_phone}")
    print(f"  With WhatsApp: {sum(1 for r in deduped if r.get('WhatsApp'))}")
    print(f"  With Telegram: {sum(1 for r in deduped if r.get('Telegram Handle'))}")
    print(f"{'='*60}\n")

    if dry_run:
        print("[Dry run] Sample records:")
        for r in deduped[:5]:
            print(
                f"  {r['Platform']:10s} {r['Username']:30s} "
                f"followers={r['Followers']:>8,}  email={r['Email'] or '—'}"
            )
        return

    # ── Export ────────────────────────────────────────────────────────────────
    from exporters.sheets_exporter import export_to_sheets, export_to_excel

    # Always save a local Excel backup
    export_to_excel(deduped)

    # Save to Google Sheets unless --no-sheets
    if not no_sheets:
        missing = _check_env(["GOOGLE_SPREADSHEET_ID"])
        if missing:
            print("[Sheets] Skipping — GOOGLE_SPREADSHEET_ID not set in .env")
        else:
            url = export_to_sheets(deduped)
            if url:
                print(f"\nGoogle Sheet: {url}")

    # Save JSON cache
    cache_path = "data/profiles_cache.json"
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(deduped, f, ensure_ascii=False, indent=2)
    print(f"Cache saved: {cache_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape Russian UAE influencer contact details"
    )
    parser.add_argument(
        "--platform",
        choices=["instagram", "tiktok", "telegram"],
        help="Scrape only this platform (default: all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print sample results without writing to sheets",
    )
    parser.add_argument(
        "--no-sheets",
        action="store_true",
        help="Skip Google Sheets — save Excel + JSON only",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress per-profile log lines",
    )
    args = parser.parse_args()

    platforms = (
        [args.platform] if args.platform else ["instagram", "tiktok", "telegram"]
    )

    run(
        platforms=platforms,
        dry_run=args.dry_run,
        no_sheets=args.no_sheets,
        verbose=not args.quiet,
    )


if __name__ == "__main__":
    main()
