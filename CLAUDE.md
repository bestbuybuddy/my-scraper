# Russian UAE Influencer Scraper

Scrapes Russian-speaking nano/micro influencers based in the UAE from Instagram, TikTok, and Telegram. Extracts publicly available contact details (email, phone, WhatsApp, Telegram) from bios and exports results to a live Google Sheet.

## Project Structure

```
scraping/
├── CLAUDE.md
├── requirements.txt
├── .env                    # Your credentials (never commit)
├── .env.example            # Template
├── config.py               # Hashtags, follower filters, column names
├── main.py                 # Entry point — run this
├── scrapers/
│   ├── instagram_scraper.py   # instagrapi-based
│   ├── tiktok_scraper.py      # Playwright-based
│   ├── telegram_scraper.py    # Telethon-based
│   └── profile_parser.py      # Contact extraction from bio text
├── exporters/
│   └── sheets_exporter.py     # gspread Google Sheets writer
├── data/                   # Intermediate JSON cache files
└── output/                 # Local Excel/CSV backups
```

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure credentials in `.env`
Copy `.env.example` to `.env` and fill in:

```bash
cp .env.example .env
```

Required credentials:
- **Instagram**: your account username + password
- **Telegram**: API ID + hash from https://my.telegram.org/apps
- **Google Sheets**: path to service account JSON + spreadsheet ID

### 3. Google Sheets service account
1. Go to https://console.cloud.google.com → New project
2. Enable **Google Sheets API** and **Google Drive API**
3. Create a **Service Account** → download JSON key → save as `service_account.json` in this folder
4. Create a new Google Sheet, copy its ID from the URL
5. Share the sheet with the service account email (from the JSON file)

### 4. Telegram API credentials
1. Go to https://my.telegram.org/apps
2. Create an app → copy `api_id` and `api_hash` into `.env`

## Running

```bash
# Scrape all platforms
python main.py

# Scrape specific platform only
python main.py --platform instagram
python main.py --platform tiktok
python main.py --platform telegram

# Dry run (no sheet write, just print)
python main.py --dry-run
```

## Output Columns

| Column | Description |
|--------|-------------|
| Platform | instagram / tiktok / telegram |
| Username | @handle |
| Full Name | Display name |
| Followers | Follower count |
| Bio | Full bio text |
| Email | Extracted email address(es) |
| Phone | Extracted phone/WhatsApp number(s) |
| WhatsApp Link | wa.me/... link if present |
| Telegram | @handle or t.me/... link from bio |
| Website | External URL from profile |
| Business Email | Instagram business contact email (if set) |
| Business Phone | Instagram business contact phone (if set) |
| Is Business | Whether it's a business account |
| Location | Self-reported location from profile |
| Last Updated | Timestamp when scraped |

## Target Hashtags

Configured in `config.py`. Covers Russian-language and English hashtags for the UAE:
- Russian: `#русскиевдубае`, `#русскиевоаэ`, `#русскийдубай`, etc.
- English: `#russiansindubai`, `#russianindubai`, `#russianuae`, etc.
- Telegram groups: public Russian UAE community groups

## Rate Limiting

The scraper adds randomized delays between requests. Instagram sessions are saved to `data/instagram_session.json` to avoid repeated logins. Do not run multiple instances simultaneously.
