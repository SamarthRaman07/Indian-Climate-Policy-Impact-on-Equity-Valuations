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
SEED_VERSION = 2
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
POLICY_DESCRIPTIONS = {
    "PAT Scheme Cycle VII": {
        "brief": "Extends India's energy-efficiency trading mechanism for large industrial and power-sector installations.",
        "impact": "Raises direct compliance pressure on Scope 1-heavy cement, steel, refinery, and utility assets, pushing up decarbonization capex and operating costs.",
    },
    "Carbon Credit Trading Scheme 2023": {
        "brief": "India's emerging market-based carbon framework that prices emissions across covered sectors.",
        "impact": "Creates a broad carbon-cost headwind for high emitters while rewarding firms that reduce emissions intensity faster than peers.",
    },
    "EU CBAM Exposure Buffer": {
        "brief": "A proxy for export-exposed Indian manufacturers facing carbon border costs in overseas markets.",
        "impact": "Hits materials and industrial exporters through higher embedded-carbon costs and weaker export competitiveness.",
    },
    "Methane Abatement and Flaring Guidelines": {
        "brief": "Tightens methane, leak, and flaring control requirements for upstream and refining-linked energy companies.",
        "impact": "Adds operational compliance costs but also improves efficiency for firms that invest early in abatement systems.",
    },
    "BRSR Core and Climate Assurance Mandate": {
        "brief": "Pushes listed companies toward more audited and decision-useful sustainability disclosures.",
        "impact": "Increases reporting and assurance costs, while improving transparency and reducing valuation uncertainty for better-prepared issuers.",
    },
    "Extended Producer Responsibility Tightening": {
        "brief": "Strengthens producer accountability for lifecycle waste, packaging, and downstream product footprints.",
        "impact": "Primarily pressures Scope 3-heavy consumer and healthcare names through packaging redesign, recycling, and procurement changes.",
    },
    "Renewable Purchase Obligation Trajectory": {
        "brief": "Extends renewable sourcing requirements for utilities and large power consumers.",
        "impact": "Supports renewable developers and lowers long-run electricity-related emissions, but can raise near-term procurement obligations for laggards.",
    },
    "Green Open Access Rules": {
        "brief": "Improves the ability of large users to procure renewable power directly.",
        "impact": "Benefits electricity-intensive corporates by improving access to cheaper cleaner power and lowering Scope 2 exposure over time.",
    },
    "National Green Hydrogen Mission": {
        "brief": "Supports domestic production and adoption of green hydrogen across hard-to-abate sectors.",
        "impact": "Creates medium-term upside for energy, industrial, and materials names positioned for hydrogen-linked capex and offtake.",
    },
    "ACC Battery PLI Scheme": {
        "brief": "Production-linked support for advanced chemistry cell manufacturing in India.",
        "impact": "Favors auto, utility, and industrial companies building battery supply chains and can lower future electrification costs.",
    },
    "FAME-II and EV Bus Support": {
        "brief": "Supports electric mobility adoption through subsidies and transport electrification incentives.",
        "impact": "Benefits vehicle OEMs and transport enablers exposed to EV adoption, particularly via Scope 3 demand-side transition tailwinds.",
    },
    "Biofuel Blending Acceleration": {
        "brief": "Accelerates blending targets for cleaner fuels across transport and energy use cases.",
        "impact": "Supports transition-ready energy and transport players while forcing fossil-heavy value chains to adjust sourcing and logistics.",
    },
    "Renewable Energy Storage Obligation": {
        "brief": "Adds storage-linked compliance requirements alongside renewable procurement.",
        "impact": "Supports utilities and industrial suppliers investing in grid flexibility while increasing capex needs for slower adopters.",
    },
    "Offshore Wind VGF Scheme": {
        "brief": "Viability-gap support intended to crowd in offshore wind capacity development.",
        "impact": "Creates targeted upside for utilities, EPC players, and capital goods firms exposed to offshore build-out.",
    },
    "National Solar Rooftop Programme": {
        "brief": "Expands distributed solar adoption through rooftop incentives and ecosystem support.",
        "impact": "Reduces long-run Scope 2 exposure for commercial users and benefits firms positioned in distributed energy supply chains.",
    },
    "Green Steel Public Procurement Pilot": {
        "brief": "Uses government procurement demand to improve the economics of low-carbon steel production.",
        "impact": "Supports early green-steel producers and industrial suppliers that can decarbonize blast-furnace and process emissions faster.",
    },
    "Green Credit Programme": {
        "brief": "Creates incentive mechanisms for measurable environmental actions beyond pure carbon compliance.",
        "impact": "Offers modest support to corporates able to monetize verifiable environmental projects, especially those with strong transition plans.",
    },
    "Sustainable Aviation Fuel Roadmap": {
        "brief": "Pushes transport and fuel suppliers toward cleaner aviation fuel supply chains.",
        "impact": "Adds compliance pressure to aviation-linked operators and fuel suppliers while supporting firms positioned for SAF production and blending.",
    },
    "Green Ammonia Incentive Scheme": {
        "brief": "Promotes green ammonia production for industrial and export-linked use cases.",
        "impact": "Supports energy and materials companies that can pivot to lower-carbon feedstocks and capture emerging clean-export demand.",
    },
    "RBI Green Deposits and Climate Lending Push": {
        "brief": "Encourages banks and lenders to mobilize capital toward greener assets and projects.",
        "impact": "Supports financing flows into utilities, energy transition, and real assets while gradually penalizing dirtier balance-sheet exposures.",
    },
}

SECTOR_MODEL_ASSUMPTIONS = {
    "Energy": {
        "scope1_base": (700_000, 1_800_000),
        "scope2_multiplier": (0.08, 0.22),
        "scope3_multiplier": (2.5, 6.5),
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
        "scope3_multiplier": (8.00, 18.00),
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
