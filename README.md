# Pennywise — Smart Expense Tracker

A polished personal expense tracker built with Python, Streamlit, SQLite, Pandas and Plotly.

## Features
- Dashboard with monthly spending, budget remaining, daily average and all-time totals
- Add and delete transactions
- Filter transactions by date and category
- Monthly budget setting and progress indicator
- Category breakdown and monthly spending trend charts
- Export transactions to CSV
- Local SQLite database (`expenses.db`)

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Your browser will open the app (usually at http://localhost:8501).

Your expense data is saved in `expenses.db` in this folder. Keep that file if you want to preserve your records.
