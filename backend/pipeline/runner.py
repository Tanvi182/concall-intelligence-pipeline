
import asyncio
import hashlib
import json

from datetime import datetime, timedelta
from typing import Awaitable, Callable

from config import ROOT_DIR

from pipeline.extractor import extract_pdf_text
from pipeline.summarizer import summarize_transcript
from pipeline.watcher import discover_transcripts, download_pdf

from storage.database import (
    is_already_processed,
    save_summary
)


# --------------------------------------------------
# Samples directory
# --------------------------------------------------

SAMPLES_DIR = ROOT_DIR / "samples"


# --------------------------------------------------
# Generate unique summary ID
# --------------------------------------------------

def create_summary_id(summary: dict) -> str:

    unique_value = (
        f"{summary.get('nse_symbol', '')}_"
        f"{summary.get('call_date', '')}_"
        f"{summary.get('source_url', '')}"
    )

    return hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()[:16]


# --------------------------------------------------
# Normalize filing dates
# --------------------------------------------------

def _normalize_date(raw_date: str) -> str:

    cleaned = raw_date.strip()

    formats = (
        "%d-%b-%Y",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y"
    )

    for fmt in formats:

        try:
            return datetime.strptime(
                cleaned, fmt
            ).strftime("%Y-%m-%d")

        except ValueError:
            continue

    return cleaned


# --------------------------------------------------
# Save sample files
# --------------------------------------------------

def _save_sample_files(
    symbol: str,
    raw_text: str,
    summary_dict: dict
):

    company_dir = SAMPLES_DIR / symbol

    company_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save extracted transcript
    (company_dir / "raw_transcript.txt").write_text(
        raw_text,
        encoding="utf-8"
    )

    # Save JSON summary
    (company_dir / "summary.json").write_text(
        json.dumps(
            summary_dict,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    # Save Markdown summary
    (company_dir / "summary.md").write_text(
        summary_dict.get("markdown_summary", ""),
        encoding="utf-8"
    )


# --------------------------------------------------
# Main pipeline runner
# --------------------------------------------------

async def run_pipeline_cycle(
    broadcast_fn: Callable[[dict], Awaitable[None]] | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    exchange: str = "BOTH",
    days_back: int = 90,
) -> int:

    """
    Run the complete concall pipeline.

    Stage 1: Discover filings from NSE, BSE or both.
    Stage 2: Download PDFs.
    Stage 3: Extract PDF text.
    Stage 4: Generate AI summaries.
    Stage 5: Save summaries and broadcast updates.

    Supports custom date ranges or automatic days_back scanning.

    Returns the number of newly processed transcripts.
    """

    print("[Runner] Starting pipeline cycle...")

    # --------------------------------------
    # Stage 1: Set date range
    # --------------------------------------

    to_date = to_date or datetime.now()
    from_date = from_date or (to_date - timedelta(days=days_back))

    exchange = exchange.upper()

    if exchange not in ("NSE", "BSE", "BOTH"):
        raise ValueError("Exchange must be NSE, BSE or BOTH")

    if from_date > to_date:
        raise ValueError("Start date cannot be after end date")

    print(
        f"[Runner] Exchange: {exchange} | "
        f"From: {from_date.date()} | "
        f"To: {to_date.date()}"
    )

    # --------------------------------------
    # Stage 2: Discover filings
    # --------------------------------------

    filings = await discover_transcripts(
        from_date=from_date,
        to_date=to_date,
        exchange=exchange,
    )

    print(f"[Runner] Found {len(filings)} filings.")

    processed_count = 0

    # --------------------------------------
    # Stage 3: Process each filing
    # --------------------------------------

    for filing in filings:

        symbol = filing["nse_symbol"]

        norm_date = _normalize_date(
            filing["call_date"]
        )

        # Deduplication key
        dedup_key = f"{symbol}_{norm_date}"

        if is_already_processed(dedup_key):

            print(
                f"[Runner] Already processed: "
                f"{symbol} ({norm_date})"
            )

            continue

        print(
            f"[Runner] New transcript: "
            f"{symbol} ({filing['source']} | {norm_date})"
        )

        try:

            # --------------------------------------
            # Stage 1: Download PDF
            # --------------------------------------

            pdf_path = await download_pdf(filing)

            print("[Runner] PDF downloaded.")

            # --------------------------------------
            # Stage 2: Extract PDF text
            # --------------------------------------

            raw_text = await asyncio.to_thread(
                extract_pdf_text,
                pdf_path,
            )

            if not raw_text or not raw_text.strip():

                raise ValueError(
                    "No text extracted from PDF."
                )

            print("[Runner] PDF text extracted.")

            # --------------------------------------
            # Stage 3: Generate AI summary
            # --------------------------------------

            metadata = {
                **filing,
                "call_date": norm_date,
            }

            summary_obj = await asyncio.to_thread(
                summarize_transcript,
                raw_text,
                metadata,
            )

            # Combine metadata and summary
            summary_dict = {
                **metadata,
                **summary_obj.model_dump(),
            }

            # Generate unique ID
            summary_dict["id"] = create_summary_id(
                summary_dict
            )

            print("[Runner] AI summary generated.")

            # --------------------------------------
            # Stage 4: Save to database
            # --------------------------------------

            save_summary(
                dedup_key,
                summary_dict,
            )

            # Save JSON, Markdown and raw transcript
            _save_sample_files(
                symbol,
                raw_text,
                summary_dict,
            )

            print("[Runner] Summary saved.")

            # --------------------------------------
            # Stage 5: Broadcast to React
            # --------------------------------------

            if broadcast_fn is not None:

                await broadcast_fn({
                    "event": "new_summary",
                    "data": summary_dict,
                })

                print("[Runner] WebSocket update sent.")

            processed_count += 1

            print(
                f"[Runner] Successfully processed: "
                f"{symbol}"
            )

            # Respect AI API rate limits
            await asyncio.sleep(2)

        except Exception as exc:

            print(
                f"[Runner Error] Skipped "
                f"{symbol}: {exc}"
            )

            continue

    # --------------------------------------
    # Stage 6: Finish
    # --------------------------------------

    print(
        f"[Runner] Pipeline completed. "
        f"Processed: {processed_count}"
    )

    return processed_count