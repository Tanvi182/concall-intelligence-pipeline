import asyncio
from datetime import datetime, timedelta
from pathlib import Path
import httpx

from config import DOWNLOADS_DIR, WATCHLIST

HEADERS_COMMON = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
}


def is_concall_transcript(headline: str, category: str = "") -> str:
    """
    Classify a corporate filing:
    - Returns 'transcript' if it's an earnings/concall transcript PDF.
    - Returns 'audio_only' if only an audio/video recording was filed (bonus handling).
    - Returns 'ignore' for everything else.
    """
    text = f"{headline} {category}".lower()

    if "transcript" in text:
        return "transcript"

    if any(word in text for word in ["audio recording", "video recording", "audio/video"]):
        return "audio_only"

    return "ignore"


async def _get_with_retries(
    client: httpx.AsyncClient,
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    retries: int = 3,
) -> httpx.Response | None:
    """Fetch a URL politely with retries and backoff on rate limits."""
    for attempt in range(1, retries + 1):
        try:
            resp = await client.get(url, params=params, headers=headers, timeout=20.0)
            if resp.status_code == 200:
                return resp
            if resp.status_code in (429, 503):
                await asyncio.sleep(2 * attempt)
        except httpx.HTTPError as exc:
            print(f"[Watcher] Request error (attempt {attempt}/{retries}): {exc}")
            await asyncio.sleep(1.5 * attempt)
    return None


async def fetch_bse_filings(
    client: httpx.AsyncClient,
    company: dict,
    from_date: datetime,
    to_date: datetime,
) -> list[dict]:

    url = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"

    params = {
        "pageno": "1",
        "strCat": "-1",
        "strPrevDate": from_date.strftime("%Y%m%d"),
        "strToDate": to_date.strftime("%Y%m%d"),
        "strSearch": "P",
        "strscrip": company["scrip_code"],
        "strType": "C",
    }

    headers = {
        **HEADERS_COMMON,
        "Referer": "https://www.bseindia.com/",
        "Origin": "https://www.bseindia.com",
    }

    resp = await _get_with_retries(client, url, params=params, headers=headers)

    if not resp:
        return []

    rows = resp.json().get("Table", []) or []
    found = []

    for row in rows:
        headline = row.get("NEWSSUB", "") or ""
        category = row.get("CATEGORYNAME", "") or ""
        attachment = row.get("ATTACHMENTNAME", "") or ""

        kind = is_concall_transcript(headline, category)

        if kind != "transcript" or not attachment.lower().endswith(".pdf"):
            continue

        raw_date = (row.get("DT_TM") or row.get("NEWS_DT") or "")[:10]

        found.append({
            "company": company["company"],
            "nse_symbol": company["nse_symbol"],
            "scrip_code": company["scrip_code"],
            "call_date": raw_date,
            "source": "BSE",
            "source_url": (
                f"https://www.bseindia.com/xml-data/corpfiling/"
                f"AttachLive/{attachment}"
            ),
            "fallback_url": (
                f"https://www.bseindia.com/xml-data/corpfiling/"
                f"AttachHis/{attachment}"
            ),
            "headline": headline,
        })

    return found
async def fetch_nse_filings(
    client: httpx.AsyncClient,
    company: dict,
    from_date: datetime,
    to_date: datetime,
) -> list[dict]:

    nse_headers = {
        **HEADERS_COMMON,
        "Referer": "https://www.nseindia.com/companies-listing/"
                   "corporate-filings-announcements",
    }

    # Warm up NSE session
    await _get_with_retries(
        client,
        "https://www.nseindia.com",
        headers=nse_headers,
        retries=2,
    )

    await asyncio.sleep(0.5)

    url = "https://www.nseindia.com/api/corporate-announcements"

    params = {
        "index": "equities",
        "symbol": company["nse_symbol"],
        "from_date": from_date.strftime("%d-%m-%Y"),
        "to_date": to_date.strftime("%d-%m-%Y"),
    }

    resp = await _get_with_retries(
        client, url, params=params, headers=nse_headers
    )

    if not resp:
        return []

    try:
        rows = resp.json()
    except Exception:
        return []

    if not isinstance(rows, list):
        return []

    found = []

    for row in rows:
        desc = row.get("desc", "") or ""
        att_text = row.get("attchmntText", "") or ""
        pdf_url = row.get("attchmntFile", "") or ""

        kind = is_concall_transcript(att_text, desc)

        if kind != "transcript" or ".pdf" not in pdf_url.lower():
            continue

        raw_date = (row.get("an_dt") or "")[:11]

        found.append({
            "company": company["company"],
            "nse_symbol": company["nse_symbol"],
            "scrip_code": company["scrip_code"],
            "call_date": raw_date,
            "source": "NSE",
            "source_url": pdf_url,
            "fallback_url": "",
            "headline": att_text or desc,
        })

    return found
async def discover_transcripts(
    from_date: datetime,
    to_date: datetime,
    exchange: str = "BOTH",
) -> list[dict]:

    exchange = exchange.upper()

    if exchange not in ("NSE", "BSE", "BOTH"):
        raise ValueError("Exchange must be NSE, BSE or BOTH")

    all_filings = []

    async with httpx.AsyncClient(follow_redirects=True) as client:

        for company in WATCHLIST:

            if exchange in ("BSE", "BOTH"):
                bse_items = await fetch_bse_filings(
                    client, company, from_date, to_date
                )
                all_filings.extend(bse_items)
                await asyncio.sleep(0.5)

            if exchange in ("NSE", "BOTH"):
                nse_items = await fetch_nse_filings(
                    client, company, from_date, to_date
                )
                all_filings.extend(nse_items)
                await asyncio.sleep(0.5)

    return all_filings
async def download_pdf(filing: dict) -> Path:
    """Download the filing PDF into backend/downloads/ (cached by filename)."""
    symbol = filing["nse_symbol"]
    safe_date = filing["call_date"].replace("/", "-").replace(":", "-").replace(" ", "_")
    filename = f"{symbol}_{filing['source']}_{safe_date}.pdf"
    dest_path = DOWNLOADS_DIR / filename

    # Bonus: simple local cache so we don't re-download files already on disk
    if dest_path.exists() and dest_path.stat().st_size > 0:
        return dest_path

    headers = {
        **HEADERS_COMMON,
        "Referer": "https://www.bseindia.com/" if filing["source"] == "BSE" else "https://www.nseindia.com/",
    }

    async with httpx.AsyncClient(follow_redirects=True) as client:
        resp = await _get_with_retries(client, filing["source_url"], headers=headers)
        if not resp and filing.get("fallback_url"):
            resp = await _get_with_retries(client, filing["fallback_url"], headers=headers)

        if not resp:
            raise RuntimeError(f"Failed to download PDF from {filing['source_url']}")

        dest_path.write_bytes(resp.content)
        return dest_path