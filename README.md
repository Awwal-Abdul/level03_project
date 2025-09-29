# Marketplace Analytics Streamlit App

This project contains a Streamlit app that analyzes a marketplace CSV (`Datas.csv`). The app cleans prices and locations and provides interactive charts answering several analytical questions.

## Quick start

1. Create and activate a Python environment (recommended):

```fish
python -m venv .venv
source .venv/bin/activate.fish
pip install -r requirements.txt
```

2. Run the app:

```fish
streamlit run app.py
```

Notes:
- The CSV file must be named `Datas.csv` and placed in the project root (next to `app.py`).
- The app creates a `price_ngn` numeric column by parsing the `Prices` column and a simplified `state` column from `Locations`.
- If `Condition` is missing from the CSV, the app will skip condition-based analyses.
