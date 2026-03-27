"""Shared UI utilities and helpers."""

import time

import pandas as pd
import streamlit as st


def timed(fn, *args, **kwargs) -> tuple:
    """Time a function call and return (result, elapsed_ms)."""
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, round((time.perf_counter() - t0) * 1000, 3)


def _badge(label: str, ms: float, color: str) -> None:
    """Render a timing badge."""
    st.markdown(
        f'<span style="background:{color};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.8rem;font-weight:600">'
        f"{label}: {ms} ms</span>",
        unsafe_allow_html=True,
    )


def show_timing_single(label: str, ms: float, color: str) -> None:
    """Show a single timing badge."""
    _badge(label, ms, color)


def show_timing_compare(ms_cached: float, ms_live: float) -> None:
    """Show two timing badges and speedup ratio."""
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


def search_df(df: pd.DataFrame, term: str, columns: list[str]) -> pd.DataFrame:
    """Filter DataFrame by search term in any of the given columns."""
    if not term:
        return df
    mask = pd.Series([False] * len(df), index=df.index)
    for col in columns:
        mask |= df[col].astype(str).str.contains(term, case=False, na=False)
    return df[mask]


def sort_df(df: pd.DataFrame, col: str, ascending: bool) -> pd.DataFrame:
    """Sort DataFrame by column."""
    return df.sort_values(by=col, ascending=ascending).reset_index(drop=True)
