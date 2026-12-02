from __future__ import annotations

from pl_bot.extract import chunk_text, extract_metrics_heuristic, merge_texts


def test_chunk_text_small_passthrough() -> None:
    assert chunk_text("hello") == ["hello"]


def test_chunk_text_splits_with_overlap() -> None:
    text = "abcdefghij" * 100  # 1000 chars
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) >= 3
    assert chunks[0].startswith("abc")
    # overlap means next chunk starts before previous end
    assert len(merge_texts(chunks)) >= len(text)


def test_extract_metrics_heuristic_finds_pnl_lines() -> None:
    sample = """
    Consolidated Statement of Operations
    Total Revenue $1,250,000
    Operating Expenses $800,000
    Gross Profit $450,000
    Operating Income $210,000
    Net Income $150,000
    """
    metrics = extract_metrics_heuristic(sample)
    assert "Revenue" in metrics
    assert "Gross Profit" in metrics
    assert "Net Profit" in metrics
    assert "1,250,000" in metrics["Revenue"] or "1250000" in metrics["Revenue"].replace(",", "")


def test_extract_metrics_empty() -> None:
    assert extract_metrics_heuristic("no financial numbers here") == {}
