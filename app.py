import sqlite3
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "expenses.db"

st.set_page_config(
    page_title="Pennywise | Expense Tracker",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Styling ----------
st.markdown("""  
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f5f7fb; }
[data-testid="stSidebar"] { background: #111827; }
[data-testid="stSidebar"] * { color: #e5e7eb !important; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1400px; }
h1, h2, h3 { font-family: 'Manrope', sans-serif; color: #111827; }
.hero {
  background: linear-gradient(115deg, #172554 0%, #1d4ed8 55%, #0ea5e9 100%);
  padding: 28px 32px; border-radius: 20px; color: white; margin-bottom: 22px;
}
.hero h1 { color: white; font-size: 2rem; margin: 0 0 6px 0; }
.hero p { color: #dbeafe; margin: 0; font-size: 0.98rem; }
.metric-card {
  background: white; border: 1px solid #e8edf5; border-radius: 16px;
  padding: 18px 20px; min-height: 118px; box-shadow: 0 4px 18px rgba(15,23,42,.035);
}
.metric-label { color: #64748b; font-size: .85rem; font-weight: 600; }
.metric-value { color: #0f172a; font-family: 'Manrope'; font-size: 1.8rem; font-weight: 800; margin-top: 7px; }
.metric-note { color: #94a3b8; font-size: .78rem; margin-top: 3px; }
.section-title { font-family: 'Manrope'; font-weight: 800; font-size: 1.15rem; color: #111827; margin: 18px 0 10px; }
div[data-testid="stForm"] { background: white; padding: 18px; border-radius: 16px; border: 1px solid #e8edf5; }
.stButton button, .stFormSubmitButton button { border-radius: 10px; font-weight: 700; }
.small-muted { color: #64748b; font-size: .88rem; }
</style>
""", unsafe_allow_html=True)

CATEGORIES = ["Food & Dining", "Transport", "Shopping", "Bills & Utilities",
              "Entertainment", "Health", "Education", "Travel", "Other"]
PAYMENT_METHODS = ["UPI", "Cash", "Credit Card", "Debit Card", "Net Banking"]
CURRENCY = "₹"

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                spent_on TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                notes TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES('monthly_budget', '15000')")
        conn.commit()

def get_budget():
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key='monthly_budget'").fetchone()
    return float(row[0]) if row else 15000.0

def set_budget(value):
    with get_conn() as conn:
        conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('monthly_budget', ?)", (str(value),))
        conn.commit()

def load_expenses():
    with get_conn() as conn:
        df = pd.read_sql_query("SELECT * FROM expenses ORDER BY spent_on DESC, id DESC", conn)
    if not df.empty:
        df["spent_on"] = pd.to_datetime(df["spent_on"]).dt.date
    return df

def money(value):
    return f"₹{value:,.0f}"

init_db()
today = date.today()
df = load_expenses()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 💸 Pennywise")
    st.caption("PERSONAL FINANCE, MADE SIMPLE")
    page = st.radio("WORKSPACE", ["Overview", "Transactions", "Add expense", "Budget & insights"], label_visibility="visible")
    st.divider()
    st.markdown("### Monthly budget")
    budget = get_budget()
    st.metric("Your limit", money(budget))
    st.caption("Keep your spending intentional.")
    st.divider()
    st.caption("🔒 Your data is stored locally in expenses.db on this device.")

# ---------- Header ----------
st.markdown("""
<div class="hero">
  <h1>Your money, in focus.</h1>
  <p>A clear picture of where your money goes — so you can make every rupee count.</p>
</div>
""", unsafe_allow_html=True)

month_start = today.replace(day=1)
if not df.empty:
    this_month = df[(df["spent_on"] >= month_start) & (df["spent_on"] <= today)]
else:
    this_month = df.copy()
month_total = float(this_month["amount"].sum()) if not this_month.empty else 0.0
all_total = float(df["amount"].sum()) if not df.empty else 0.0
remaining = budget - month_total
daily_avg = month_total / max(today.day, 1)

if page == "Overview":
    st.markdown("### Good money habits start with awareness.")
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, "SPENT THIS MONTH", money(month_total), f"{len(this_month)} transactions"),
        (c2, "MONTHLY BUDGET LEFT", money(remaining), "Available to spend" if remaining >= 0 else "You are over budget"),
        (c3, "DAILY AVERAGE", money(daily_avg), "Average spend per day this month"),
        (c4, "ALL-TIME SPENDING", money(all_total), f"{len(df)} total transactions"),
    ]
    for col, label, value, note in cards:
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Monthly budget progress</div>', unsafe_allow_html=True)
    progress = min(month_total / budget, 1.0) if budget > 0 else 0
    st.progress(progress)
    status = "You're within your budget." if remaining >= 0 else f"You've exceeded your budget by {money(abs(remaining))}."
    st.markdown(f"<span class='small-muted'>{status} &nbsp; {money(month_total)} of {money(budget)} used.</span>", unsafe_allow_html=True)

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown('<div class="section-title">Spending by category</div>', unsafe_allow_html=True)
        if not this_month.empty:
            cat = this_month.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
            fig = px.pie(cat, names="category", values="amount", hole=.68,
                         color_discrete_sequence=px.colors.qualitative.Prism)
            fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), legend_title_text="", paper_bgcolor="rgba(0,0,0,0)", font_color="#334155")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No expenses this month yet. Add your first expense to see your spending breakdown.")
    with right:
        st.markdown('<div class="section-title">Recent transactions</div>', unsafe_allow_html=True)
        if not df.empty:
            recent = df.head(6)[["spent_on", "title", "category", "amount"]].copy()
            recent["spent_on"] = recent["spent_on"].astype(str)
            recent["amount"] = recent["amount"].map(money)
            st.dataframe(recent, use_container_width=True, hide_index=True)
        else:
            st.info("Your latest transactions will appear here.")
        st.markdown('<div class="section-title">A small money tip</div>', unsafe_allow_html=True)
        st.markdown("> Review your top spending category once a week. One small adjustment can make a big difference over a month.")

