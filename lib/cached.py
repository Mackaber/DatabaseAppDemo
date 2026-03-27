"""Cached data path rendering functions."""

from datetime import datetime

import pandas as pd
import streamlit as st

from .ui_helpers import search_df, sort_df, show_timing_single, timed


def render_customers(full_df: pd.DataFrame, orders_full: pd.DataFrame, search: str, sort_col: str, asc: bool) -> None:
    """Render customers page using cached data + pandas filtering."""
    with_orders = orders_full["Customer"].nunique() if not orders_full.empty else 0
    m1, m2, m3 = st.columns(3)
    m1.metric("Total customers", len(full_df))
    m2.metric("Customers with orders", with_orders)
    m3.metric("Customers without orders", len(full_df) - with_orders)

    st.divider()

    result, ms = timed(lambda: sort_df(search_df(full_df, search, ["Name", "Email"]), sort_col, asc))
    st.caption(f"{len(result)} record(s) shown")
    show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")
    st.dataframe(result, use_container_width=True, hide_index=True)


def render_products(full_df: pd.DataFrame, search: str, sort_col: str, asc: bool, p_min: float, p_max: float) -> None:
    """Render products page using cached data + pandas filtering."""
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total products", len(full_df))
    m2.metric("Min price", f"${full_df['Price ($)'].min():.2f}")
    m3.metric("Max price", f"${full_df['Price ($)'].max():.2f}")
    m4.metric("Avg price", f"${full_df['Price ($)'].mean():.2f}")

    st.divider()

    def _get_products():
        r = search_df(full_df, search, ["Name"])
        r = r[r["Price ($)"].between(p_min, p_max)]
        return sort_df(r, sort_col, asc)

    result, ms = timed(_get_products)
    st.caption(f"{len(result)} record(s) shown")
    show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")
    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
        column_config={"Price ($)": st.column_config.NumberColumn(format="$%.2f")},
    )


def render_orders(
    full_df: pd.DataFrame,
    search: str,
    sort_col: str,
    asc: bool,
    cust_filter: str,
    prod_filter: str,
    d_start: datetime,
    d_end: datetime,
) -> None:
    """Render orders page using cached data + pandas filtering."""
    revenue = full_df["Total ($)"].sum()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total orders", len(full_df))
    m2.metric("Total revenue", f"${revenue:,.2f}")
    m3.metric("Avg order value", f"${full_df['Total ($)'].mean():.2f}")
    m4.metric("Total units sold", int(full_df["Quantity"].sum()))

    st.divider()

    def _get_orders():
        r = search_df(full_df, search, ["Customer", "Product"])
        if cust_filter:
            r = r[r["Customer"] == cust_filter]
        if prod_filter:
            r = r[r["Product"] == prod_filter]
        if d_start and d_end:
            r = r[r["Date"].between(pd.Timestamp(d_start), pd.Timestamp(d_end))]
        return sort_df(r, sort_col, asc)

    result, ms = timed(_get_orders)
    st.caption(f"{len(result)} record(s) shown  |  subtotal: ${result['Total ($)'].sum():,.2f}")
    show_timing_single("📦 Cache + pandas filter", ms, "#2e7d32")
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
