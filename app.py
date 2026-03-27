import time
from datetime import datetime

import pandas as pd
import streamlit as st

from lib.database import SessionLocal
from lib.readers import query_customers, query_orders, query_products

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


# ── Cached full-table loaders (no filters — cache stores the complete table) ──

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


# ── Pandas helpers — used by the cached path to filter/sort in Python ─────────

def search_df(df: pd.DataFrame, term: str, columns: list[str]) -> pd.DataFrame:
    if not term:
        return df
    mask = pd.Series([False] * len(df), index=df.index)
    for col in columns:
        mask |= df[col].astype(str).str.contains(term, case=False, na=False)
    return df[mask]


def sort_df(df: pd.DataFrame, col: str, ascending: bool) -> pd.DataFrame:
    return df.sort_values(by=col, ascending=ascending).reset_index(drop=True)


# ── Timing ────────────────────────────────────────────────────────────────────

def timed(fn, *args, **kwargs) -> tuple:
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, round((time.perf_counter() - t0) * 1000, 3)


def _badge(label: str, ms: float, color: str) -> None:
    st.markdown(
        f'<span style="background:{color};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.8rem;font-weight:600">'
        f"{label}: {ms} ms</span>",
        unsafe_allow_html=True,
    )


def show_timing_single(label: str, ms: float, color: str) -> None:
    _badge(label, ms, color)


def show_timing_compare(ms_cached: float, ms_live: float) -> None:
    c1, c2 = st.columns(2)
    with c1:
        _badge("📦 Cache + pandas filter", ms_cached, "#2e7d32")
    with c2:
        _badge("🔍 Live SQL query", ms_live, "#1565c0")
    if ms_cached > 0:
        ratio = ms_live / ms_cached
        msg = (
            f"Cache + pandas was **{ratio:.1f}×** faster than live SQL"
            if ratio >= 1
            else f"Live SQL was **{1/ratio:.1f}×** faster than cache + pandas"
        )
        st.caption(msg)


# ── Sidebar ───────────────────────────────────────────────────────────────────

page = st.sidebar.radio(
    "Table",
    ["👤 Customers", "📦 Products", "🛒 Orders"],
    label_visibility="collapsed",
)

st.sidebar.divider()

data_source = st.sidebar.selectbox(
    "Data source",
    ["📦 Cached", "🔍 Live Query", "⚖️ Compare"],
    help=(
        "Cached — full table from st.cache_data, filtered with pandas.\n"
        "Live Query — SQLAlchemy query with SQL-level filters on every render.\n"
        "Compare — runs both paths and shows elapsed time side-by-side."
    ),
)

if st.sidebar.button("🔄 Refresh / clear cache"):
    st.cache_data.clear()
    st.rerun()


# ── Customers ─────────────────────────────────────────────────────────────────

if page == "👤 Customers":
    full_df = load_customers_cached()
    orders_full = load_orders_cached()
    with_orders = orders_full["Customer"].nunique() if not orders_full.empty else 0

    m1, m2, m3 = st.columns(3)
    m1.metric("Total customers", len(full_df))
    m2.metric("Customers with orders", with_orders)
    m3.metric("Customers without orders", len(full_df) - with_orders)

    st.divider()

    c1, c2, c3 = st.columns([3, 2, 1])
    search   = c1.text_input("🔍 Search name or email", key="cust_search")
    sort_col = c2.selectbox("Sort by", full_df.columns.tolist(), key="cust_sort")
    asc      = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="cust_order") == "⬆ Asc"

    if data_source == "📦 Cached":
        result, ms = timed(lambda: sort_df(search_df(full_df, search, ["Name", "Email"]), sort_col, asc))
        st.caption(f"{len(result)} record(s) shown")
        show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")

    elif data_source == "🔍 Live Query":
        session = SessionLocal()
        try:
            rows, ms = timed(query_customers, session, search, sort_col, asc)
        finally:
            session.close()
        result = customers_to_df(rows)
        st.caption(f"{len(result)} record(s) shown")
        show_timing_single("🔍 Live SQL query", ms, "#1565c0")

    else:  # Compare
        cached_result, ms_cached = timed(
            lambda: sort_df(search_df(full_df, search, ["Name", "Email"]), sort_col, asc)
        )
        session = SessionLocal()
        try:
            rows, ms_live = timed(query_customers, session, search, sort_col, asc)
        finally:
            session.close()
        result = cached_result
        st.caption(f"{len(result)} record(s) shown")
        show_timing_compare(ms_cached, ms_live)

    st.dataframe(result, use_container_width=True, hide_index=True)


# ── Products ──────────────────────────────────────────────────────────────────

