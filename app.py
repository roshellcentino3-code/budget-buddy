import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
from datetime import datetime
import hashlib

# ---------------- DATABASE ----------------
conn = sqlite3.connect("expenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    date TEXT,
    item TEXT,
    category TEXT,
    amount REAL
)
""")

conn.commit()

# ---------------- SECURITY ----------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ---------------- FUNCTIONS ----------------
def add_expense(user, date, item, category, amount):
    cursor.execute(
        "INSERT INTO expenses (username, date, item, category, amount) VALUES (?, ?, ?, ?, ?)",
        (user, date, item, category, amount)
    )
    conn.commit()

def get_expenses(user):
    return pd.read_sql(
        "SELECT * FROM expenses WHERE username=?",
        conn,
        params=(user,)
    )

def delete_expense(expense_id):
    cursor.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
    conn.commit()

# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None

# ---------------- TITLE ----------------
st.title("💰 Multi-User Expense Tracker")

# ---------------- LOGIN / REGISTER ----------------
if not st.session_state.user:
    st.subheader("🔐 Login / Register")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    # REGISTER
    with col1:
        if st.button("Register"):
            if username and password:
                try:
                    cursor.execute(
                        "INSERT INTO users VALUES (?, ?)",
                        (username, hash_password(password))
                    )
                    conn.commit()
                    st.success("Registered! You can login now.")
                except:
                    st.error("Username already exists")
            else:
                st.warning("Fill all fields")

    # LOGIN
    with col2:
        if st.button("Login"):
            user = cursor.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, hash_password(password))
            ).fetchone()

            if user:
                st.session_state.user = username
                st.success(f"Welcome {username}!")
                st.rerun()
            else:
                st.error("Invalid login")

# ---------------- MAIN APP ----------------
else:
    st.sidebar.write(f"👤 {st.session_state.user}")
    menu = st.sidebar.selectbox("Menu", ["Add", "View", "Analytics", "Logout"])

    # ---------------- ADD ----------------
    if menu == "Add":
        st.subheader("Add Expense")

        with st.form("form"):
            date = st.date_input("Date", datetime.now())
            item = st.text_input("Item")
            category = st.selectbox("Category", ["Food", "Transport", "Bills", "School", "Others"])
            amount = st.number_input("Amount", min_value=0.0)

            submit = st.form_submit_button("Add")

            if submit and item:
                add_expense(st.session_state.user, str(date), item, category, amount)
                st.success("Expense added!")

    # ---------------- VIEW ----------------
    elif menu == "View":
        st.subheader("Your Expenses")

        df = get_expenses(st.session_state.user)
        st.dataframe(df)

        if not df.empty:
            st.write("### Total:", df["amount"].sum())

            delete_id = st.number_input("Enter ID to delete", min_value=0)
            if st.button("Delete"):
                delete_expense(delete_id)
                st.warning("Deleted!")

    # ---------------- ANALYTICS ----------------
    elif menu == "Analytics":
        st.subheader("📊 Spending Analysis")

        df = get_expenses(st.session_state.user)

        if not df.empty:

            # Convert date
            df["date"] = pd.to_datetime(df["date"])
            df["month"] = df["date"].dt.to_period("M").astype(str)

            # Month filter
            months = sorted(df["month"].unique())
            selected_month = st.selectbox("Select Month", months)

            filtered_df = df[df["month"] == selected_month]

            st.write(f"### 📅 Report for {selected_month}")
            st.dataframe(filtered_df)

            # Total
            total = filtered_df["amount"].sum()
            st.write("### 💰 Total Spending:", total)

            # PIE CHART
            st.subheader("🥧 Category Distribution")
            category_data = filtered_df.groupby("category")["amount"].sum()

            if not category_data.empty:
                fig1, ax1 = plt.subplots()
                ax1.pie(category_data, labels=category_data.index, autopct="%1.1f%%")
                ax1.set_title("Spending by Category")
                st.pyplot(fig1)

            # BAR CHART
            st.subheader("📊 Category Comparison")
            fig2, ax2 = plt.subplots()
            category_data.plot(kind="bar", ax=ax2)
            st.pyplot(fig2)

            # MONTHLY TREND
            st.subheader("📈 Monthly Trend")
            monthly_total = df.groupby("month")["amount"].sum()

            fig3, ax3 = plt.subplots()
            monthly_total.plot(kind="line", marker='o', ax=ax3)
            st.pyplot(fig3)

        else:
            st.info("No data yet")

    # ---------------- LOGOUT ----------------
    elif menu == "Logout":
        st.session_state.user = None
        st.rerun()