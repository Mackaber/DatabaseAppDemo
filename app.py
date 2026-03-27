from datetime import datetime

import pandas as pd
import streamlit as st

from lib.database import SessionLocal
from lib.readers import query_customers, query_orders, query_products, get_all_coupons
import lib.cached as cached
import lib.live as live

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="DB Admin", page_icon="🗄️", layout="wide")
st.title("🗄️ Database Admin")

# ── ORM-to-DataFrame converters ───────────────────────────────────────────────

def customers_to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame([{"ID": r.id, "Name": r.name, "Email": r.email} for r in rows])


def products_to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame([{"ID": r.id, "Name": r.name, "Price ($)": r.price} for r in rows])


def orders_to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "ID": r.id,
                "Customer": r.customer.name,
                "Product": r.product.name,
                "Price ($)": r.product.price,
                "Quantity": r.quantity,
                "Total ($)": round(r.product.price * r.quantity, 2),
                "Date": r.date,
            }
            for r in rows
        ]
    )


# ── Cached full-table loaders (for controls and cached render path) ───────────

@st.cache_data(ttl=60)
def load_customers_cached() -> pd.DataFrame:
    session = SessionLocal()
    try:
        return customers_to_df(query_customers(session))
    finally:
        session.close()


@st.cache_data(ttl=60)
def load_products_cached() -> pd.DataFrame:
    session = SessionLocal()
    try:
        return products_to_df(query_products(session))
    finally:
        session.close()


@st.cache_data(ttl=60)
def load_orders_cached() -> pd.DataFrame:
    session = SessionLocal()
    try:
        return orders_to_df(query_orders(session))
    finally:
        session.close()


# ── Sidebar ───────────────────────────────────────────────────────────────────

page = st.sidebar.radio(
    "Table",
    ["👤 Customers", "📦 Products", "🛒 Orders", "Coupons"],
    label_visibility="collapsed",
)

st.sidebar.divider()

data_source = st.sidebar.selectbox(
    "Data source",
    ["📦 Cached", "🔍 Live Query"],
    help=(
        "Cached — full table from st.cache_data, filtered with pandas.\n"
        "Live Query — SQLAlchemy query with SQL-level filters on every render."
    ),
)

if st.sidebar.button("🔄 Refresh / clear cache"):
    st.cache_data.clear()
    st.rerun()


# ── Page Router ───────────────────────────────────────────────────────────────
if page == "Coupons":
    rows = get_all_coupons(SessionLocal())
    df = pd.DataFrame([{"ID": r.id, "Code": r.code, "Discount": f"{r.discount}%"} for r in rows])
    st.dataframe(df, use_container_width=True, hide_index=True)
elif page == "👤 Customers":
    full_df = load_customers_cached()
    orders_full = load_orders_cached()

    c1, c2, c3 = st.columns([3, 2, 1])
    search = c1.text_input("🔍 Search name or email", key="cust_search")
    sort_col = c2.selectbox("Sort by", full_df.columns.tolist(), key="cust_sort")
    asc = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="cust_order") == "⬆ Asc"

    if data_source == "📦 Cached":
        cached.render_customers(full_df, orders_full, search, sort_col, asc)
    else:
        live.render_customers(search, sort_col, asc)

elif page == "📦 Products":
    full_df = load_products_cached()

    c1, c2, c3 = st.columns([3, 2, 1])
    search = c1.text_input("🔍 Search name", key="prod_search")
    sort_col = c2.selectbox("Sort by", full_df.columns.tolist(), key="prod_sort")
    asc = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="prod_order") == "⬆ Asc"

    price_min_bound = float(full_df["Price ($)"].min())
    price_max_bound = float(full_df["Price ($)"].max())
    p_min, p_max = st.slider(
        "Price range ($)",
        min_value=price_min_bound,
        max_value=price_max_bound,
        value=(price_min_bound, price_max_bound),
        step=0.01,
        key="prod_price",
    )

    if data_source == "📦 Cached":
        cached.render_products(full_df, search, sort_col, asc, p_min, p_max)
    else:
        live.render_products(search, sort_col, asc, p_min, p_max)

elif page == "🛒 Orders":
    full_df = load_orders_cached()

    c1, c2, c3 = st.columns([3, 2, 1])
    search = c1.text_input("🔍 Search customer or product", key="ord_search")
    sort_col = c2.selectbox(
        "Sort by",
        full_df.columns.tolist(),
        index=full_df.columns.tolist().index("Date"),
        key="ord_sort",
    )
    asc = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="ord_order") == "⬆ Asc"

    f1, f2, f3 = st.columns(3)
    customer_options = ["All"] + sorted(full_df["Customer"].unique().tolist())
    product_options = ["All"] + sorted(full_df["Product"].unique().tolist())
    sel_customer = f1.selectbox("Customer", customer_options, key="ord_cust")
    sel_product = f2.selectbox("Product", product_options, key="ord_prod")

    date_range = None
    if not full_df["Date"].isna().all():
        min_date = full_df["Date"].min().date()
        max_date = full_df["Date"].max().date()
        date_range = f3.date_input(
            "Date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="ord_date",
        )

    cust_filter = sel_customer if sel_customer != "All" else None
    prod_filter = sel_product if sel_product != "All" else None
    d_start = (
        datetime(date_range[0].year, date_range[0].month, date_range[0].day)
        if date_range and len(date_range) == 2
        else None
    )
    d_end = (
        datetime(date_range[1].year, date_range[1].month, date_range[1].day, 23, 59, 59)
        if date_range and len(date_range) == 2
        else None
    )

    if data_source == "📦 Cached":
        cached.render_orders(full_df, search, sort_col, asc, cust_filter, prod_filter, d_start, d_end)
    else:
        live.render_orders(search, sort_col, asc, cust_filter, prod_filter, d_start, d_end)
