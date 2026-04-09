from __future__ import annotations

from pathlib import Path

APP_TITLE = "Indian Climate Policy Shock Monitor"
APP_SUBTITLE = (
    "A climate-finance dashboard for Indian large caps combining policy risk, "
    "Scope 1-2-3 emissions, and five-year market value sensitivity."
)
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "climate_policy_tracker.db"
CACHE_TTL_SECONDS = 3600
DEFAULT_EMISSIONS_YEAR = 2024
DEFAULT_SHADOW_CARBON_PRICE = 1_500
PROJECTION_HORIZON_YEARS = 5

SCOPE_COLUMNS = [
    "Scope_1_MTCO2e",
    "Scope_2_MTCO2e",
    "Scope_3_MTCO2e",
]
SCOPE_LABEL_MAP = {
    "Scope_1_MTCO2e": "Scope 1",
    "Scope_2_MTCO2e": "Scope 2",
    "Scope_3_MTCO2e": "Scope 3",
}
SCOPE_COLORS = {
    "Scope 1": "#0f766e",
    "Scope 2": "#0284c7",
    "Scope 3": "#94a3b8",
}
SECTOR_COLORS = {
    "Energy": "#7c2d12",
    "Utilities": "#0f766e",
    "Materials": "#b45309",
    "Industrials": "#475569",
    "Automobiles": "#2563eb",
    "Information Technology": "#7c3aed",
    "Financial Services": "#0f172a",
    "Consumer Staples": "#15803d",
    "Consumer Discretionary": "#dc2626",
    "Healthcare": "#0891b2",
    "Telecom": "#7e22ce",
    "Real Estate": "#9333ea",
    "Transportation": "#ea580c",
    "Communication Services": "#db2777",
}
POLICY_CATEGORY_ORDER = ["Regulatory", "Transition", "Financial"]

SECTOR_MODEL_ASSUMPTIONS = {
    "Energy": {
        "scope1_base": (700_000, 1_800_000),
        "scope2_multiplier": (0.08, 0.22),
        "scope3_multiplier": (5.0, 12.0),
        "missing_scope3_rate": 0.08,
        "grid_pass_through_factor": 0.60,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 7.5,
        "market_cap_sensitivity": 1.35,
    },
    "Utilities": {
        "scope1_base": (450_000, 1_300_000),
        "scope2_multiplier": (0.10, 0.28),
        "scope3_multiplier": (0.30, 1.10),
        "missing_scope3_rate": 0.12,
        "grid_pass_through_factor": 0.65,
        "supply_chain_factor": 0.08,
        "ebitda_multiple": 8.5,
        "market_cap_sensitivity": 1.20,
    },
    "Materials": {
        "scope1_base": (550_000, 1_600_000),
        "scope2_multiplier": (0.20, 0.55),
        "scope3_multiplier": (0.80, 3.50),
        "missing_scope3_rate": 0.10,
        "grid_pass_through_factor": 0.48,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 6.5,
        "market_cap_sensitivity": 1.45,
    },
    "Industrials": {
        "scope1_base": (90_000, 350_000),
        "scope2_multiplier": (0.35, 0.95),
        "scope3_multiplier": (2.00, 6.00),
        "missing_scope3_rate": 0.14,
        "grid_pass_through_factor": 0.42,
        "supply_chain_factor": 0.14,
        "ebitda_multiple": 10.0,
        "market_cap_sensitivity": 1.10,
    },
    "Automobiles": {
        "scope1_base": (120_000, 360_000),
        "scope2_multiplier": (0.40, 0.95),
        "scope3_multiplier": (14.00, 34.00),
        "missing_scope3_rate": 0.10,
        "grid_pass_through_factor": 0.38,
        "supply_chain_factor": 0.24,
        "ebitda_multiple": 8.5,
        "market_cap_sensitivity": 1.25,
    },
    "Information Technology": {
        "scope1_base": (4_000, 18_000),
        "scope2_multiplier": (2.50, 6.00),
        "scope3_multiplier": (8.00, 16.00),
        "missing_scope3_rate": 0.18,
        "grid_pass_through_factor": 0.55,
        "supply_chain_factor": 0.16,
        "ebitda_multiple": 17.0,
        "market_cap_sensitivity": 0.85,
    },
    "Financial Services": {
        "scope1_base": (3_000, 10_000),
        "scope2_multiplier": (2.00, 5.00),
        "scope3_multiplier": (12.00, 30.00),
        "missing_scope3_rate": 0.25,
        "grid_pass_through_factor": 0.32,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 13.0,
        "market_cap_sensitivity": 0.90,
    },
    "Consumer Staples": {
        "scope1_base": (20_000, 90_000),
        "scope2_multiplier": (0.80, 2.10),
        "scope3_multiplier": (7.00, 18.00),
        "missing_scope3_rate": 0.15,
        "grid_pass_through_factor": 0.36,
        "supply_chain_factor": 0.20,
        "ebitda_multiple": 15.5,
        "market_cap_sensitivity": 0.92,
    },
    "Consumer Discretionary": {
        "scope1_base": (15_000, 80_000),
        "scope2_multiplier": (0.75, 2.00),
        "scope3_multiplier": (6.00, 18.00),
        "missing_scope3_rate": 0.16,
        "grid_pass_through_factor": 0.34,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 14.0,
        "market_cap_sensitivity": 1.00,
    },
    "Healthcare": {
        "scope1_base": (18_000, 70_000),
        "scope2_multiplier": (0.90, 2.50),
        "scope3_multiplier": (3.00, 8.00),
        "missing_scope3_rate": 0.14,
        "grid_pass_through_factor": 0.33,
        "supply_chain_factor": 0.14,
        "ebitda_multiple": 14.5,
        "market_cap_sensitivity": 0.88,
    },
    "Telecom": {
        "scope1_base": (10_000, 50_000),
        "scope2_multiplier": (2.20, 5.20),
        "scope3_multiplier": (3.00, 8.00),
        "missing_scope3_rate": 0.10,
        "grid_pass_through_factor": 0.58,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 10.5,
        "market_cap_sensitivity": 0.95,
    },
    "Real Estate": {
        "scope1_base": (25_000, 95_000),
        "scope2_multiplier": (1.00, 2.60),
        "scope3_multiplier": (1.20, 3.50),
        "missing_scope3_rate": 0.20,
        "grid_pass_through_factor": 0.45,
        "supply_chain_factor": 0.10,
        "ebitda_multiple": 11.0,
        "market_cap_sensitivity": 1.08,
    },
    "Transportation": {
        "scope1_base": (150_000, 420_000),
        "scope2_multiplier": (0.40, 1.10),
        "scope3_multiplier": (2.00, 5.00),
        "missing_scope3_rate": 0.12,
        "grid_pass_through_factor": 0.40,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 9.0,
        "market_cap_sensitivity": 1.18,
    },
    "Communication Services": {
        "scope1_base": (5_000, 22_000),
        "scope2_multiplier": (1.20, 3.20),
        "scope3_multiplier": (2.50, 6.50),
        "missing_scope3_rate": 0.18,
        "grid_pass_through_factor": 0.35,
        "supply_chain_factor": 0.16,
        "ebitda_multiple": 13.5,
        "market_cap_sensitivity": 0.96,
    },
}

SECTOR_SCOPE3_MULTIPLIERS = {
    sector: round(
        (
            assumptions["scope3_multiplier"][0]
            + assumptions["scope3_multiplier"][1]
        )
        / 2,
        2,
    )
    for sector, assumptions in SECTOR_MODEL_ASSUMPTIONS.items()
}
