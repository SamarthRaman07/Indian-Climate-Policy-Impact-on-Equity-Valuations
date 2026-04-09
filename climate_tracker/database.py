from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, Set

import pandas as pd
import streamlit as st

from climate_tracker.config import CACHE_TTL_SECONDS, DB_PATH, SEED_VERSION
from seed_db import COMPANY_UNIVERSE, POLICY_LIBRARY, seed_database


EXPECTED_COMPANY_COLUMNS = {"Ticker", "Company_Name", "Sector", "Market_Cap"}
EXPECTED_EMISSIONS_COLUMNS = {
    "Ticker",
    "Year",
    "Scope_1_MTCO2e",
    "Scope_2_MTCO2e",
    "Scope_3_MTCO2e",
}
EXPECTED_POLICY_COLUMNS = {
    "Policy_ID",
    "Name",
    "Year",
    "Category",
    "Carbon_Tax_INR_Per_Ton",
    "Green_Subsidy_INR_Cr",
    "Target_Scope",
    "Affected_Sectors",
    "Applicability_Factor",
}
EXPECTED_COMPANY_COUNT = len(COMPANY_UNIVERSE)
EXPECTED_POLICY_COUNT = len(POLICY_LIBRARY)
EXPECTED_SEED_VERSION = str(SEED_VERSION)


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
    """Return True when a table exists in the connected SQLite database."""
    row = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name = ?
        """,
        (table_name,),
    ).fetchone()
    return row is not None


def _table_columns(connection: sqlite3.Connection, table_name: str) -> Set[str]:
    """Return the available columns for a SQLite table."""
    return {
        row[1]
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }


def _row_count(connection: sqlite3.Connection, table_name: str) -> int:
    """Return row count for a table."""
    return int(connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])


def _metadata_value(connection: sqlite3.Connection, key: str) -> str | None:
    """Return a metadata value if the table exists and the key is present."""
    if not _table_exists(connection, "Metadata"):
        return None
    row = connection.execute(
        """
        SELECT Value
        FROM Metadata
        WHERE Key = ?
        """,
        (key,),
    ).fetchone()
    return None if row is None else str(row[0])


def _schema_is_current(connection: sqlite3.Connection) -> bool:
    """Validate that the database matches the emissions-enabled schema."""
    if not all(
        _table_exists(connection, table_name)
        for table_name in ("Companies", "Emissions_Data", "Policies")
    ):
        return False

    if not EXPECTED_COMPANY_COLUMNS.issubset(_table_columns(connection, "Companies")):
        return False
    if not EXPECTED_EMISSIONS_COLUMNS.issubset(
        _table_columns(connection, "Emissions_Data")
    ):
        return False
    if not EXPECTED_POLICY_COLUMNS.issubset(_table_columns(connection, "Policies")):
        return False

    company_count = _row_count(connection, "Companies")
    policy_count = _row_count(connection, "Policies")
    emissions_count = _row_count(connection, "Emissions_Data")
    seed_version = _metadata_value(connection, "seed_version")

    return (
        company_count >= EXPECTED_COMPANY_COUNT
        and policy_count >= EXPECTED_POLICY_COUNT
        and emissions_count >= EXPECTED_COMPANY_COUNT
        and seed_version == EXPECTED_SEED_VERSION
    )


def init_database(db_path: str = str(DB_PATH), force_reset: bool = False) -> Dict[str, int]:
    """Ensure the database is seeded and compatible with the current app schema."""
    resolved_db_path = Path(db_path)
    needs_seed = force_reset or not resolved_db_path.exists()

    if not needs_seed:
        with sqlite3.connect(resolved_db_path) as connection:
            needs_seed = not _schema_is_current(connection)

    if needs_seed:
        seed_summary = seed_database(db_path=resolved_db_path, force_reset=True)
        try:
            st.cache_data.clear()
        except Exception:
            pass
        return seed_summary

    with sqlite3.connect(resolved_db_path) as connection:
        return {
            "companies": _row_count(connection, "Companies"),
            "emissions_rows": _row_count(connection, "Emissions_Data"),
            "policies": _row_count(connection, "Policies"),
            "db_path": str(resolved_db_path),
        }


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_companies_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
    """Return the seeded company universe."""
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Ticker,
                Company_Name,
                Sector,
                Market_Cap
            FROM Companies
            ORDER BY Market_Cap DESC, Company_Name
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_emissions_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
    """Return the full emissions time series."""
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Ticker,
                Year,
                Scope_1_MTCO2e,
                Scope_2_MTCO2e,
                Scope_3_MTCO2e
            FROM Emissions_Data
            ORDER BY Year DESC, Ticker
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_available_emissions_years(db_path: str = str(DB_PATH)) -> list[int]:
    """Return all distinct emissions reporting years in descending order."""
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT Year
            FROM Emissions_Data
            ORDER BY Year DESC
            """
        ).fetchall()
    return [int(row[0]) for row in rows]


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_policies_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
    """Return the active climate policy library."""
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Policy_ID,
                Name,
                Year,
                Category,
                Carbon_Tax_INR_Per_Ton,
                Green_Subsidy_INR_Cr,
                Target_Scope,
                Affected_Sectors,
                Applicability_Factor
            FROM Policies
            ORDER BY Year DESC, Policy_ID
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_company_emissions_view(
    emissions_year: int,
    db_path: str = str(DB_PATH),
) -> pd.DataFrame:
    """Return the company-emissions join for a single reporting year."""
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                c.Ticker,
                c.Company_Name,
                c.Sector,
                c.Market_Cap,
                e.Year,
                e.Scope_1_MTCO2e,
                e.Scope_2_MTCO2e,
                e.Scope_3_MTCO2e
            FROM Companies c
            INNER JOIN Emissions_Data e
                ON c.Ticker = e.Ticker
            WHERE e.Year = ?
            ORDER BY c.Market_Cap DESC, c.Company_Name
            """,
            connection,
            params=(emissions_year,),
        )
