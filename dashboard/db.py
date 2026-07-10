import sqlite3
from pathlib import Path
from typing import Optional, Sequence

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "job_market.db"


def get_connection() -> sqlite3.Connection:
    """Open a new SQLite connection to the job market database.

    A new connection is created per call rather than cached as a
    singleton, since Streamlit can execute callbacks on different
    threads and SQLite connections are not safe to share across threads
    without care. Opening a local SQLite file is fast enough that this
    has no meaningful performance cost.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run the ETL pipeline "
            f"(python main.py) before launching the dashboard."
        )
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    # Enforce FK constraints (job_skills.job_id -> jobs.job_id) for safety.
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@st.cache_data(show_spinner=False)
def execute_query(sql: str, params: Optional[Sequence] = None) -> pd.DataFrame:
    """Execute a parameterized SQL query against job_market.db and return
    the result as a DataFrame.

    Parameters
    ----------
    sql:
        SQL text using `?` placeholders for any user-controlled values.
        NEVER pass a string that has already had values interpolated
        into it via f-string/.format()/concatenation.
    params:
        Sequence of parameter values matching the `?` placeholders in
        `sql`, in order. Pass None (or omit) for queries with no
        parameters.

    Returns
    -------
    pandas.DataFrame
        The query result set. For aggregation queries this is already
        small (grouped/summarized) — this function does not perform any
        additional processing on the returned rows.
    """
    conn = get_connection()
    try:
        df = pd.read_sql_query(sql, conn, params=list(params) if params else None)
    finally:
        conn.close()
    return df


@st.cache_data(show_spinner=False)
def execute_scalar(sql: str, params: Optional[Sequence] = None):
    """Execute a query expected to return a single scalar value
    (e.g. a COUNT(*) or AVG(...) with no GROUP BY) and return that value
    directly instead of a DataFrame. Returns None if the query returns
    no rows or the value is NULL.
    """
    conn = get_connection()
    try:
        cursor = conn.execute(sql, list(params) if params else [])
        row = cursor.fetchone()
    finally:
        conn.close()
    if row is None or row[0] is None:
        return None
    return row[0]