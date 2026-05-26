"""
Extracts contact details from social media bio text using regex patterns.
"""

import re
from typing import Optional
from urllib.parse import urlparse


EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

# Matches international phone numbers including UAE (+971), Russia (+7), etc.
PHONE_RE = re.compile(
    r"(?<!\w)"                          # not preceded by word char
    r"(\+?(?:971|7|380|375|998|992|994|995|996|998|1)[\s\-]?)?"  # country code
    r"(?:\(?\d{2,4}\)?[\s\-]?)"        # area code
    r"\d{3}[\s\-]?\d{2}[\s\-]?\d{2}"  # number body
    r"(?!\w)",                          # not followed by word char
    re.VERBOSE,
)

# WhatsApp: wa.me links or explicit "whatsapp" + number mentions
WHATSAPP_RE = re.compile(
    r"(?:wa\.me/|whatsapp[:\s]+|📱\s*|💬\s*)(\+?[\d\s\-\(\)]{7,20})",
    re.IGNORECASE,
)

WHATSAPP_LINK_RE = re.compile(r"wa\.me/\+?[\d]+", re.IGNORECASE)

# Telegram: @handle or t.me/handle mentions
TELEGRAM_RE = re.compile(
    r"(?:t(?:elegram)?\.me/|@)([A-Za-z]\w{4,31})",
    re.IGNORECASE,
)

# Linktree and common link-in-bio services
LINKTREE_RE = re.compile(r"linktr\.ee/[\w\-\.]+", re.IGNORECASE)


def extract_emails(text: str) -> list[str]:
    if not text:
        return []
    return list(dict.fromkeys(EMAIL_RE.findall(text)))


def extract_phones(text: str) -> list[str]:
    if not text:
        return []
    raw = PHONE_RE.findall(text)
    # findall returns tuples because of the optional group — flatten
    phones = []
    for match in PHONE_RE.finditer(text):
        number = re.sub(r"[\s\-\(\)]", "", match.group())
        if len(re.sub(r"\D", "", number)) >= 7:
            phones.append(number)
    return list(dict.fromkeys(phones))


def extract_whatsapp(text: str) -> tuple[str, str]:
    """Returns (wa_me_link, raw_number)."""
    if not text:
        return "", ""
    link_match = WHATSAPP_LINK_RE.search(text)
    wa_link = link_match.group(0) if link_match else ""

    raw_match = WHATSAPP_RE.search(text)
    raw_number = ""
    if raw_match:
        raw_number = re.sub(r"[\s\-\(\)]", "", raw_match.group(1))

    return wa_link, raw_number


def extract_telegram(text: str) -> list[str]:
    if not text:
        return []
    handles = TELEGRAM_RE.findall(text)
    return list(dict.fromkeys(f"@{h}" for h in handles))


def parse_bio(bio: str, external_url: str = "") -> dict:
    """
    Given raw bio text and optional external URL, returns a dict of
    extracted contact fields ready to merge into the profile record.
    """
    combined = f"{bio or ''} {external_url or ''}".strip()

    emails = extract_emails(combined)
    phones = extract_phones(combined)
    wa_link, wa_number = extract_whatsapp(combined)
    telegrams = extract_telegram(combined)

    # Prefer wa.me link; fall back to number found next to "whatsapp"
    whatsapp = wa_link or (wa_number if wa_number else "")

    return {
        "Email": "; ".join(emails),
        "Phone": "; ".join(phones),
        "WhatsApp": whatsapp,
        "Telegram Handle": "; ".join(telegrams),
    }


def is_russian_uae(bio: str, full_name: str = "", location: str = "") -> bool:
    """
    Heuristic check: does this profile seem to be Russian-speaking and UAE-based?
    Returns True if both a Russian signal and a UAE signal are found anywhere.
    """
    combined = " ".join([
        bio or "", full_name or "", location or "",
    ]).lower()

    has_russian = bool(re.search(
        r"россия|russia|москва|moscow|питер|spb|русск|russian|"
        r"украин|беларус|казах|узбек|киев|kyiv",
        combined,
    ))

    # Cyrillic characters are a strong signal of Russian-language content
    has_cyrillic = bool(re.search(r"[а-яёА-ЯЁ]", combined))

    has_uae = bool(re.search(
        r"dubai|дубай|uae|оаэ|abu.?dhabi|абудаби|sharjah|шарджа|"
        r"ajman|emirates|эмираты|дубаи",
        combined,
    ))

    return (has_russian or has_cyrillic) and has_uae
