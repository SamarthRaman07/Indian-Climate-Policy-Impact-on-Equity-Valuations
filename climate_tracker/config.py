from __future__ import annotations

from pathlib import Path

APP_TITLE = "Indian Climate Policy Impact on Equity Valuations"
APP_SUBTITLE = (
    "Official-source climate disclosures, policy tracking, and scenario-based "
    "valuation stress testing for Indian listed companies, with mapped operating assets."
)
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "climate_policy_tracker.db"
PRIMARY_INDIA_MAP_PATH = BASE_DIR / "data" / "india-states-ashish.geojson"
SUPPLEMENTAL_INDIA_MAP_PATH = BASE_DIR / "data" / "india-states-simplified.geojson"

CACHE_TTL_SECONDS = 3600
SEED_VERSION = 4

DEFAULT_EMISSIONS_YEAR = 2024
DEFAULT_SHADOW_CARBON_PRICE = 1_500
DEFAULT_INCLUDE_SCOPE3_MONTE_CARLO = False
PROJECTION_HORIZON_YEARS = 5
DEFAULT_MONTE_CARLO_RUNS = 400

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
    "Scope 2": "#2563eb",
    "Scope 3": "#94a3b8",
}

SECTOR_COLORS = {
    "Energy": "#7c2d12",
    "Utilities": "#0f766e",
    "Materials": "#b45309",
    "Industrials": "#475569",
    "Automobiles": "#2563eb",
    "Information Technology": "#7c3aed",
    "Financial Services": "#111827",
    "Consumer Staples": "#15803d",
    "Consumer Discretionary": "#dc2626",
    "Healthcare": "#0891b2",
    "Telecom": "#7e22ce",
    "Real Estate": "#9333ea",
    "Transportation": "#ea580c",
    "Communication Services": "#db2777",
}

POLICY_CATEGORY_ORDER = ["Regulatory", "Transition", "Financial"]

DATA_STATUS_ORDER = [
    "Verified - Full Scope 1/2/3",
    "Verified - Scope 1/2 only",
    "Verified - partial segment coverage",
    "Unavailable - verification pending",
]

INDIA_STATE_NAME_ALIASES = {
    "National Capital Territory of Delhi": "Delhi",
    "Union Territory of Puducherry": "Puducherry",
    "Orissa": "Odisha",
    "Uttaranchal": "Uttarakhand",
    "Andaman and Nicobar Islands": "Andaman and Nicobar",
}

INDIA_MAP_CREDITS = [
    {
        "Label": "India states GeoJSON with Telangana and current state naming",
        "URL": "https://github.com/ashishmadeti/india/tree/master/state",
    },
    {
        "Label": "Supplemental Ladakh geometry used to complete the map",
        "URL": "https://github.com/AbhinavSwami28/india-official-geojson",
    },
]

