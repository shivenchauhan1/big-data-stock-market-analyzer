# StockScope dashboard hotfix

This folder contains the corrected `app.py` and `assets/style.css`.

The hotfix addresses the percentage-formatting exception in `show_table()`, replaces the tall nested top-movers tabs with aligned Top 5 Gainers / Top 5 Losers columns, and improves selected/unselected segmented-control contrast in both themes.

Run from the project root after extraction:

```bash
streamlit run dashboard/app.py
```

No new Python dependencies are required.
