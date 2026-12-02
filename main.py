"""Entrypoint for Streamlit / local runs.

Usage:
  streamlit run main.py
  # or
  streamlit run pl_bot/app.py
"""

from pl_bot.app import main

if __name__ == "__main__":
    main()
