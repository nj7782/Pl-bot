from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from pl_bot.analyze import answer_question, structure_pnl
from pl_bot.config import DEFAULT_MODEL, get_api_key
from pl_bot.extract import extract_text_from_pdf, merge_texts


def main() -> None:
    st.set_page_config(
        page_title="Zara · P&L Assistant",
        page_icon="📄",
        layout="wide",
    )

    st.title("Zara")
    st.caption(
        "Upload Profit & Loss PDFs, extract structured line items, and ask grounded questions. "
        f"Model: `{DEFAULT_MODEL}` via Google Gen AI SDK."
    )

    if "structured_data" not in st.session_state:
        st.session_state.structured_data = None
    if "source_names" not in st.session_state:
        st.session_state.source_names = []
    if "messages" not in st.session_state:
        st.session_state.messages = []

    with st.sidebar:
        st.header("Setup")
        has_key = bool(get_api_key())
        st.write("API key:", "✅ configured" if has_key else "⚠️ missing (`GEMINI_API_KEY`)")
        st.write("Offline heuristic extract still works without a key.")
        if st.button("Clear session"):
            st.session_state.structured_data = None
            st.session_state.source_names = []
            st.session_state.messages = []
            st.rerun()

    uploaded_files = st.file_uploader(
        "Upload one or more P&L / financial PDFs",
        type=["pdf"],
        accept_multiple_files=True,
    )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        process = st.button("Analyze PDFs", type="primary", disabled=not uploaded_files)
    with col_b:
        if st.session_state.source_names:
            st.write("Loaded:", ", ".join(st.session_state.source_names))

    if process and uploaded_files:
        texts: list[str] = []
        names: list[str] = []
        with st.status("Extracting PDF text…", expanded=True) as status:
            for uploaded in uploaded_files:
                names.append(uploaded.name)
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                    tmp.write(uploaded.getvalue())
                    tmp_path = Path(tmp.name)
                try:
                    text = extract_text_from_pdf(tmp_path)
                finally:
                    tmp_path.unlink(missing_ok=True)
                if not text.strip():
                    st.warning(f"No extractable text in {uploaded.name} (scanned image PDFs need OCR).")
                    continue
                st.write(f"Parsed {uploaded.name} ({len(text):,} chars)")
                texts.append(text)
            status.update(label="Structuring P&L…", state="running")
            merged = merge_texts(texts)
            if not merged:
                st.error("Nothing to analyze.")
            else:
                result = structure_pnl(merged)
                st.session_state.structured_data = result.structured
                st.session_state.source_names = names
                st.session_state.messages = [
                    {
                        "role": "assistant",
                        "content": (
                            "I've structured your P&L extract. Ask about revenue, expenses, "
                            "gross profit, operating income, or net profit."
                        ),
                    }
                ]
                mode = f"Gemini `{result.model}`" if result.used_llm else "offline heuristic"
                status.update(label=f"Done ({mode})", state="complete")

    left, right = st.columns((1.1, 1))
    with left:
        st.subheader("Structured P&L")
        if st.session_state.structured_data:
            st.text_area(
                "Extract",
                st.session_state.structured_data,
                height=420,
                label_visibility="collapsed",
            )
        else:
            st.info("Upload PDFs and click **Analyze PDFs** to begin.")

    with right:
        st.subheader("Ask Zara")
        if not st.session_state.structured_data:
            st.caption("Available after analysis.")
        else:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
            prompt = st.chat_input("What was net profit? / Show revenue vs expenses")
            if prompt:
                st.session_state.messages.append({"role": "user", "content": prompt})
                answer = answer_question(prompt, st.session_state.structured_data)
                st.session_state.messages.append({"role": "assistant", "content": answer})
                st.rerun()


if __name__ == "__main__":
    main()
