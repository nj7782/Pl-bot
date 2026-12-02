from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pl_bot.config import DEFAULT_MODEL, MAX_CONTEXT_CHARS, get_api_key
from pl_bot.extract import chunk_text, extract_metrics_heuristic


@dataclass
class AnalysisResult:
    structured: str
    used_llm: bool
    model: Optional[str] = None


def _client():
    from google import genai

    api_key = get_api_key()
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def structure_pnl(text: str, *, model: str | None = None) -> AnalysisResult:
    """Turn raw PDF text into a structured P&L summary."""
    text = (text or "")[:MAX_CONTEXT_CHARS]
    model_name = model or DEFAULT_MODEL
    client = _client()

    if client is None:
        metrics = extract_metrics_heuristic(text)
        if not metrics:
            structured = (
                "No API key configured (set GEMINI_API_KEY) and no clear P&L metrics "
                "were found with the offline parser. Upload a clearer statement or add a key."
            )
        else:
            lines = ["Offline P&L extract (heuristic — verify against the PDF):", ""]
            for k, v in metrics.items():
                lines.append(f"- {k}: {v}")
            structured = "\n".join(lines)
        return AnalysisResult(structured=structured, used_llm=False)

    chunks = chunk_text(text, chunk_size=10000, overlap=500)
    pieces: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        prompt = (
            "You are Zara, a financial document analyst. Extract Profit & Loss (P&L) "
            "information from the document text. Prefer concrete line items with amounts "
            "when present: Revenue, Cost of Goods Sold, Gross Profit, Operating Expenses, "
            "Operating Income, Interest, Taxes, Net Profit/Income. "
            "Return a clean bullet or table-like plain-text summary. "
            "If a figure is missing, say so. Do not invent numbers.\n\n"
            f"Document chunk {idx}/{len(chunks)}:\n{chunk}"
        )
        response = client.models.generate_content(model=model_name, contents=prompt)
        part = (response.text or "").strip()
        if part:
            pieces.append(part)

    combined = "\n\n".join(pieces) if pieces else "The model returned no structured content."
    if len(pieces) > 1:
        # Condense multi-chunk extracts into one summary.
        cond_prompt = (
            "Merge these partial P&L extracts into one concise structured summary. "
            "Deduplicate line items. Keep amounts exact. Plain text only.\n\n"
            + combined[:MAX_CONTEXT_CHARS]
        )
        condensed = client.models.generate_content(model=model_name, contents=cond_prompt)
        combined = (condensed.text or combined).strip()

    return AnalysisResult(structured=combined, used_llm=True, model=model_name)


def answer_question(query: str, structured_data: str, *, model: str | None = None) -> str:
    """Answer a user question grounded on structured P&L data."""
    query = query.strip()
    if not query:
        return "Ask a question about revenue, expenses, margins, or net profit."

    model_name = model or DEFAULT_MODEL
    client = _client()
    if client is None:
        metrics = extract_metrics_heuristic(structured_data)
        q = query.lower()
        for label, value in metrics.items():
            key = label.lower().split()[0]
            if key in q or label.lower() in q:
                return f"{label} appears as {value} in the extracted data (offline mode)."
        if metrics:
            listing = ", ".join(f"{k}={v}" for k, v in metrics.items())
            return (
                f"Offline mode — I can only match simple metric names. Extracted: {listing}. "
                "Set GEMINI_API_KEY for full answers."
            )
        return "Offline mode with no extracted metrics. Set GEMINI_API_KEY or upload a clearer P&L PDF."

    prompt = (
        "You are Zara, a polite P&L assistant. Answer using ONLY the structured data. "
        "If the data is insufficient, say what is missing. "
        "Do not give investment advice. Plain text, concise.\n\n"
        f"Structured P&L data:\n{structured_data[:MAX_CONTEXT_CHARS]}\n\n"
        f"Question: {query}\nAnswer:"
    )
    response = client.models.generate_content(model=model_name, contents=prompt)
    return (response.text or "").strip() or "No answer generated."
