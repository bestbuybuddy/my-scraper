from dataclasses import dataclass, field
from typing import List

# ── Follower filter ────────────────────────────────────────────────────────────
FOLLOWER_MIN = 0        # 0 = no lower limit
FOLLOWER_MAX = 10_000_000  # effectively no upper limit

# ── Max profiles per hashtag per platform ─────────────────────────────────────
INSTAGRAM_MAX_PER_HASHTAG = 200
TIKTOK_MAX_PER_HASHTAG = 100
TELEGRAM_MAX_MEMBERS = 500   # members to scan per group

# ── Request delays (seconds) ──────────────────────────────────────────────────
INSTAGRAM_DELAY_MIN = 2.0
INSTAGRAM_DELAY_MAX = 5.0
TIKTOK_DELAY_MIN = 1.5
TIKTOK_DELAY_MAX = 4.0

# ── Paths ─────────────────────────────────────────────────────────────────────
SESSION_FILE = "data/instagram_session.json"
PROFILES_CACHE = "data/profiles_cache.json"
OUTPUT_EXCEL = "output/russian_uae_influencers.xlsx"

# ── Instagram hashtags ────────────────────────────────────────────────────────
# Russian-language tags (Cyrillic)
INSTAGRAM_HASHTAGS_RU = [
    "русскиевдубае",       # Russians in Dubai
    "русскиевоаэ",         # Russians in UAE
    "русскийдубай",        # Russian Dubai
    "дубайрусские",        # Dubai Russians
    "русскиезарубежом",    # Russians abroad
    "русскиеэмираты",      # Russian Emirates
    "русскаядубай",        # Russian Dubai (fem)
    "дубайнаши",           # Our Dubai (common expat tag)
    "нашидубай",
    "русскаяабудаби",      # Russian Abu Dhabi
    "русскиешарджа",       # Russian Sharjah
    "эмиратырусские",
    "жизньвдубае",         # Life in Dubai
    "жизньвоаэ",           # Life in UAE
    "переездвдубай",       # Moving to Dubai
    "переездвоаэ",         # Moving to UAE
    "русскаяблогер",       # Russian blogger
    "русскийблогер",       # Russian blogger (masc)
    "блогервдубае",        # Blogger in Dubai
]

# English-language tags
INSTAGRAM_HASHTAGS_EN = [
    "russiansindubai",
    "russianindubai",
    "russianuae",
    "russiansofuae",
    "russianexpat",
    "russianexpatsuae",
    "russiangirlsdubai",
    "russiandubai",
    "russianabouthabi",
    "russiansharjah",
    "russianinuae",
    "russiansingaporeindubai",
    "dubairussian",
    "dubairussiancommunity",
    "russianinfluencerdubai",
]

INSTAGRAM_HASHTAGS = INSTAGRAM_HASHTAGS_RU + INSTAGRAM_HASHTAGS_EN

# ── TikTok hashtags ───────────────────────────────────────────────────────────
TIKTOK_HASHTAGS_RU = [
    "русскиевдубае",
    "русскиевоаэ",
    "русскийдубай",
    "жизньвдубае",
    "дубайрусские",
    "переездвдубай",
]

TIKTOK_HASHTAGS_EN = [
    "russiansindubai",
    "russianindubai",
    "russianuae",
    "russiandubai",
    "russianexpat",
]

TIKTOK_HASHTAGS = TIKTOK_HASHTAGS_RU + TIKTOK_HASHTAGS_EN

# ── Telegram public groups to scan ────────────────────────────────────────────
TELEGRAM_GROUPS = [
    "russiansindubai",          # t.me/russiansindubai
    "dubairussia",
    "russiansuae",
    "russiandubailife",
    "russiankommunity",
    "dubai_russian",
    "RussianDubaiGroup",
    "russians_uae",
    "dubairusskiy",
    "RussianExpatsUAE",
    "русскиедубай",
    "uaerussiancommunity",
]

# ── Russian name / bio detection keywords ─────────────────────────────────────
RUSSIAN_KEYWORDS = [
    "россия", "russia", "москва", "moscow", "питер", "spb",
    "русская", "русский", "russian", "рф", "рус",
    "ukrainian", "беларус", "казах", "uzbek",  # broader slavic
]

UAE_KEYWORDS = [
    "dubai", "дубай", "uae", "оаэ", "abu dhabi", "абудаби", "абу-даби",
    "sharjah", "шарджа", "ajman", "аджман", "emirates", "эмираты",
]

# ── Output sheet columns (in order) ──────────────────────────────────────────
SHEET_COLUMNS = [
    "Platform",
    "Username",
    "Full Name",
    "Followers",
    "Bio",
    "Email",
    "Phone",
    "WhatsApp",
    "Telegram Handle",
    "Website",
    "Business Email",
    "Business Phone",
    "Is Business",
    "Location",
    "Profile URL",
    "Last Updated",
]