elif page == "Transactions":
    st.markdown("### All transactions")
    if df.empty:
        st.info("No transactions yet. Go to **Add expense** to record your first one.")
    else:
        f1, f2, f3 = st.columns([1, 1, 1])
        with f1:
            categories = ["All"] + sorted(df["category"].unique().tolist())
            selected_cat = st.selectbox("Category", categories)
        with f2:
            start_date = st.date_input("From", value=min(df["spent_on"]), max_value=today)
        with f3:
            end_date = st.date_input("To", value=today, min_value=start_date, max_value=today)
        filtered = df[(df["spent_on"] >= start_date) & (df["spent_on"] <= end_date)]
        if selected_cat != "All":
            filtered = filtered[filtered["category"] == selected_cat]
        st.caption(f"{len(filtered)} transaction(s) · Total {money(float(filtered['amount'].sum()) if not filtered.empty else 0)}")
        display = filtered[["id", "spent_on", "title", "category", "payment_method", "amount", "notes"]].copy()
        display["spent_on"] = display["spent_on"].astype(str)
        display["amount"] = display["amount"].map(money)
        st.dataframe(display, use_container_width=True, hide_index=True)
        with st.expander("Delete a transaction"):
            ids = filtered["id"].tolist()
            if ids:
                selected_id = st.selectbox("Select transaction ID", ids)
                if st.button("Delete selected transaction", type="secondary"):
                    with get_conn() as conn:
                        conn.execute("DELETE FROM expenses WHERE id=?", (int(selected_id),))
                        conn.commit()
                    st.success("Transaction deleted.")
                    st.rerun()

elif page == "Add expense":
    st.markdown("### Add a new expense")
    st.write("Capture the details now. Your dashboard updates automatically.")
    with st.form("add_expense_form", clear_on_submit=True):
        a, b = st.columns(2)
        with a:
            title = st.text_input("What did you spend on?", placeholder="e.g. Lunch with friends")
            amount = st.number_input("Amount (₹)", min_value=1.0, max_value=10000000.0, value=100.0, step=10.0)
            spent_on = st.date_input("Date", value=today, max_value=today)
        with b:
            category = st.selectbox("Category", CATEGORIES)
            payment = st.selectbox("Payment method", PAYMENT_METHODS)
            notes = st.text_input("Notes (optional)", placeholder="Add a short note")
        submitted = st.form_submit_button("＋ Save expense", type="primary", use_container_width=True)
        if submitted:
            if not title.strip():
                st.error("Please enter what the expense was for.")
            else:
                with get_conn() as conn:
                    conn.execute(
                        "INSERT INTO expenses(spent_on,title,category,amount,payment_method,notes) VALUES(?,?,?,?,?,?)",
                        (spent_on.isoformat(), title.strip(), category, float(amount), payment, notes.strip())
                    )
                    conn.commit()
                st.success(f"Saved {money(float(amount))} for {title.strip()}.")
                st.rerun()

elif page == "Budget & insights":
    st.markdown("### Budget & insights")
    st.write("Set a monthly spending limit and explore your spending patterns.")
    with st.form("budget_form"):
        new_budget = st.number_input("Monthly budget (₹)", min_value=100.0, max_value=100000000.0, value=float(get_budget()), step=500.0)
        save = st.form_submit_button("Save monthly budget", type="primary")
        if save:
            set_budget(new_budget)
            st.success("Monthly budget updated.")
            st.rerun()

    st.markdown('<div class="section-title">Monthly spending trend</div>', unsafe_allow_html=True)
    if not df.empty:
        trend_df = df.copy()
        trend_df["month"] = pd.to_datetime(trend_df["spent_on"]).dt.to_period("M").astype(str)
        trend = trend_df.groupby("month", as_index=False)["amount"].sum()
        fig = px.bar(trend, x="month", y="amount", labels={"month": "Month", "amount": "Amount (₹)"},
                     color="amount", color_continuous_scale="Blues")
        fig.update_layout(showlegend=False, margin=dict(t=15,b=15,l=10,r=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="section-title">Category insights (all time)</div>', unsafe_allow_html=True)
        cat_all = df.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
        cat_all["share"] = cat_all["amount"] / cat_all["amount"].sum() * 100
        cat_all["amount"] = cat_all["amount"].map(money)
        cat_all["share"] = cat_all["share"].map(lambda x: f"{x:.1f}%")
        st.dataframe(cat_all, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇ Download transactions as CSV", csv, "pennywise_transactions.csv", "text/csv")
    else:
        st.info("Add a few transactions to unlock your spending insights.")

st.divider()
st.markdown("<div style='text-align:center;color:#94a3b8;font-size:.8rem'>PENNYWISE · Built with Python · Your finances stay on your device</div>", unsafe_allow_html=True)
