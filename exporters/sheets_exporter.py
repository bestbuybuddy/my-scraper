"""
Google Sheets exporter using gspread with OAuth2.
First run opens a browser for one-time Google login — token is saved locally.
Subsequent runs are fully automatic.
"""

import os
import certifi
# Fix SSL certificate verification for Windows Microsoft Store Python
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

from pathlib import Path

import gspread
import pandas as pd
from gspread_dataframe import set_with_dataframe

import config


def _get_client() -> gspread.Client:
    # gspread.oauth() looks for credentials at:
    #   ~/.config/gspread/credentials.json   (OAuth client secret from Google Cloud)
    # Token is cached at:
    #   ~/.config/gspread/authorized_user.json  (auto-created after first login)
    creds_path = Path.home() / ".config" / "gspread" / "credentials.json"
    if not creds_path.exists():
        raise FileNotFoundError(
            "\n\nGoogle credentials not found. Follow these steps:\n"
            "  1. Go to https://console.cloud.google.com\n"
            "  2. Create a new project (or use existing)\n"
            "  3. Enable 'Google Sheets API' and 'Google Drive API'\n"
            "  4. Go to APIs & Services → Credentials\n"
            "  5. Click 'Create Credentials' → 'OAuth client ID'\n"
            "  6. Choose 'Desktop app' → create → Download JSON\n"
            f"  7. Save the downloaded file as:\n     {creds_path}\n"
            "  8. Re-run the script — a browser window will open for sign-in.\n"
        )
    return gspread.oauth()


def _open_worksheet(gc: gspread.Client) -> gspread.Worksheet:
    spreadsheet_id = os.environ["GOOGLE_SPREADSHEET_ID"]
    worksheet_name = os.environ.get("GOOGLE_WORKSHEET_NAME", "Influencers")
    sh = gc.open_by_key(spreadsheet_id)
    try:
        ws = sh.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=worksheet_name, rows=5000, cols=len(config.SHEET_COLUMNS))
    return ws


def _format_header(ws: gspread.Worksheet) -> None:
    try:
        ws.format("1:1", {"textFormat": {"bold": True}})
        ws.spreadsheet.batch_update({
            "requests": [{
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": ws.id,
                        "gridProperties": {"frozenRowCount": 1},
                    },
                    "fields": "gridProperties.frozenRowCount",
                }
            }]
        })
    except Exception:
        pass


def export_to_sheets(records: list[dict], verbose: bool = True) -> str:
    if not records:
        print("[Sheets] No records to export.")
        return ""

    gc = _get_client()
    ws = _open_worksheet(gc)

    new_df = pd.DataFrame(records, columns=config.SHEET_COLUMNS)

    existing_rows = ws.get_all_records(expected_headers=config.SHEET_COLUMNS)
    if existing_rows:
        existing_df = pd.DataFrame(existing_rows, columns=config.SHEET_COLUMNS)
        combined = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        combined = new_df

    combined = combined.drop_duplicates(subset=["Platform", "Username"], keep="last").reset_index(drop=True)
    combined["Followers"] = pd.to_numeric(combined["Followers"], errors="coerce").fillna(0)
    combined = combined.sort_values("Followers", ascending=False).reset_index(drop=True)

    ws.clear()
    set_with_dataframe(ws, combined, include_index=False, include_column_header=True)
    _format_header(ws)

    url = f"https://docs.google.com/spreadsheets/d/{os.environ['GOOGLE_SPREADSHEET_ID']}"
    if verbose:
        print(f"[Sheets] Wrote {len(combined)} rows → {url}")
    return url


def export_to_excel(records: list[dict], path: str | None = None) -> str:
    if not records:
        return ""

    path = path or config.OUTPUT_EXCEL
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame(records, columns=config.SHEET_COLUMNS)
    df = df.drop_duplicates(subset=["Platform", "Username"], keep="last")
    df["Followers"] = pd.to_numeric(df["Followers"], errors="coerce").fillna(0)
    df = df.sort_values("Followers", ascending=False).reset_index(drop=True)

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Influencers")
        ws = writer.sheets["Influencers"]
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    print(f"[Excel] Saved {len(df)} rows → {path}")
    return path
