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
    "Scope_3_Disclosed",
    "Data_Status",
    "Source_ID",
    "Reporting_Period",
}
EXPECTED_SOURCE_COLUMNS = {
    "Source_ID",
    "Ticker",
    "Reporting_Period",
    "Coverage",
    "Source_Name",
    "Source_URL",
    "Source_Type",
}
EXPECTED_POLICY_COLUMNS = {
    "Policy_ID",
    "Name",
    "Year",
    "Category",
    "Modeled_Cost_Signal_INR_Per_Ton",
    "Official_Subsidy_Outlay_INR_Cr",
    "Target_Scope",
    "Affected_Sectors",
    "Applicability_Factor",
    "Official_Source_Name",
    "Official_Source_URL",
}
EXPECTED_FACILITY_COLUMNS = {
    "Location_ID",
    "Ticker",
    "Facility_Name",
    "City",
    "State",
    "Latitude",
    "Longitude",
    "Site_Type",
}
EXPECTED_COMPANY_COUNT = len(COMPANY_UNIVERSE)
EXPECTED_POLICY_COUNT = len(POLICY_LIBRARY)
EXPECTED_SEED_VERSION = str(SEED_VERSION)


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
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
    return {
        row[1]
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }


def _row_count(connection: sqlite3.Connection, table_name: str) -> int:
    return int(connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])


def _metadata_value(connection: sqlite3.Connection, key: str) -> str | None:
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
    required_tables = (
        "Companies",
        "Emissions_Data",
        "Emissions_Sources",
        "Policies",
        "Facility_Locations",
    )
    if not all(_table_exists(connection, table_name) for table_name in required_tables):
        return False

    if not EXPECTED_COMPANY_COLUMNS.issubset(_table_columns(connection, "Companies")):
        return False
    if not EXPECTED_EMISSIONS_COLUMNS.issubset(
        _table_columns(connection, "Emissions_Data")
    ):
        return False
    if not EXPECTED_SOURCE_COLUMNS.issubset(
        _table_columns(connection, "Emissions_Sources")
    ):
        return False
    if not EXPECTED_POLICY_COLUMNS.issubset(_table_columns(connection, "Policies")):
        return False
    if not EXPECTED_FACILITY_COLUMNS.issubset(
        _table_columns(connection, "Facility_Locations")
    ):
        return False

    return (
        _row_count(connection, "Companies") >= EXPECTED_COMPANY_COUNT
        and _row_count(connection, "Policies") >= EXPECTED_POLICY_COUNT
        and _metadata_value(connection, "seed_version") == EXPECTED_SEED_VERSION
    )


def init_database(
    db_path: str = str(DB_PATH),
    force_reset: bool = False,
) -> Dict[str, int]:
    """Ensure the database is seeded and aligned to the current schema."""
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
            "emissions_sources": _row_count(connection, "Emissions_Sources"),
            "facilities": _row_count(connection, "Facility_Locations"),
            "db_path": str(resolved_db_path),
        }


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_companies_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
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
def get_available_emissions_years(db_path: str = str(DB_PATH)) -> list[int]:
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
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Policy_ID,
                Name,
                Year,
                Category,
                Modeled_Cost_Signal_INR_Per_Ton,
                Official_Subsidy_Outlay_INR_Cr,
                Target_Scope,
                Affected_Sectors,
                Applicability_Factor,
                Official_Source_Name,
                Official_Source_URL,
                Summary,
                Impact_Notes,
                Is_Modeled_Signal
            FROM Policies
            ORDER BY Year DESC, Policy_ID
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_emissions_sources_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Source_ID,
                Ticker,
                Reporting_Period,
                Coverage,
                Source_Name,
                Source_URL,
                Source_Type,
                Assurance,
                Notes
            FROM Emissions_Sources
            ORDER BY Ticker, Reporting_Period DESC
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_facility_locations_dataframe(db_path: str = str(DB_PATH)) -> pd.DataFrame:
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            """
            SELECT
                Location_ID,
                Ticker,
                Facility_Name,
                City,
                State,
                Latitude,
                Longitude,
                Site_Type,
                Source_Name,
                Source_URL,
                Notes
            FROM Facility_Locations
            ORDER BY Ticker, Facility_Name
            """,
            connection,
        )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def get_company_emissions_view(
    emissions_year: int,
    db_path: str = str(DB_PATH),
) -> pd.DataFrame:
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
                e.Scope_3_MTCO2e,
                e.Scope_3_Disclosed,
                e.Data_Status,
                e.Source_ID,
                e.Reporting_Period,
                s.Source_Name,
                s.Source_URL,
                s.Source_Type,
                s.Coverage,
                s.Assurance,
                s.Notes
            FROM Companies c
            INNER JOIN Emissions_Data e
                ON c.Ticker = e.Ticker
            LEFT JOIN Emissions_Sources s
                ON e.Source_ID = s.Source_ID
            WHERE e.Year = ?
            ORDER BY c.Market_Cap DESC, c.Company_Name
            """,
            connection,
            params=(emissions_year,),
        )
