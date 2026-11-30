from datetime import date, datetime, timezone

import pandas as pd
import plotly.express as px
import streamlit as st
from supabase import create_client

# ---------- Page setup ----------
st.set_page_config(
    page_title="Pennywise | Expense Tracker",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CATEGORIES = [
    "Food & Dining", "Transport", "Shopping", "Bills & Utilities",
    "Entertainment", "Health", "Education", "Travel", "Other"
]
PAYMENT_METHODS = ["UPI", "Cash", "Credit Card", "Debit Card", "Net Banking"]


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
.hero p { color: #dbeafe; margin: 0; font-size: .98rem; }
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
@media (max-width: 768px) {
  .block-container { padding: 1rem .85rem !important; }
  .hero { padding: 20px !important; }
  .hero h1 { font-size: 1.5rem !important; }
  .metric-card { padding: 14px !important; }
  .metric-value { font-size: 1.3rem !important; }
  .stButton button { min-height: 44px !important; width: 100%; }
  div[data-testid="stDataFrame"] { overflow-x: auto !important; }
}
</style>
""", unsafe_allow_html=True)


# ---------- Supabase connection ----------
@st.cache_resource
def get_supabase():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def money(value):
    return f"₹{value:,.0f}"


def save_auth_session(session):
    st.session_state["access_token"] = session.access_token
    st.session_state["refresh_token"] = session.refresh_token


def clear_auth_session():
    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)
    st.session_state.pop("user_id", None)
    st.session_state.pop("user_email", None)


# ---------- Login / signup ----------
try:
    supabase = get_supabase()
except Exception as e:
    st.error("Could not connect to Supabase. Please check your Streamlit Secrets.")
    st.caption("Make sure SUPABASE_URL and SUPABASE_KEY are entered correctly.")
    st.stop()

user = None

# Restore the signed-in user after Streamlit reruns.
if st.session_state.get("access_token") and st.session_state.get("refresh_token"):
    try:
        supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )
        user_response = supabase.auth.get_user()
        user = user_response.user
        if user:
            st.session_state["user_id"] = user.id
            st.session_state["user_email"] = user.email
    except Exception:
        clear_auth_session()
        user = None

if not user:
    st.markdown("""
    <div class="hero">
      <h1>💸 Welcome to Pennywise</h1>
      <p>Your money, in focus. Sign in or create an account to manage your expenses.</p>
    </div>
    """, unsafe_allow_html=True)

    login_tab, signup_tab = st.tabs(["Log in", "Create account"])

    with login_tab:
        st.subheader("Welcome back")
        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            login_clicked = st.form_submit_button(
                "Log in", type="primary", use_container_width=True
            )

        if login_clicked:
            if not email.strip() or not password:
                st.error("Please enter your email and password.")
            else:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })
                    if response.session:
                        save_auth_session(response.session)
                        st.session_state["user_id"] = response.user.id
                        st.session_state["user_email"] = response.user.email
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error("Login could not be completed. Please try again.")
                except Exception:
                    st.error("Login failed. Check your email and password.")

    with signup_tab:
        st.subheader("Create your Pennywise account")
        with st.form("signup_form"):
            new_email = st.text_input("Email address", key="signup_email")
            new_password = st.text_input(
                "Create password", type="password", key="signup_password"
            )
            confirm_password = st.text_input(
                "Confirm password", type="password", key="confirm_password"
            )
            signup_clicked = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )

        if signup_clicked:
            if not new_email.strip() or not new_password:
                st.error("Please enter your email and create a password.")
            elif len(new_password) < 6:
                st.error("Your password must contain at least 6 characters.")
            elif new_password != confirm_password:
                st.error("The passwords do not match.")
            else:
                try:
                    response = supabase.auth.sign_up({
                        "email": new_email.strip(),
                        "password": new_password
                    })
                    if response.session:
                        save_auth_session(response.session)
                        st.session_state["user_id"] = response.user.id
                        st.session_state["user_email"] = response.user.email
                        st.success("Account created!")
                        st.rerun()
                    else:
                        st.success(
                            "Account created! Check your email for a verification link. "
                            "After verifying, return here and log in."
                        )
                except Exception:
                    st.error(
                        "Could not create your account. This email may already be registered, "
                        "or the password may not meet the requirements."
                    )

    st.divider()
    st.caption("🔒 Your account and financial records are protected by Supabase.")
    st.stop()


# ---------- User-specific database functions ----------
user_id = st.session_state["user_id"]


def load_expenses():
    response = (
        supabase.table("expenses")
        .select("*")
        .eq("user_id", user_id)
        .order("expense_date", desc=True)
        .execute()
    )
    rows = response.data or []
    df = pd.DataFrame(rows)

    if df.empty:
        return pd.DataFrame(columns=[
            "id", "spent_on", "title", "category",
            "amount", "payment_method", "notes"
        ])

    df = df.rename(columns={"expense_date": "spent_on"})
    df["spent_on"] = pd.to_datetime(df["spent_on"]).dt.date
    df["amount"] = pd.to_numeric(df["amount"])
    if "notes" not in df.columns:
        df["notes"] = ""
    return df


def get_budget():
    response = (
        supabase.table("budgets")
        .select("monthly_budget")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    rows = response.data or []
    if rows:
        return float(rows[0]["monthly_budget"])

    # Create a default budget for this user.
    supabase.table("budgets").insert({
        "user_id": user_id,
        "monthly_budget": 15000
    }).execute()
    return 15000.0


def set_budget(value):
    existing = (
        supabase.table("budgets")
        .select("user_id")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    rows = existing.data or []

    if rows:
        supabase.table("budgets").update({
            "monthly_budget": float(value),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq("user_id", user_id).execute()
    else:
        supabase.table("budgets").insert({
            "user_id": user_id,
            "monthly_budget": float(value)
        }).execute()


# ---------- Load account data ----------
try:
    today = date.today()
    df = load_expenses()
    budget = get_budget()
except Exception:
    st.error("We couldn't load your account data. Please refresh the page and try again.")
    st.stop()


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 💸 Pennywise")
    st.caption("PERSONAL FINANCE, MADE SIMPLE")
    st.caption(f"Signed in as: {st.session_state.get('user_email', '')}")
    page = st.radio(
        "WORKSPACE",
        ["Overview", "Transactions", "Add expense", "Budget & insights"]
    )
    st.divider()
    st.markdown("### Monthly budget")
    st.metric("Your limit", money(budget))
    st.caption("Keep your spending intentional.")
    st.divider()
    if st.button("Log out", use_container_width=True):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        clear_auth_session()
        st.rerun()
    st.caption("🔒 Your records are private to your account.")


# ---------- Header ----------
st.markdown("""
<div class="hero">
  <h1>Your money, in focus.</h1>
  <p>A clear picture of where your money goes — so you can make every rupee count.</p>
</div>
""", unsafe_allow_html=True)

month_start = today.replace(day=1)
if not df.empty:
    this_month = df[
        (df["spent_on"] >= month_start) & (df["spent_on"] <= today)
    ]
else:
    this_month = df.copy()

month_total = float(this_month["amount"].sum()) if not this_month.empty else 0.0
all_total = float(df["amount"].sum()) if not df.empty else 0.0
remaining = budget - month_total
daily_avg = month_total / max(today.day, 1)


# ---------- Overview ----------
if page == "Overview":
    st.markdown("### Good money habits start with awareness.")
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, "SPENT THIS MONTH", money(month_total), f"{len(this_month)} transactions"),
        (c2, "MONTHLY BUDGET LEFT", money(remaining),
         "Available to spend" if remaining >= 0 else "You are over budget"),
        (c3, "DAILY AVERAGE", money(daily_avg), "Average spend per day this month"),
        (c4, "ALL-TIME SPENDING", money(all_total), f"{len(df)} total transactions"),
    ]

    for col, label, value, note in cards:
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div>'
                f'<div class="metric-note">{note}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown(
        '<div class="section-title">Monthly budget progress</div>',
        unsafe_allow_html=True
    )
    progress = min(month_total / budget, 1.0) if budget > 0 else 0
    st.progress(progress)
    status = (
        "You're within your budget."
        if remaining >= 0
        else f"You've exceeded your budget by {money(abs(remaining))}."
    )
    st.markdown(
        f"<span class='small-muted'>{status} &nbsp; "
        f"{money(month_total)} of {money(budget)} used.</span>",
        unsafe_allow_html=True
    )

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown(
            '<div class="section-title">Spending by category</div>',
            unsafe_allow_html=True
        )
        if not this_month.empty:
            cat = (
                this_month.groupby("category", as_index=False)["amount"]
                .sum().sort_values("amount", ascending=False)
            )
            fig = px.pie(
                cat, names="category", values="amount", hole=.68,
                color_discrete_sequence=px.colors.qualitative.Prism
            )
            fig.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                legend_title_text="",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#334155"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No expenses this month yet. Add your first expense to see your spending breakdown.")

    with right:
        st.markdown(
            '<div class="section-title">Recent transactions</div>',
            unsafe_allow_html=True
        )
        if not df.empty:
            recent = df.head(6)[
                ["spent_on", "title", "category", "amount"]
            ].copy()
            recent["spent_on"] = recent["spent_on"].astype(str)
            recent["amount"] = recent["amount"].map(money)
            st.dataframe(recent, use_container_width=True, hide_index=True)
        else:
            st.info("Your latest transactions will appear here.")

        st.markdown(
            '<div class="section-title">A small money tip</div>',
            unsafe_allow_html=True
        )
        st.markdown(
            "> Review your top spending category once a week. "
            "One small adjustment can make a big difference over a month."
        )


# ---------- Transactions ----------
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
            start_date = st.date_input(
                "From", value=min(df["spent_on"]), max_value=today
            )
        with f3:
            end_date = st.date_input(
                "To", value=today, min_value=start_date, max_value=today
            )

        filtered = df[
            (df["spent_on"] >= start_date) & (df["spent_on"] <= end_date)
        ]
        if selected_cat != "All":
            filtered = filtered[filtered["category"] == selected_cat]

        total_filtered = (
            float(filtered["amount"].sum()) if not filtered.empty else 0
        )
        st.caption(
            f"{len(filtered)} transaction(s) · Total {money(total_filtered)}"
        )

        display = filtered[
            ["id", "spent_on", "title", "category",
             "payment_method", "amount", "notes"]
        ].copy()
        display["spent_on"] = display["spent_on"].astype(str)
        display["amount"] = display["amount"].map(money)
        st.dataframe(display, use_container_width=True, hide_index=True)

        with st.expander("Delete a transaction"):
            ids = filtered["id"].tolist()
            if ids:
                selected_id = st.selectbox("Select transaction ID", ids)
                if st.button("Delete selected transaction", type="secondary"):
                    try:
                        supabase.table("expenses").delete().eq(
                            "id", selected_id
                        ).eq("user_id", user_id).execute()
                        st.success("Transaction deleted.")
                        st.rerun()
                    except Exception:
                        st.error("Could not delete this transaction. Please try again.")


# ---------- Add expense ----------
elif page == "Add expense":
    st.markdown("### Add a new expense")
    st.write("Capture the details now. Your dashboard updates automatically.")

    with st.form("add_expense_form", clear_on_submit=True):
        a, b = st.columns(2)
        with a:
            title = st.text_input(
                "What did you spend on?",
                placeholder="e.g. Lunch with friends"
            )
            amount = st.number_input(
                "Amount (₹)", min_value=1.0, max_value=10000000.0,
                value=100.0, step=10.0
            )
            spent_on = st.date_input("Date", value=today, max_value=today)
        with b:
            category = st.selectbox("Category", CATEGORIES)
            payment = st.selectbox("Payment method", PAYMENT_METHODS)
            notes = st.text_input("Notes (optional)", placeholder="Add a short note")

        submitted = st.form_submit_button(
            "＋ Save expense", type="primary", use_container_width=True
        )

        if submitted:
            if not title.strip():
                st.error("Please enter what the expense was for.")
            else:
                try:
                    supabase.table("expenses").insert({
                        "user_id": user_id,
                        "expense_date": spent_on.isoformat(),
                        "title": title.strip(),
                        "category": category,
                        "amount": float(amount),
                        "payment_method": payment,
                        "notes": notes.strip()
                    }).execute()
                    st.success(f"Saved {money(float(amount))} for {title.strip()}.")
                    st.rerun()
                except Exception:
                    st.error("Could not save the expense. Please try again.")


# ---------- Budget & insights ----------
elif page == "Budget & insights":
    st.markdown("### Budget & insights")
    st.write("Set a monthly spending limit and explore your spending patterns.")

    with st.form("budget_form"):
        new_budget = st.number_input(
            "Monthly budget (₹)", min_value=100.0, max_value=100000000.0,
            value=float(budget), step=500.0
        )
        save = st.form_submit_button("Save monthly budget", type="primary")
        if save:
            try:
                set_budget(new_budget)
                st.success("Monthly budget updated.")
                st.rerun()
            except Exception:
                st.error("Could not update your budget. Please try again.")

    st.markdown(
        '<div class="section-title">Monthly spending trend</div>',
        unsafe_allow_html=True
    )
    if not df.empty:
        trend_df = df.copy()
        trend_df["month"] = (
            pd.to_datetime(trend_df["spent_on"])
            .dt.to_period("M").astype(str)
        )
        trend = trend_df.groupby("month", as_index=False)["amount"].sum()
        fig = px.bar(
            trend, x="month", y="amount",
            labels={"month": "Month", "amount": "Amount (₹)"},
            color="amount", color_continuous_scale="Blues"
        )
        fig.update_layout(
            showlegend=False,
            margin=dict(t=15, b=15, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown(
            '<div class="section-title">Category insights (all time)</div>',
            unsafe_allow_html=True
        )
        cat_all = (
            df.groupby("category", as_index=False)["amount"]
            .sum().sort_values("amount", ascending=False)
        )
        cat_all["share"] = cat_all["amount"] / cat_all["amount"].sum() * 100
        cat_all["amount"] = cat_all["amount"].map(money)
        cat_all["share"] = cat_all["share"].map(lambda x: f"{x:.1f}%")
        st.dataframe(cat_all, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇ Download transactions as CSV",
            csv, "pennywise_transactions.csv", "text/csv"
        )
    else:
        st.info("Add a few transactions to unlock your spending insights.")


# ---------- Footer ----------
st.divider()
st.markdown(
    "<div style='text-align:center;color:#94a3b8;font-size:.8rem'>"
    "PENNYWISE · Built with Python · Your account data is protected by Supabase"
    "</div>",
    unsafe_allow_html=True
)
