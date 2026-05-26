"""
Telegram scraper using Telethon.
Joins / reads public Russian UAE groups, iterates members,
and extracts usernames + any publicly visible bio/contact info.

NOTE: Only scans PUBLIC groups. No private group data is accessed.
"""

import asyncio
import os
import re
from datetime import datetime

from telethon import TelegramClient
from telethon.errors import (
    ChannelPrivateError,
    FloodWaitError,
    UsernameInvalidError,
    UsernameNotOccupiedError,
)
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import User, Channel

import config
from scrapers.profile_parser import parse_bio, is_russian_uae


def _make_client() -> TelegramClient:
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    phone = os.environ.get("TELEGRAM_PHONE", "")
    return TelegramClient("data/telegram_session", api_id, api_hash)


def _user_to_record(user: User, bio: str = "") -> dict:
    username = f"@{user.username}" if user.username else ""
    full_name = " ".join(filter(None, [user.first_name, user.last_name]))
    phone = getattr(user, "phone", "") or ""

    contact = parse_bio(bio)
    # Phone from Telegram profile takes precedence if found
    if phone and not contact["Phone"]:
        contact["Phone"] = f"+{phone}"

    profile_url = f"https://t.me/{user.username}" if user.username else ""

    return {
        "Platform": "Telegram",
        "Username": username,
        "Full Name": full_name,
        "Followers": 0,  # Telegram doesn't expose subscriber counts for users
        "Bio": bio,
        "Email": contact["Email"],
        "Phone": contact["Phone"],
        "WhatsApp": contact["WhatsApp"],
        "Telegram Handle": username,
        "Website": "",
        "Business Email": "",
        "Business Phone": "",
        "Is Business": "",
        "Location": "",
        "Profile URL": profile_url,
        "Last Updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }


async def _fetch_user_bio(client: TelegramClient, user: User) -> str:
    try:
        full = await client(GetFullUserRequest(user.id))
        return full.full_user.about or ""
    except Exception:
        return ""


async def _scrape_group(
    client: TelegramClient,
    group_username: str,
    max_members: int,
    verbose: bool,
) -> list[dict]:
    records = []
    try:
        entity = await client.get_entity(group_username)
    except (UsernameInvalidError, UsernameNotOccupiedError, ChannelPrivateError) as e:
        print(f"  [Telegram] Cannot access {group_username}: {e}")
        return []
    except Exception as e:
        print(f"  [Telegram] Error resolving {group_username}: {e}")
        return []

    if verbose:
        print(f"[Telegram] Scanning {group_username} ...")

    try:
        count = 0
        async for member in client.iter_participants(entity, limit=max_members):
            if not isinstance(member, User):
                continue
            if member.bot or member.deleted:
                continue

            try:
                bio = await _fetch_user_bio(client, member)
            except FloodWaitError as e:
                print(f"  [Telegram] Rate limited — sleeping {e.seconds}s")
                await asyncio.sleep(e.seconds + 5)
                bio = ""

            full_name = " ".join(filter(None, [member.first_name, member.last_name]))
            if not is_russian_uae(bio, full_name):
                continue

            record = _user_to_record(member, bio)
            records.append(record)
            count += 1

            if verbose and count % 20 == 0:
                print(f"  [Telegram] {group_username}: {count} Russian UAE profiles so far")

    except ChannelPrivateError:
        print(f"  [Telegram] {group_username} became private — skipping")
    except Exception as e:
        print(f"  [Telegram] Error iterating {group_username}: {e}")

    return records


async def _run(verbose: bool) -> list[dict]:
    client = _make_client()
    await client.start(phone=lambda: os.environ.get("TELEGRAM_PHONE", input("Phone: ")))

    all_records: list[dict] = []
    seen_ids: set[str] = set()

    for group in config.TELEGRAM_GROUPS:
        records = await _scrape_group(
            client, group, config.TELEGRAM_MAX_MEMBERS, verbose
        )
        for r in records:
            key = r["Username"] or r["Full Name"]
            if key and key not in seen_ids:
                seen_ids.add(key)
                all_records.append(r)

    await client.disconnect()

    if verbose:
        print(f"[Telegram] Done. {len(all_records)} unique profiles collected.")

    return all_records


def scrape_telegram(verbose: bool = True) -> list[dict]:
    return asyncio.run(_run(verbose))
