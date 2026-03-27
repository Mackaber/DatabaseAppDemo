"""Live query rendering functions."""

from datetime import datetime

import pandas as pd
import streamlit as st

from .database import SessionLocal
from .readers import query_customers, query_orders, query_products
from .ui_helpers import show_timing_single, timed


def _customers_to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame([{"ID": r.id, "Name": r.name, "Email": r.email} for r in rows])


def _products_to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame([{"ID": r.id, "Name": r.name, "Price ($)": r.price} for r in rows])


def _orders_to_df(rows: list) -> pd.DataFrame:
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


def render_customers(search: str, sort_col: str, asc: bool) -> None:
    """Render customers page using live SQL queries."""
    session = SessionLocal()
    try:
        rows, ms = timed(query_customers, session, search, sort_col, asc)
    finally:
        session.close()
    result = _customers_to_df(rows)

    # Metrics (from full cached data, but for live mode we show live result count)
    m1, m2, m3 = st.columns(3)
    m1.metric("Results returned", len(result))
    m2.metric("(metrics skipped)", "—")
    m3.metric("(in live mode)", "—")

    st.divider()

    st.caption(f"{len(result)} record(s) shown")
    show_timing_single("🔍 Live SQL query", ms, "#1565c0")
    st.dataframe(result, use_container_width=True, hide_index=True)


def render_products(search: str, sort_col: str, asc: bool, p_min: float, p_max: float) -> None:
    """Render products page using live SQL queries."""
    session = SessionLocal()
    try:
        rows, ms = timed(query_products, session, search, sort_col, asc, p_min, p_max)
    finally:
        session.close()
    result = _products_to_df(rows)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total results", len(result))
    if not result.empty:
        m2.metric("Min price in results", f"${result['Price ($)'].min():.2f}")
        m3.metric("Max price in results", f"${result['Price ($)'].max():.2f}")
        m4.metric("Avg price in results", f"${result['Price ($)'].mean():.2f}")
    else:
        m2.metric("Min price", "—")
        m3.metric("Max price", "—")
        m4.metric("Avg price", "—")

    st.divider()

    st.caption(f"{len(result)} record(s) shown")
    show_timing_single("🔍 Live SQL query", ms, "#1565c0")
    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
        column_config={"Price ($)": st.column_config.NumberColumn(format="$%.2f")},
    )


def render_orders(
    search: str,
    sort_col: str,
    asc: bool,
    cust_filter: str,
    prod_filter: str,
    d_start: datetime,
    d_end: datetime,
) -> None:
    """Render orders page using live SQL queries."""
    session = SessionLocal()
    try:
        rows, ms = timed(query_orders, session, search, sort_col, asc, cust_filter, prod_filter, d_start, d_end)
    finally:
        session.close()
    result = _orders_to_df(rows)

    revenue = result["Total ($)"].sum() if not result.empty else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Orders returned", len(result))
    m2.metric("Revenue in results", f"${revenue:,.2f}")
    if not result.empty:
        m3.metric("Avg order value", f"${result['Total ($)'].mean():.2f}")
        m4.metric("Total units", int(result["Quantity"].sum()))
    else:
        m3.metric("Avg order value", "—")
        m4.metric("Total units", "—")

    st.divider()

    st.caption(f"{len(result)} record(s) shown  |  subtotal: ${result['Total ($)'].sum():,.2f}")
    show_timing_single("🔍 Live SQL query", ms, "#1565c0")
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
