# Pl-bot (Zara)

**Zara** is a P&L document assistant: upload profit-and-loss PDFs, extract structured line items, and ask grounded questions.

This release modernizes the original Streamlit + Gemini prototype:

- **Google Gen AI SDK** (`google-genai`) instead of legacy `google-generativeai`
- Default model **`gemini-3.5-flash-lite`** (fast document/extract workloads)
- **API key from env** (`GEMINI_API_KEY` / `GOOGLE_API_KEY`) — no secrets in source
- **Offline heuristic extract** when no key is set
- Packaged modules + **pytest** coverage for parsing/Q&A fallbacks
- Temp PDF handling via `tempfile` (no leftover `temp.pdf` in the repo root)

## Quick start

```bash
git clone https://github.com/nj7782/Pl-bot.git
cd Pl-bot
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export GEMINI_API_KEY=your_key_here
streamlit run main.py
```

Or:

```bash
streamlit run pl_bot/app.py
```

## Usage

1. Upload one or more financial PDFs
2. Click **Analyze PDFs**
3. Review the structured P&L extract
4. Chat with Zara about revenue, expenses, margins, net profit, etc.

Without an API key, Zara still attempts a regex-based metric extract from text-based PDFs.

## Project layout

```text
main.py                 # Streamlit entrypoint
pl_bot/
  app.py                # UI
  analyze.py            # Gemini + offline structuring / Q&A
  extract.py            # pdfplumber + heuristics
  config.py             # model + env
tests/
samples/sample_pnl.txt
```

## Tests

```bash
pip install -r requirements.txt
pytest -q
```

## Security note

If an older commit ever contained a hard-coded Gemini key, **rotate that key** in Google AI Studio and use environment variables going forward.

## License

Use freely for your own projects; respect Google Gen AI and dependency licenses.