SECTOR_MODEL_ASSUMPTIONS = {
    "Energy": {
        "scope3_multiplier_range": (2.5, 6.0),
        "grid_pass_through_factor": 0.60,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 7.5,
        "market_cap_sensitivity": 1.35,
    },
    "Utilities": {
        "scope3_multiplier_range": (0.25, 1.20),
        "grid_pass_through_factor": 0.65,
        "supply_chain_factor": 0.08,
        "ebitda_multiple": 8.5,
        "market_cap_sensitivity": 1.20,
    },
    "Materials": {
        "scope3_multiplier_range": (0.70, 3.50),
        "grid_pass_through_factor": 0.48,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 6.5,
        "market_cap_sensitivity": 1.45,
    },
    "Industrials": {
        "scope3_multiplier_range": (1.50, 5.50),
        "grid_pass_through_factor": 0.42,
        "supply_chain_factor": 0.14,
        "ebitda_multiple": 10.0,
        "market_cap_sensitivity": 1.10,
    },
    "Automobiles": {
        "scope3_multiplier_range": (8.00, 18.00),
        "grid_pass_through_factor": 0.38,
        "supply_chain_factor": 0.24,
        "ebitda_multiple": 8.5,
        "market_cap_sensitivity": 1.25,
    },
    "Information Technology": {
        "scope3_multiplier_range": (6.00, 16.00),
        "grid_pass_through_factor": 0.55,
        "supply_chain_factor": 0.16,
        "ebitda_multiple": 17.0,
        "market_cap_sensitivity": 0.85,
    },
    "Financial Services": {
        "scope3_multiplier_range": (8.00, 24.00),
        "grid_pass_through_factor": 0.32,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 13.0,
        "market_cap_sensitivity": 0.90,
    },
    "Consumer Staples": {
        "scope3_multiplier_range": (5.00, 14.00),
        "grid_pass_through_factor": 0.36,
        "supply_chain_factor": 0.20,
        "ebitda_multiple": 15.5,
        "market_cap_sensitivity": 0.92,
    },
    "Consumer Discretionary": {
        "scope3_multiplier_range": (4.50, 15.00),
        "grid_pass_through_factor": 0.34,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 14.0,
        "market_cap_sensitivity": 1.00,
    },
    "Healthcare": {
        "scope3_multiplier_range": (2.50, 7.50),
        "grid_pass_through_factor": 0.33,
        "supply_chain_factor": 0.14,
        "ebitda_multiple": 14.5,
        "market_cap_sensitivity": 0.88,
    },
    "Telecom": {
        "scope3_multiplier_range": (2.50, 7.00),
        "grid_pass_through_factor": 0.58,
        "supply_chain_factor": 0.12,
        "ebitda_multiple": 10.5,
        "market_cap_sensitivity": 0.95,
    },
    "Real Estate": {
        "scope3_multiplier_range": (1.20, 3.50),
        "grid_pass_through_factor": 0.45,
        "supply_chain_factor": 0.10,
        "ebitda_multiple": 11.0,
        "market_cap_sensitivity": 1.08,
    },
    "Transportation": {
        "scope3_multiplier_range": (1.80, 5.00),
        "grid_pass_through_factor": 0.40,
        "supply_chain_factor": 0.18,
        "ebitda_multiple": 9.0,
        "market_cap_sensitivity": 1.18,
    },
    "Communication Services": {
        "scope3_multiplier_range": (2.50, 6.50),
        "grid_pass_through_factor": 0.35,
        "supply_chain_factor": 0.16,
        "ebitda_multiple": 13.5,
        "market_cap_sensitivity": 0.96,
    },
}

POLICY_DESCRIPTIONS = {
    "PAT Scheme": {
        "brief": "The Bureau of Energy Efficiency's Perform, Achieve and Trade mechanism sets energy-intensity targets for designated energy-intensive industrial units.",
        "impact": "The policy primarily affects Scope 1-heavy sectors through compliance capex, efficiency upgrades, and tradable energy savings certificates rather than an explicit carbon tax.",
    },
    "Carbon Credit Trading Scheme": {
        "brief": "India's carbon market framework under the Energy Conservation Act, administered through the Bureau of Energy Efficiency.",
        "impact": "The app treats this as a modeled carbon-cost signal layered on top of verified emissions to show how covered companies could react under a maturing compliance market.",
    },
    "National Green Hydrogen Mission": {
        "brief": "MNRE's mission to scale domestic green hydrogen production, usage, and export, with official outlay support for SIGHT, pilots, hubs, and R&D.",
        "impact": "The policy is modeled as transition support for hard-to-abate sectors such as energy, utilities, and materials that can absorb low-carbon feedstocks.",
    },
    "FAME II": {
        "brief": "The Ministry of Heavy Industries' demand-support scheme for electric mobility, especially public transport and commercial EV segments.",
        "impact": "The app uses the official scheme outlay as a support pool for EV-linked sectors while keeping the cost-side valuation stress separate in the shadow carbon-price engine.",
    },
    "Green Open Access Rules": {
        "brief": "The rules improve access to renewable procurement for larger electricity users.",
        "impact": "This is treated as a transition-support policy that can ease medium-term Scope 2 exposure for eligible corporates.",
    },
    "Renewable Consumption Obligations": {
        "brief": "The power-sector obligation framework that broadens renewable and storage-linked compliance expectations.",
        "impact": "The app models this as a transition requirement that raises procurement pressure for laggards and supports renewable-heavy balance sheets.",
    },
}
