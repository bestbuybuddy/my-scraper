"""
Instagram scraper using Apify cloud actors.
No Instagram account required — Apify handles all anti-bot measures.

Actors used:
  1. apify/instagram-hashtag-scraper  → collects usernames from hashtags
  2. apify/instagram-profile-scraper  → fetches full profile details in batch
"""

import os
from datetime import datetime

from apify_client import ApifyClient

import config
from scrapers.profile_parser import parse_bio, is_russian_uae


def _make_client() -> ApifyClient:
    token = os.environ.get("APIFY_API_TOKEN", "").strip()
    if not token:
        raise ValueError(
            "APIFY_API_TOKEN is not set in .env\n"
            "Get your token at: https://console.apify.com/account/integrations"
        )
    return ApifyClient(token)


def _collect_usernames_from_hashtags(client: ApifyClient, verbose: bool) -> set[str]:
    """Run hashtag scraper across all configured hashtags, return unique usernames."""
    usernames: set[str] = set()

    # Process in batches of 5 hashtags per Apify run to save credits
    hashtags = config.INSTAGRAM_HASHTAGS
    batch_size = 5

    for i in range(0, len(hashtags), batch_size):
        batch = hashtags[i : i + batch_size]
        if verbose:
            print(f"[Instagram/Apify] Scraping hashtags: {[f'#{t}' for t in batch]}")

        run_input = {
            "hashtags": batch,
            "resultsLimit": config.INSTAGRAM_MAX_PER_HASHTAG,
            "addParentData": False,
        }

        try:
            run = client.actor("apify/instagram-hashtag-scraper").call(
                run_input=run_input,
            )
            for item in client.dataset(run.default_dataset_id).iterate_items():
                username = (
                    item.get("ownerUsername")
                    or item.get("username")
                    or (item.get("owner") or {}).get("username")
                    or ""
                )
                if username:
                    usernames.add(username.lower())
        except Exception as e:
            print(f"  [Instagram/Apify] Error on batch {batch}: {e}")
            continue

    if verbose:
        print(f"[Instagram/Apify] Found {len(usernames)} unique usernames across all hashtags.")
    return usernames


def _fetch_profiles(
    client: ApifyClient, usernames: list[str], verbose: bool
) -> list[dict]:
    """Run profile scraper on a list of usernames, return raw profile dicts."""
    profiles = []

    # Process in batches of 50 to stay within timeouts
    batch_size = 50
    for i in range(0, len(usernames), batch_size):
        batch = usernames[i : i + batch_size]
        if verbose:
            print(
                f"[Instagram/Apify] Fetching profiles {i+1}–{i+len(batch)} "
                f"of {len(usernames)} ..."
            )
        run_input = {"usernames": batch}
        try:
            run = client.actor("apify/instagram-profile-scraper").call(
                run_input=run_input,
            )
            for item in client.dataset(run.default_dataset_id).iterate_items():
                profiles.append(item)
        except Exception as e:
            print(f"  [Instagram/Apify] Error fetching profile batch: {e}")
            continue

    return profiles


def _profile_to_record(raw: dict) -> dict:
    """Convert Apify profile-scraper item to our flat schema dict."""
    bio = raw.get("biography") or raw.get("bio") or ""
    external_url = raw.get("externalUrl") or raw.get("website") or ""
    username = raw.get("username") or ""
    full_name = raw.get("fullName") or raw.get("full_name") or ""
    followers = raw.get("followersCount") or raw.get("followers") or 0
    location = raw.get("cityName") or raw.get("city") or ""
    biz_email = raw.get("businessEmail") or raw.get("business_email") or ""
    biz_phone = raw.get("businessPhoneNumber") or raw.get("business_phone") or ""
    is_business = raw.get("isBusinessAccount") or raw.get("is_business") or False

    contact = parse_bio(bio, external_url)

    # Merge business email if not already in contact
    if biz_email and biz_email not in contact["Email"]:
        contact["Email"] = (
            f"{contact['Email']}; {biz_email}".strip("; ")
        )

    return {
        "Platform": "Instagram",
        "Username": f"@{username}",
        "Full Name": full_name,
        "Followers": int(followers),
        "Bio": bio,
        "Email": contact["Email"],
        "Phone": contact["Phone"],
        "WhatsApp": contact["WhatsApp"],
        "Telegram Handle": contact["Telegram Handle"],
        "Website": external_url,
        "Business Email": biz_email,
        "Business Phone": biz_phone,
        "Is Business": "Yes" if is_business else "No",
        "Location": location,
        "Profile URL": f"https://www.instagram.com/{username}/",
        "Last Updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }


def scrape_instagram(verbose: bool = True) -> list[dict]:
    """
    Main entry point.
    1. Collect usernames from all configured hashtags via Apify.
    2. Batch-fetch full profiles.
    3. Filter to Russian + UAE profiles.
    4. Return list of flat record dicts.
    """
    client = _make_client()

    # Step 1: collect usernames
    usernames = _collect_usernames_from_hashtags(client, verbose)
    if not usernames:
        print("[Instagram/Apify] No usernames found — check your hashtags or API token.")
        return []

    # Step 2: fetch full profiles in batches
    raw_profiles = _fetch_profiles(client, list(usernames), verbose)
    if verbose:
        print(f"[Instagram/Apify] Fetched {len(raw_profiles)} profiles, applying filters ...")

    # Step 3: filter and convert
    results = []
    for raw in raw_profiles:
        record = _profile_to_record(raw)

        # Russian + UAE filter
        if not is_russian_uae(record["Bio"], record["Full Name"], record["Location"]):
            continue

        # Follower range filter
        if not (config.FOLLOWER_MIN <= record["Followers"] <= config.FOLLOWER_MAX):
            continue

        results.append(record)
        if verbose:
            print(
                f"  + {record['Username']} ({record['Followers']:,} followers)"
                f"  email={record['Email'] or '—'}"
            )

    if verbose:
        print(f"[Instagram/Apify] Done. {len(results)} Russian UAE profiles collected.")

    return results
