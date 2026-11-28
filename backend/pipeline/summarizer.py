# Free-tier Gemini model (easy to change in one place if needed)

import time
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from config import GEMINI_API_KEY
from schemas import ConcallSummary, KeyMetric, NotableQA, SegmentPerformance

# Ordered by what is working fastest on your key right now
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.5-flash",
]
CHUNK_SIZE_CHARS = 35000  # ~15-20 PDF pages per chunk (fewer calls, faster)


class AISummaryPayload(BaseModel):
    """Exact fields the AI extracts (metadata comes from NSE/BSE + XBRL)."""
    quarter: str = ""
    tldr: list[str] = Field(default_factory=list)
    management_commentary: list[str] = Field(default_factory=list)
    guidance: list[str] = Field(default_factory=list)
    segment_performance: list[SegmentPerformance] = Field(default_factory=list)
    key_metrics: list[KeyMetric] = Field(default_factory=list)
    notable_qa: list[NotableQA] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


def _generate_with_fallback(
    client: genai.Client,
    contents: str,
    config: types.GenerateContentConfig,
):
    """Call Gemini with automatic model fallback on transient errors."""
    last_error: Exception | None = None
    for model_name in FALLBACK_MODELS:
        try:
            print(f"[Summarizer] Calling {model_name} ({len(contents)} chars)...")
            result = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            print(f"[Summarizer] Success with {model_name}.")
            return result
        except Exception as exc:
            print(f"[Summarizer] {model_name} failed ({type(exc).__name__}); trying next...")
            last_error = exc
            time.sleep(1)

    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


def _split_into_chunks(text: str, max_chars: int = CHUNK_SIZE_CHARS) -> list[str]:
    """Split long transcripts cleanly at paragraph breaks."""
    paragraphs = text.split("\n\n")
    chunks: list[str] = []
    current_chunk: list[str] = []
    current_len = 0

    for para in paragraphs:
        para_len = len(para) + 2
        if current_len + para_len > max_chars and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [para]
            current_len = para_len
        else:
            current_chunk.append(para)
            current_len += para_len

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


def _extract_chunk_notes(client: genai.Client, chunk: str, idx: int, total: int) -> str:
    """MAP step: extract grounded facts from one chunk of a long transcript."""
    prompt = f"""
You are a strict financial analyst assistant reading part {idx} of {total} of an earnings call transcript.
Extract ONLY facts explicitly stated in this excerpt under these headings:
- Quarter mentioned (only if explicitly stated; never guess the FY year)
- Management Commentary
- Guidance / Outlook
- Segment / Vertical Performance
- Key Numbers (metric, exact value, context)
- Analyst Q&A (who asked, question, management answer)
- Risks / Concerns

RULES:
1. Do NOT invent, estimate, or extrapolate any number or claim.
2. If a section has nothing in this excerpt, write "None in this section."

TRANSCRIPT EXCERPT:
{chunk}
"""
    response = _generate_with_fallback(
        client,
        prompt,
        types.GenerateContentConfig(temperature=0.1),
    )
    return response.text or ""


def _build_markdown(summary: ConcallSummary) -> str:
    """Turn the grounded JSON into a clean human-readable Markdown report."""
    lines = [
        f"# {summary.company} ({summary.nse_symbol or summary.scrip_code}) — {summary.quarter or 'Earnings Call'}",
        f"**Call Date:** {summary.call_date or 'N/A'} | **Source:** {summary.source} | [Original Filing]({summary.source_url})",
        "",
        "## TL;DR",
        *[f"- {item}" for item in summary.tldr],
        "",
        "## Management Commentary",
        *[f"- {item}" for item in summary.management_commentary],
        "",
        "## Guidance & Outlook",
        *[f"- {item}" for item in summary.guidance],
        "",
        "## Segment Performance",
        *[f"- **{s.segment}:** {s.notes}" for s in summary.segment_performance],
        "",
        "## Key Metrics",
        *[f"- **{m.metric}:** {m.value} ({m.context})" for m in summary.key_metrics],
        "",
        "## Notable Analyst Q&A",
    ]

    for qa in summary.notable_qa:
        lines.append(f"- **{qa.asked_by}:** {qa.question}")
        lines.append(f"  - **Management:** {qa.answer}")

    lines.extend([
        "",
        "## Risks & Concerns",
        *[f"- {risk}" for risk in summary.risks],
    ])
    return "\n".join(lines).strip()


def summarize_transcript(transcript_text: str, metadata: dict) -> ConcallSummary:
    """Summarize any length transcript into faithful JSON + Markdown."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing in .env")

    client = genai.Client(api_key=GEMINI_API_KEY)
    chunks = _split_into_chunks(transcript_text)

    if len(chunks) == 1:
        analysis_input = transcript_text
    else:
        print(f"[Summarizer] Long transcript ({len(chunks)} chunks). Running Map-Reduce...")
        notes = []
        for idx, chunk in enumerate(chunks, start=1):
            notes.append(f"=== PART {idx} ===\n" + _extract_chunk_notes(client, chunk, idx, len(chunks)))
            if idx < len(chunks):
                time.sleep(1)
        analysis_input = "\n\n".join(notes)

    reduce_prompt = f"""
You are an equity research analyst producing a structured earnings call summary for {metadata.get('company', 'the company')}.
STRICT GROUNDING RULE: Every claim, quote, and number MUST appear in the source text below.
If something is not mentioned, omit it or use an empty list — NEVER guess or invent facts (do not guess the FY year if not written).

Produce:
- quarter: e.g. "Q2 FY27" only if explicitly written in the text
- tldr: 3-5 crisp bullet points a busy analyst can read in 20 seconds
- management_commentary: key highlights and management tone
- guidance: forward-looking targets or outlook
- segment_performance: list of {{segment, notes}}
- key_metrics: list of {{metric, value, context}}
- notable_qa: sharpest analyst questions with management's answers
- risks: key risks or concerns raised on the call

SOURCE TEXT:
{analysis_input}
"""

    response = _generate_with_fallback(
        client,
        reduce_prompt,
        types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=AISummaryPayload,
        ),
    )

    ai_data = response.parsed or AISummaryPayload.model_validate_json(response.text)

    summary = ConcallSummary(
        company=metadata.get("company", ""),
        scrip_code=metadata.get("scrip_code", ""),
        nse_symbol=metadata.get("nse_symbol", ""),
        quarter=metadata.get("quarter") or ai_data.quarter,
        call_date=metadata.get("call_date", ""),
        source=metadata.get("source", "Manual"),
        source_url=metadata.get("source_url", ""),
        tldr=ai_data.tldr,
        management_commentary=ai_data.management_commentary,
        guidance=ai_data.guidance,
        segment_performance=ai_data.segment_performance,
        key_metrics=ai_data.key_metrics,
        notable_qa=ai_data.notable_qa,
        risks=ai_data.risks,
    )
    summary.markdown_summary = _build_markdown(summary)
    return summary