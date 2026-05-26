"""
TikTok scraper using Playwright (headless Chromium).
Searches hashtag pages, collects author profile URLs,
then visits each profile to extract bio and contact info.
"""

import asyncio
import json
import random
import re
import time
from datetime import datetime
from typing import Any

from playwright.async_api import async_playwright, Page, Browser

import config
from scrapers.profile_parser import parse_bio, is_russian_uae

TIKTOK_BASE = "https://www.tiktok.com"


async def _random_sleep(min_s: float = 1.5, max_s: float = 4.0):
    await asyncio.sleep(random.uniform(min_s, max_s))


async def _get_page_json(page: Page, url: str) -> dict | None:
    """Navigate and try to extract JSON from TikTok's __NEXT_DATA__ script tag."""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await _random_sleep()
        content = await page.content()
        match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', content, re.S)
        if match:
            return json.loads(match.group(1))
    except Exception:
        pass
    return None


async def _scrape_hashtag(page: Page, tag: str, max_items: int) -> set[str]:
    """Return a set of unique username strings found in a hashtag page."""
    url = f"{TIKTOK_BASE}/tag/{tag}"
    usernames: set[str] = set()

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await _random_sleep(2, 5)

        # Scroll to load more videos
        for _ in range(max(1, max_items // 20)):
            await page.evaluate("window.scrollBy(0, window.innerHeight * 3)")
            await _random_sleep(1.5, 3)

        # Extract author links
        links = await page.query_selector_all("a[href*='/@']")
        for link in links:
            href = await link.get_attribute("href")
            if href:
                match = re.search(r"/@([\w.]+)", href)
                if match:
                    usernames.add(match.group(1))
                    if len(usernames) >= max_items:
                        break
    except Exception as e:
        print(f"  [TikTok] Error scraping #{tag}: {e}")

    return usernames


async def _scrape_profile(page: Page, username: str) -> dict | None:
    """Visit a TikTok profile page and extract available contact info."""
    url = f"{TIKTOK_BASE}/@{username}"
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await _random_sleep()

        # Get follower count
        followers = 0
        follower_el = await page.query_selector('[data-e2e="followers-count"]')
        if follower_el:
            raw = (await follower_el.inner_text()).strip()
            followers = _parse_count(raw)

        # Get bio / description
        bio_el = await page.query_selector('[data-e2e="user-bio"]')
        bio = (await bio_el.inner_text()).strip() if bio_el else ""

        # Get display name
        name_el = await page.query_selector('[data-e2e="user-title"]')
        full_name = (await name_el.inner_text()).strip() if name_el else ""

        # Get website link from bio link area
        website = ""
        link_el = await page.query_selector('[data-e2e="user-link"] a')
        if link_el:
            website = await link_el.get_attribute("href") or ""

        contact = parse_bio(bio, website)

        if not is_russian_uae(bio, full_name):
            return None

        return {
            "Platform": "TikTok",
            "Username": f"@{username}",
            "Full Name": full_name,
            "Followers": followers,
            "Bio": bio,
            "Email": contact["Email"],
            "Phone": contact["Phone"],
            "WhatsApp": contact["WhatsApp"],
            "Telegram Handle": contact["Telegram Handle"],
            "Website": website,
            "Business Email": "",
            "Business Phone": "",
            "Is Business": "",
            "Location": "",
            "Profile URL": url,
            "Last Updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        }
    except Exception as e:
        print(f"  [TikTok] Error fetching @{username}: {e}")
        return None


def _parse_count(raw: str) -> int:
    """Convert TikTok display counts like '12.3K', '1.2M' to integers."""
    raw = raw.strip().upper().replace(",", "")
    try:
        if raw.endswith("K"):
            return int(float(raw[:-1]) * 1_000)
        if raw.endswith("M"):
            return int(float(raw[:-1]) * 1_000_000)
        return int(raw)
    except ValueError:
        return 0


async def _run(verbose: bool) -> list[dict]:
    results: list[dict] = []
    seen: set[str] = set()

    async with async_playwright() as p:
        browser: Browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            viewport={"width": 1280, "height": 800},
        )
        page = await context.new_page()

        for tag in config.TIKTOK_HASHTAGS:
            if verbose:
                print(f"[TikTok] Scraping #{tag} ...")
            usernames = await _scrape_hashtag(page, tag, config.TIKTOK_MAX_PER_HASHTAG)

            for username in usernames:
                if username in seen:
                    continue
                seen.add(username)

                await _random_sleep(config.TIKTOK_DELAY_MIN, config.TIKTOK_DELAY_MAX)
                record = await _scrape_profile(page, username)
                if record is None:
                    continue

                if not (config.FOLLOWER_MIN <= record["Followers"] <= config.FOLLOWER_MAX):
                    continue

                results.append(record)
                if verbose:
                    print(
                        f"  + {record['Username']} ({record['Followers']:,} followers)"
                        f"  email={record['Email'] or '—'}"
                    )

        await browser.close()

    if verbose:
        print(f"[TikTok] Done. {len(results)} profiles collected.")
    return results


def scrape_tiktok(verbose: bool = True) -> list[dict]:
    return asyncio.run(_run(verbose))
