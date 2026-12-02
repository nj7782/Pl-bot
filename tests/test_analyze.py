from __future__ import annotations

import os

from pl_bot.analyze import answer_question, structure_pnl


SAMPLE = """
Acme Corp — Profit and Loss — FY2025
Total Revenue $2,400,000
Cost of Goods Sold $900,000
Gross Profit $1,500,000
Operating Expenses $700,000
Operating Income $800,000
Net Profit $620,000
"""


def test_structure_pnl_offline(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    result = structure_pnl(SAMPLE)
    assert result.used_llm is False
    assert "Revenue" in result.structured
    assert "Net Profit" in result.structured


def test_answer_question_offline_metric_match(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    structured = structure_pnl(SAMPLE).structured
    answer = answer_question("What is the net profit?", structured)
    assert "620,000" in answer or "Net Profit" in answer