elif page == "📦 Products":
    full_df = load_products_cached()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total products", len(full_df))
    m2.metric("Min price",  f"${full_df['Price ($)'].min():.2f}")
    m3.metric("Max price",  f"${full_df['Price ($)'].max():.2f}")
    m4.metric("Avg price",  f"${full_df['Price ($)'].mean():.2f}")

    st.divider()

    c1, c2, c3 = st.columns([3, 2, 1])
    search   = c1.text_input("🔍 Search name", key="prod_search")
    sort_col = c2.selectbox("Sort by", full_df.columns.tolist(), key="prod_sort")
    asc      = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="prod_order") == "⬆ Asc"

    price_min_bound = float(full_df["Price ($)"].min())
    price_max_bound = float(full_df["Price ($)"].max())
    price_range = st.slider(
        "Price range ($)",
        min_value=price_min_bound,
        max_value=price_max_bound,
        value=(price_min_bound, price_max_bound),
        step=0.01,
        key="prod_price",
    )
    p_min, p_max = price_range

    def _pandas_products():
        r = search_df(full_df, search, ["Name"])
        r = r[r["Price ($)"].between(p_min, p_max)]
        return sort_df(r, sort_col, asc)

    if data_source == "📦 Cached":
        result, ms = timed(_pandas_products)
        st.caption(f"{len(result)} record(s) shown")
        show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")

    elif data_source == "🔍 Live Query":
        session = SessionLocal()
        try:
            rows, ms = timed(query_products, session, search, sort_col, asc, p_min, p_max)
        finally:
            session.close()
        result = products_to_df(rows)
        st.caption(f"{len(result)} record(s) shown")
        show_timing_single("🔍 Live SQL query", ms, "#1565c0")

    else:  # Compare
        cached_result, ms_cached = timed(_pandas_products)
        session = SessionLocal()
        try:
            rows, ms_live = timed(query_products, session, search, sort_col, asc, p_min, p_max)
        finally:
            session.close()
        result = cached_result
        st.caption(f"{len(result)} record(s) shown")
        show_timing_compare(ms_cached, ms_live)

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
        column_config={"Price ($)": st.column_config.NumberColumn(format="$%.2f")},
    )


# ── Orders ────────────────────────────────────────────────────────────────────

elif page == "🛒 Orders":
    full_df = load_orders_cached()

    revenue = full_df["Total ($)"].sum()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total orders",     len(full_df))
    m2.metric("Total revenue",    f"${revenue:,.2f}")
    m3.metric("Avg order value",  f"${full_df['Total ($)'].mean():.2f}")
    m4.metric("Total units sold", int(full_df["Quantity"].sum()))

    st.divider()

    c1, c2, c3 = st.columns([3, 2, 1])
    search   = c1.text_input("🔍 Search customer or product", key="ord_search")
    sort_col = c2.selectbox(
        "Sort by",
        full_df.columns.tolist(),
        index=full_df.columns.tolist().index("Date"),
        key="ord_sort",
    )
    asc = c3.radio("Order", ["⬆ Asc", "⬇ Desc"], key="ord_order") == "⬆ Asc"

    f1, f2, f3 = st.columns(3)
    customer_options = ["All"] + sorted(full_df["Customer"].unique().tolist())
    product_options  = ["All"] + sorted(full_df["Product"].unique().tolist())
    sel_customer = f1.selectbox("Customer", customer_options, key="ord_cust")
    sel_product  = f2.selectbox("Product",  product_options,  key="ord_prod")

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
    prod_filter = sel_product  if sel_product  != "All" else None
    d_start = datetime(date_range[0].year, date_range[0].month, date_range[0].day) \
        if date_range and len(date_range) == 2 else None
    d_end = datetime(date_range[1].year, date_range[1].month, date_range[1].day, 23, 59, 59) \
        if date_range and len(date_range) == 2 else None

    def _pandas_orders():
        r = search_df(full_df, search, ["Customer", "Product"])
        if cust_filter:
            r = r[r["Customer"] == cust_filter]
        if prod_filter:
            r = r[r["Product"] == prod_filter]
        if d_start and d_end:
            r = r[r["Date"].between(pd.Timestamp(d_start), pd.Timestamp(d_end))]
        return sort_df(r, sort_col, asc)

    if data_source == "📦 Cached":
        result, ms = timed(_pandas_orders)
        st.caption(f"{len(result)} record(s) shown  |  subtotal: ${result['Total ($)'].sum():,.2f}")
        show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")

    elif data_source == "🔍 Live Query":
        session = SessionLocal()
        try:
            rows, ms = timed(query_orders, session, search, sort_col, asc, cust_filter, prod_filter, d_start, d_end)
        finally:
            session.close()
        result = orders_to_df(rows)
        st.caption(f"{len(result)} record(s) shown  |  subtotal: ${result['Total ($)'].sum():,.2f}")
        show_timing_single("🔍 Live SQL query", ms, "#1565c0")

    else:  # Compare
        cached_result, ms_cached = timed(_pandas_orders)
        session = SessionLocal()
        try:
            rows, ms_live = timed(query_orders, session, search, sort_col, asc, cust_filter, prod_filter, d_start, d_end)
        finally:
            session.close()
        result = cached_result
        st.caption(f"{len(result)} record(s) shown  |  subtotal: ${result['Total ($)'].sum():,.2f}")
        show_timing_compare(ms_cached, ms_live)

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Price ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Total ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Date": st.column_config.DatetimeColumn(format="YYYY-MM-DD"),
        },
    )
