from __future__ import annotations

import argparse
import hashlib
import math
import random
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List

from climate_tracker.config import (
    DB_PATH,
    DEFAULT_EMISSIONS_YEAR,
    SECTOR_MODEL_ASSUMPTIONS,
    SEED_VERSION,
)

try:
    import yfinance as yf
except Exception:  # pragma: no cover - safe fallback when yfinance is unavailable
    yf = None


COMPANY_UNIVERSE = [
    {"Ticker": "RELIANCE.NS", "Company_Name": "Reliance Industries", "Sector": "Energy"},
    {"Ticker": "TCS.NS", "Company_Name": "Tata Consultancy Services", "Sector": "Information Technology"},
    {"Ticker": "HDFCBANK.NS", "Company_Name": "HDFC Bank", "Sector": "Financial Services"},
    {"Ticker": "BHARTIARTL.NS", "Company_Name": "Bharti Airtel", "Sector": "Telecom"},
    {"Ticker": "ICICIBANK.NS", "Company_Name": "ICICI Bank", "Sector": "Financial Services"},
    {"Ticker": "INFY.NS", "Company_Name": "Infosys", "Sector": "Information Technology"},
    {"Ticker": "HINDUNILVR.NS", "Company_Name": "Hindustan Unilever", "Sector": "Consumer Staples"},
    {"Ticker": "SBIN.NS", "Company_Name": "State Bank of India", "Sector": "Financial Services"},
    {"Ticker": "LT.NS", "Company_Name": "Larsen & Toubro", "Sector": "Industrials"},
    {"Ticker": "ITC.NS", "Company_Name": "ITC", "Sector": "Consumer Staples"},
    {"Ticker": "AXISBANK.NS", "Company_Name": "Axis Bank", "Sector": "Financial Services"},
    {"Ticker": "KOTAKBANK.NS", "Company_Name": "Kotak Mahindra Bank", "Sector": "Financial Services"},
    {"Ticker": "HCLTECH.NS", "Company_Name": "HCL Technologies", "Sector": "Information Technology"},
    {"Ticker": "BAJFINANCE.NS", "Company_Name": "Bajaj Finance", "Sector": "Financial Services"},
    {"Ticker": "SUNPHARMA.NS", "Company_Name": "Sun Pharmaceutical Industries", "Sector": "Healthcare"},
    {"Ticker": "MARUTI.NS", "Company_Name": "Maruti Suzuki India", "Sector": "Automobiles"},
    {"Ticker": "M&M.NS", "Company_Name": "Mahindra & Mahindra", "Sector": "Automobiles"},
    {"Ticker": "ULTRACEMCO.NS", "Company_Name": "UltraTech Cement", "Sector": "Materials"},
    {"Ticker": "NTPC.NS", "Company_Name": "NTPC", "Sector": "Utilities"},
    {"Ticker": "TATAMOTORS.NS", "Company_Name": "Tata Motors", "Sector": "Automobiles"},
    {"Ticker": "POWERGRID.NS", "Company_Name": "Power Grid Corporation of India", "Sector": "Utilities"},
    {"Ticker": "TITAN.NS", "Company_Name": "Titan Company", "Sector": "Consumer Discretionary"},
    {"Ticker": "BAJAJFINSV.NS", "Company_Name": "Bajaj Finserv", "Sector": "Financial Services"},
    {"Ticker": "ASIANPAINT.NS", "Company_Name": "Asian Paints", "Sector": "Materials"},
    {"Ticker": "NESTLEIND.NS", "Company_Name": "Nestle India", "Sector": "Consumer Staples"},
    {"Ticker": "ADANIPORTS.NS", "Company_Name": "Adani Ports and SEZ", "Sector": "Industrials"},
    {"Ticker": "ONGC.NS", "Company_Name": "Oil and Natural Gas Corporation", "Sector": "Energy"},
    {"Ticker": "COALINDIA.NS", "Company_Name": "Coal India", "Sector": "Energy"},
    {"Ticker": "TATASTEEL.NS", "Company_Name": "Tata Steel", "Sector": "Materials"},
    {"Ticker": "JSWSTEEL.NS", "Company_Name": "JSW Steel", "Sector": "Materials"},
    {"Ticker": "HINDALCO.NS", "Company_Name": "Hindalco Industries", "Sector": "Materials"},
    {"Ticker": "GRASIM.NS", "Company_Name": "Grasim Industries", "Sector": "Materials"},
    {"Ticker": "WIPRO.NS", "Company_Name": "Wipro", "Sector": "Information Technology"},
    {"Ticker": "TECHM.NS", "Company_Name": "Tech Mahindra", "Sector": "Information Technology"},
    {"Ticker": "ADANIENT.NS", "Company_Name": "Adani Enterprises", "Sector": "Industrials"},
    {"Ticker": "BAJAJ-AUTO.NS", "Company_Name": "Bajaj Auto", "Sector": "Automobiles"},
    {"Ticker": "CIPLA.NS", "Company_Name": "Cipla", "Sector": "Healthcare"},
    {"Ticker": "DRREDDY.NS", "Company_Name": "Dr Reddy's Laboratories", "Sector": "Healthcare"},
    {"Ticker": "APOLLOHOSP.NS", "Company_Name": "Apollo Hospitals Enterprise", "Sector": "Healthcare"},
    {"Ticker": "EICHERMOT.NS", "Company_Name": "Eicher Motors", "Sector": "Automobiles"},
    {"Ticker": "INDUSINDBK.NS", "Company_Name": "IndusInd Bank", "Sector": "Financial Services"},
    {"Ticker": "TATACONSUM.NS", "Company_Name": "Tata Consumer Products", "Sector": "Consumer Staples"},
    {"Ticker": "BRITANNIA.NS", "Company_Name": "Britannia Industries", "Sector": "Consumer Staples"},
    {"Ticker": "DIVISLAB.NS", "Company_Name": "Divi's Laboratories", "Sector": "Healthcare"},
    {"Ticker": "HDFCLIFE.NS", "Company_Name": "HDFC Life Insurance", "Sector": "Financial Services"},
    {"Ticker": "SBILIFE.NS", "Company_Name": "SBI Life Insurance", "Sector": "Financial Services"},
    {"Ticker": "BPCL.NS", "Company_Name": "Bharat Petroleum Corporation", "Sector": "Energy"},
    {"Ticker": "IOC.NS", "Company_Name": "Indian Oil Corporation", "Sector": "Energy"},
    {"Ticker": "GAIL.NS", "Company_Name": "GAIL India", "Sector": "Energy"},
    {"Ticker": "TATAPOWER.NS", "Company_Name": "Tata Power Company", "Sector": "Utilities"},
    {"Ticker": "ADANIGREEN.NS", "Company_Name": "Adani Green Energy", "Sector": "Utilities"},
    {"Ticker": "JSWENERGY.NS", "Company_Name": "JSW Energy", "Sector": "Utilities"},
    {"Ticker": "SIEMENS.NS", "Company_Name": "Siemens India", "Sector": "Industrials"},
    {"Ticker": "ABB.NS", "Company_Name": "ABB India", "Sector": "Industrials"},
    {"Ticker": "HAL.NS", "Company_Name": "Hindustan Aeronautics", "Sector": "Industrials"},
    {"Ticker": "BEL.NS", "Company_Name": "Bharat Electronics", "Sector": "Industrials"},
    {"Ticker": "SHREECEM.NS", "Company_Name": "Shree Cement", "Sector": "Materials"},
    {"Ticker": "AMBUJACEM.NS", "Company_Name": "Ambuja Cements", "Sector": "Materials"},
    {"Ticker": "VEDL.NS", "Company_Name": "Vedanta", "Sector": "Materials"},
    {"Ticker": "SAIL.NS", "Company_Name": "Steel Authority of India", "Sector": "Materials"},
    {"Ticker": "PFC.NS", "Company_Name": "Power Finance Corporation", "Sector": "Financial Services"},
    {"Ticker": "RECLTD.NS", "Company_Name": "REC", "Sector": "Financial Services"},
    {"Ticker": "BANKBARODA.NS", "Company_Name": "Bank of Baroda", "Sector": "Financial Services"},
    {"Ticker": "CANBK.NS", "Company_Name": "Canara Bank", "Sector": "Financial Services"},
    {"Ticker": "PNB.NS", "Company_Name": "Punjab National Bank", "Sector": "Financial Services"},
    {"Ticker": "TRENT.NS", "Company_Name": "Trent", "Sector": "Consumer Discretionary"},
    {"Ticker": "DMART.NS", "Company_Name": "Avenue Supermarts", "Sector": "Consumer Discretionary"},
    {"Ticker": "PIDILITIND.NS", "Company_Name": "Pidilite Industries", "Sector": "Materials"},
    {"Ticker": "GODREJCP.NS", "Company_Name": "Godrej Consumer Products", "Sector": "Consumer Staples"},
    {"Ticker": "DABUR.NS", "Company_Name": "Dabur India", "Sector": "Consumer Staples"},
    {"Ticker": "MARICO.NS", "Company_Name": "Marico", "Sector": "Consumer Staples"},
    {"Ticker": "COLPAL.NS", "Company_Name": "Colgate-Palmolive India", "Sector": "Consumer Staples"},
    {"Ticker": "HAVELLS.NS", "Company_Name": "Havells India", "Sector": "Industrials"},
    {"Ticker": "MOTHERSON.NS", "Company_Name": "Samvardhana Motherson International", "Sector": "Automobiles"},
    {"Ticker": "TVSMOTOR.NS", "Company_Name": "TVS Motor Company", "Sector": "Automobiles"},
    {"Ticker": "HEROMOTOCO.NS", "Company_Name": "Hero MotoCorp", "Sector": "Automobiles"},
    {"Ticker": "SRF.NS", "Company_Name": "SRF", "Sector": "Materials"},
    {"Ticker": "UPL.NS", "Company_Name": "UPL", "Sector": "Materials"},
    {"Ticker": "TATACHEM.NS", "Company_Name": "Tata Chemicals", "Sector": "Materials"},
    {"Ticker": "LODHA.NS", "Company_Name": "Macrotech Developers", "Sector": "Real Estate"},
    {"Ticker": "DLF.NS", "Company_Name": "DLF", "Sector": "Real Estate"},
    {"Ticker": "INDUSTOWER.NS", "Company_Name": "Indus Towers", "Sector": "Telecom"},
    {"Ticker": "IRCTC.NS", "Company_Name": "Indian Railway Catering and Tourism Corporation", "Sector": "Transportation"},
    {"Ticker": "INDIGO.NS", "Company_Name": "InterGlobe Aviation", "Sector": "Transportation"},
    {"Ticker": "ZOMATO.NS", "Company_Name": "Zomato", "Sector": "Consumer Discretionary"},
    {"Ticker": "NAUKRI.NS", "Company_Name": "Info Edge India", "Sector": "Communication Services"},
    {"Ticker": "JIOFIN.NS", "Company_Name": "Jio Financial Services", "Sector": "Financial Services"},
    {"Ticker": "CHOLAFIN.NS", "Company_Name": "Cholamandalam Investment and Finance", "Sector": "Financial Services"},
    {"Ticker": "ICICIPRULI.NS", "Company_Name": "ICICI Prudential Life Insurance", "Sector": "Financial Services"},
    {"Ticker": "LTIM.NS", "Company_Name": "LTIMindtree", "Sector": "Information Technology"},
    {"Ticker": "PERSISTENT.NS", "Company_Name": "Persistent Systems", "Sector": "Information Technology"},
    {"Ticker": "TORNTPHARM.NS", "Company_Name": "Torrent Pharmaceuticals", "Sector": "Healthcare"},
    {"Ticker": "BIOCON.NS", "Company_Name": "Biocon", "Sector": "Healthcare"},
    {"Ticker": "NHPC.NS", "Company_Name": "NHPC", "Sector": "Utilities"},
    {"Ticker": "BOSCHLTD.NS", "Company_Name": "Bosch", "Sector": "Automobiles"},
    {"Ticker": "PAGEIND.NS", "Company_Name": "Page Industries", "Sector": "Consumer Discretionary"},
    {"Ticker": "BERGEPAINT.NS", "Company_Name": "Berger Paints India", "Sector": "Materials"},
    {"Ticker": "MRF.NS", "Company_Name": "MRF", "Sector": "Automobiles"},
    {"Ticker": "VOLTAS.NS", "Company_Name": "Voltas", "Sector": "Consumer Discretionary"},
    {"Ticker": "ACC.NS", "Company_Name": "ACC", "Sector": "Materials"},
]

POLICY_LIBRARY = [
    {
        "Policy_ID": 1,
        "Name": "PAT Scheme Cycle VII",
        "Year": 2024,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 420,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Materials,Energy,Utilities,Industrials",
        "Applicability_Factor": 0.95,
    },
    {
        "Policy_ID": 2,
        "Name": "Carbon Credit Trading Scheme 2023",
        "Year": 2023,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 650,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "All",
        "Affected_Sectors": "Materials,Energy,Utilities,Industrials,Automobiles",
        "Applicability_Factor": 0.80,
    },
    {
        "Policy_ID": 3,
        "Name": "EU CBAM Exposure Buffer",
        "Year": 2026,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 900,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Materials,Industrials,Energy",
        "Applicability_Factor": 0.65,
    },
    {
        "Policy_ID": 4,
        "Name": "Methane Abatement and Flaring Guidelines",
        "Year": 2025,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 520,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Energy",
        "Applicability_Factor": 0.85,
    },
    {
        "Policy_ID": 5,
        "Name": "BRSR Core and Climate Assurance Mandate",
        "Year": 2024,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 120,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "All",
        "Affected_Sectors": "All",
        "Applicability_Factor": 0.25,
    },
    {
        "Policy_ID": 6,
        "Name": "Extended Producer Responsibility Tightening",
        "Year": 2024,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 180,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "Scope 3",
        "Affected_Sectors": (
            "Consumer Staples,Consumer Discretionary,Materials,Healthcare"
        ),
        "Applicability_Factor": 0.45,
    },
    {
        "Policy_ID": 7,
        "Name": "Renewable Purchase Obligation Trajectory",
        "Year": 2024,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 26_000,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": (
            "Utilities,Energy,Industrials,Information Technology,Telecom,Real Estate"
        ),
        "Applicability_Factor": 0.55,
    },
    {
        "Policy_ID": 8,
        "Name": "Green Open Access Rules",
        "Year": 2022,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 18_000,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": "All",
        "Applicability_Factor": 0.35,
    },
    {
        "Policy_ID": 9,
        "Name": "National Green Hydrogen Mission",
        "Year": 2023,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 19_744,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Energy,Materials,Industrials,Utilities",
        "Applicability_Factor": 0.65,
    },
    {
        "Policy_ID": 10,
        "Name": "ACC Battery PLI Scheme",
        "Year": 2021,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 18_100,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": "Automobiles,Industrials,Utilities",
        "Applicability_Factor": 0.60,
    },
    {
        "Policy_ID": 11,
        "Name": "FAME-II and EV Bus Support",
        "Year": 2019,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 10_000,
        "Target_Scope": "Scope 3",
        "Affected_Sectors": "Automobiles,Transportation",
        "Applicability_Factor": 0.60,
    },
    {
        "Policy_ID": 12,
        "Name": "Biofuel Blending Acceleration",
        "Year": 2023,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 9_500,
        "Target_Scope": "Scope 3",
        "Affected_Sectors": "Energy,Automobiles,Transportation",
        "Applicability_Factor": 0.40,
    },
    {
        "Policy_ID": 13,
        "Name": "Renewable Energy Storage Obligation",
        "Year": 2024,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 22_000,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": "Utilities,Industrials,Automobiles",
        "Applicability_Factor": 0.55,
    },
    {
        "Policy_ID": 14,
        "Name": "Offshore Wind VGF Scheme",
        "Year": 2024,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 7_453,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": "Utilities,Energy,Industrials",
        "Applicability_Factor": 0.45,
    },
    {
        "Policy_ID": 15,
        "Name": "National Solar Rooftop Programme",
        "Year": 2024,
        "Category": "Transition",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 11_800,
        "Target_Scope": "Scope 2",
        "Affected_Sectors": (
            "Consumer Staples,Information Technology,Financial Services,Real Estate,"
            "Industrials"
        ),
        "Applicability_Factor": 0.35,
    },
    {
        "Policy_ID": 16,
        "Name": "Green Steel Public Procurement Pilot",
        "Year": 2025,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 7_500,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Materials,Industrials",
        "Applicability_Factor": 0.50,
    },
    {
        "Policy_ID": 17,
        "Name": "Green Credit Programme",
        "Year": 2023,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 6_500,
        "Target_Scope": "All",
        "Affected_Sectors": "All",
        "Applicability_Factor": 0.30,
    },
    {
        "Policy_ID": 18,
        "Name": "Sustainable Aviation Fuel Roadmap",
        "Year": 2025,
        "Category": "Regulatory",
        "Carbon_Tax_INR_Per_Ton": 300,
        "Green_Subsidy_INR_Cr": 0,
        "Target_Scope": "All",
        "Affected_Sectors": "Transportation,Energy",
        "Applicability_Factor": 0.50,
    },
    {
        "Policy_ID": 19,
        "Name": "Green Ammonia Incentive Scheme",
        "Year": 2024,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 8_500,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Energy,Materials",
        "Applicability_Factor": 0.45,
    },
    {
        "Policy_ID": 20,
        "Name": "RBI Green Deposits and Climate Lending Push",
        "Year": 2023,
        "Category": "Financial",
        "Carbon_Tax_INR_Per_Ton": 0,
        "Green_Subsidy_INR_Cr": 4_500,
        "Target_Scope": "All",
        "Affected_Sectors": "Financial Services,Utilities,Energy,Real Estate",
        "Applicability_Factor": 0.30,
    },
]

COMPANY_EMISSIONS_OVERRIDES = {
    "RELIANCE.NS": {
        "scope1_range": (3_000_000, 4_500_000),
        "scope2_range": (700_000, 1_250_000),
        "scope3_range": (28_000_000, 42_000_000),
        "missing_scope3_rate": 0.0,
    },
    "ONGC.NS": {
        "scope1_range": (2_500_000, 3_800_000),
        "scope2_range": (220_000, 520_000),
        "scope3_range": (11_000_000, 20_000_000),
        "missing_scope3_rate": 0.0,
    },
    "COALINDIA.NS": {
        "scope1_range": (3_200_000, 4_800_000),
        "scope2_range": (150_000, 380_000),
        "scope3_range": (8_000_000, 15_000_000),
        "missing_scope3_rate": 0.0,
    },
    "IOC.NS": {
        "scope1_range": (1_900_000, 2_900_000),
        "scope2_range": (180_000, 420_000),
        "scope3_range": (9_000_000, 16_000_000),
        "missing_scope3_rate": 0.0,
    },
    "BPCL.NS": {
        "scope1_range": (1_200_000, 2_100_000),
        "scope2_range": (140_000, 320_000),
        "scope3_range": (6_000_000, 11_000_000),
        "missing_scope3_rate": 0.0,
    },
    "GAIL.NS": {
        "scope1_range": (850_000, 1_600_000),
        "scope2_range": (90_000, 260_000),
        "scope3_range": (4_500_000, 9_000_000),
        "missing_scope3_rate": 0.0,
    },
    "MARUTI.NS": {
        "scope1_range": (350_000, 650_000),
        "scope2_range": (260_000, 520_000),
        "scope3_range": (12_000_000, 24_000_000),
        "missing_scope3_rate": 0.0,
    },
    "TATAMOTORS.NS": {
        "scope1_range": (450_000, 850_000),
        "scope2_range": (260_000, 620_000),
        "scope3_range": (8_000_000, 18_000_000),
        "missing_scope3_rate": 0.0,
    },
    "M&M.NS": {
        "scope1_range": (280_000, 560_000),
        "scope2_range": (200_000, 420_000),
        "scope3_range": (6_000_000, 13_000_000),
        "missing_scope3_rate": 0.0,
    },
    "EICHERMOT.NS": {
        "scope1_range": (160_000, 320_000),
        "scope2_range": (140_000, 320_000),
        "scope3_range": (4_000_000, 9_000_000),
        "missing_scope3_rate": 0.0,
    },
    "BAJAJ-AUTO.NS": {
        "scope1_range": (180_000, 360_000),
        "scope2_range": (130_000, 300_000),
        "scope3_range": (4_500_000, 10_000_000),
        "missing_scope3_rate": 0.0,
    },
    "HEROMOTOCO.NS": {
        "scope1_range": (170_000, 300_000),
        "scope2_range": (120_000, 260_000),
        "scope3_range": (4_000_000, 8_500_000),
        "missing_scope3_rate": 0.0,
    },
    "MOTHERSON.NS": {
        "scope1_range": (250_000, 480_000),
        "scope2_range": (180_000, 420_000),
        "scope3_range": (5_000_000, 10_500_000),
        "missing_scope3_rate": 0.0,
    },
    "MRF.NS": {
        "scope1_range": (130_000, 260_000),
        "scope2_range": (90_000, 180_000),
        "scope3_range": (2_500_000, 6_000_000),
        "missing_scope3_rate": 0.0,
    },
}


def _stable_seed(*parts: object) -> int:
    """Create a stable integer seed for deterministic mock data generation."""
    joined = "|".join(str(part) for part in parts)
    return int(hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16], 16)


def _fallback_market_cap_cr(rank: int, sector: str) -> float:
    """Generate a realistic fallback market cap curve for Indian large caps."""
    sector_premiums = {
        "Financial Services": 1.08,
        "Information Technology": 1.06,
        "Energy": 1.08,
        "Utilities": 1.02,
        "Consumer Staples": 1.01,
        "Materials": 0.98,
        "Industrials": 1.00,
        "Automobiles": 1.00,
    }
    base_market_cap = 2_200_000 * (0.968 ** (rank - 1))
    adjusted_market_cap = base_market_cap * sector_premiums.get(sector, 1.0)
    return round(max(45_000, adjusted_market_cap), 2)


def _fetch_market_cap_cr(ticker: str, fallback_market_cap_cr: float) -> float:
    """Fetch live market cap via yfinance and fall back when offline or rate-limited."""
    if yf is None:
        return fallback_market_cap_cr

    try:
        instrument = yf.Ticker(ticker)
        market_cap = None

        try:
            fast_info = getattr(instrument, "fast_info", {}) or {}
            market_cap = fast_info.get("market_cap")
        except Exception:
            market_cap = None

        if market_cap in (None, 0):
            try:
                instrument_info = instrument.info or {}
            except Exception:
                instrument_info = {}
            market_cap = instrument_info.get("marketCap")

        if market_cap not in (None, 0):
            return round(float(market_cap) / 10_000_000, 2)
    except Exception:
        return fallback_market_cap_cr

    return fallback_market_cap_cr


def build_company_records() -> List[Dict[str, Any]]:
    """Build the company master table with live-or-fallback market caps."""
    company_records: List[Dict[str, Any]] = []

    for rank, company in enumerate(COMPANY_UNIVERSE, start=1):
        fallback_market_cap_cr = _fallback_market_cap_cr(rank, company["Sector"])
        company_records.append(
            {
                "Ticker": company["Ticker"],
                "Company_Name": company["Company_Name"],
                "Sector": company["Sector"],
                "Market_Cap": _fetch_market_cap_cr(
                    company["Ticker"],
                    fallback_market_cap_cr,
                ),
            }
        )

    return company_records


def _generate_latest_emissions(company: Dict[str, Any]) -> Dict[str, float | None]:
    """Generate a sector-sensitive emissions profile for the latest year."""
    profile = SECTOR_MODEL_ASSUMPTIONS[company["Sector"]]
    rng = random.Random(_stable_seed(company["Ticker"], company["Sector"]))
    override = COMPANY_EMISSIONS_OVERRIDES.get(company["Ticker"])
    if override is not None:
        scope1 = rng.uniform(*override["scope1_range"])
        scope2 = rng.uniform(*override["scope2_range"])
        scope3 = rng.uniform(*override["scope3_range"])
        missing_scope3_rate = float(override.get("missing_scope3_rate", 0.0))
    else:
        size_scale = math.sqrt(max(float(company["Market_Cap"]), 50_000) / 50_000)
        scope1 = (
            rng.uniform(*profile["scope1_base"]) * size_scale * rng.uniform(0.88, 1.18)
        )
        scope2 = scope1 * rng.uniform(*profile["scope2_multiplier"])
        scope3 = (scope1 + scope2) * rng.uniform(*profile["scope3_multiplier"])
        missing_scope3_rate = float(profile["missing_scope3_rate"])

    if rng.random() < missing_scope3_rate:
        scope3_value: float | None = None
    else:
        scope3_value = round(scope3, 2)

    return {
        "Scope_1_MTCO2e": round(scope1, 2),
        "Scope_2_MTCO2e": round(scope2, 2),
        "Scope_3_MTCO2e": scope3_value,
    }


def build_emissions_records(
    company_records: Iterable[Dict[str, Any]],
    start_year: int = DEFAULT_EMISSIONS_YEAR - 2,
    end_year: int = DEFAULT_EMISSIONS_YEAR,
) -> List[Dict[str, Any]]:
    """Generate a multi-year BRSR-style proxy emissions dataset."""
    emissions_records: List[Dict[str, Any]] = []

    for company in company_records:
        latest_emissions = _generate_latest_emissions(company)
        rng = random.Random(_stable_seed(company["Ticker"], "year-trend"))

        scope1_reductions = [rng.uniform(0.005, 0.045), rng.uniform(0.005, 0.040)]
        scope2_reductions = [rng.uniform(0.015, 0.080), rng.uniform(0.010, 0.060)]
        scope3_reductions = [rng.uniform(-0.005, 0.030), rng.uniform(-0.010, 0.025)]

        year_multipliers = {
            end_year: 1.0,
            end_year - 1: (
                (1 + scope1_reductions[0]),
                (1 + scope2_reductions[0]),
                (1 + scope3_reductions[0]),
            ),
            end_year - 2: (
                (1 + scope1_reductions[0]) * (1 + scope1_reductions[1]),
                (1 + scope2_reductions[0]) * (1 + scope2_reductions[1]),
                (1 + scope3_reductions[0]) * (1 + scope3_reductions[1]),
            ),
        }

        for year in range(start_year, end_year + 1):
            multiplier_tuple = year_multipliers[year]
            if isinstance(multiplier_tuple, float):
                multiplier_tuple = (multiplier_tuple, multiplier_tuple, multiplier_tuple)

            scope3_latest = latest_emissions["Scope_3_MTCO2e"]
            scope3_value = (
                None
                if scope3_latest is None
                else round(float(scope3_latest) * multiplier_tuple[2], 2)
            )

            emissions_records.append(
                {
                    "Ticker": company["Ticker"],
                    "Year": year,
                    "Scope_1_MTCO2e": round(
                        float(latest_emissions["Scope_1_MTCO2e"]) * multiplier_tuple[0],
                        2,
                    ),
                    "Scope_2_MTCO2e": round(
                        float(latest_emissions["Scope_2_MTCO2e"]) * multiplier_tuple[1],
                        2,
                    ),
                    "Scope_3_MTCO2e": scope3_value,
                }
            )

    return emissions_records


def _create_schema(connection: sqlite3.Connection, force_reset: bool) -> None:
    """Create the seed database schema, optionally dropping prior tables."""
    if force_reset:
        connection.executescript(
            """
            DROP TABLE IF EXISTS Emissions_Data;
            DROP TABLE IF EXISTS Policies;
            DROP TABLE IF EXISTS Companies;
            DROP TABLE IF EXISTS Metadata;
            """
        )

    connection.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS Companies (
            Ticker TEXT PRIMARY KEY,
            Company_Name TEXT NOT NULL,
            Sector TEXT NOT NULL,
            Market_Cap REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Emissions_Data (
            Ticker TEXT NOT NULL,
            Year INTEGER NOT NULL,
            Scope_1_MTCO2e REAL NOT NULL,
            Scope_2_MTCO2e REAL NOT NULL,
            Scope_3_MTCO2e REAL,
            PRIMARY KEY (Ticker, Year),
            FOREIGN KEY (Ticker) REFERENCES Companies (Ticker)
        );

        CREATE TABLE IF NOT EXISTS Policies (
            Policy_ID INTEGER PRIMARY KEY,
            Name TEXT NOT NULL UNIQUE,
            Year INTEGER NOT NULL,
            Category TEXT NOT NULL
                CHECK (Category IN ('Regulatory', 'Transition', 'Financial')),
            Carbon_Tax_INR_Per_Ton REAL NOT NULL DEFAULT 0,
            Green_Subsidy_INR_Cr REAL NOT NULL DEFAULT 0,
            Target_Scope TEXT NOT NULL
                CHECK (Target_Scope IN ('Scope 1', 'Scope 2', 'Scope 3', 'All')),
            Affected_Sectors TEXT NOT NULL,
            Applicability_Factor REAL NOT NULL DEFAULT 1.0
        );

        CREATE TABLE IF NOT EXISTS Metadata (
            Key TEXT PRIMARY KEY,
            Value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_company_sector ON Companies (Sector);
        CREATE INDEX IF NOT EXISTS idx_emissions_year ON Emissions_Data (Year);
        CREATE INDEX IF NOT EXISTS idx_policy_category ON Policies (Category);
        """
    )


def _upsert_records(
    connection: sqlite3.Connection,
    table: str,
    rows: Iterable[Dict[str, Any]],
    columns: List[str],
) -> None:
    """Generic helper for idempotent inserts."""
    placeholders = ", ".join(f":{column}" for column in columns)
    column_list = ", ".join(columns)
    if table == "Emissions_Data":
        conflict_target = "(Ticker, Year)"
        excluded_keys = {"Ticker", "Year"}
    elif table == "Companies":
        conflict_target = "(Ticker)"
        excluded_keys = {"Ticker"}
    else:
        conflict_target = "(Policy_ID)"
        excluded_keys = {"Policy_ID"}

    update_set = ", ".join(
        f"{column} = excluded.{column}"
        for column in columns
        if column not in excluded_keys
    )

    connection.executemany(
        f"""
        INSERT INTO {table} ({column_list})
        VALUES ({placeholders})
        ON CONFLICT{conflict_target} DO UPDATE SET
            {update_set}
        """,
        list(rows),
    )


def seed_database(
    db_path: str | Path = DB_PATH,
    force_reset: bool = False,
) -> Dict[str, int]:
    """Create and seed the SQLite database with 100 companies and 20 policies."""
    resolved_db_path = Path(db_path)
    resolved_db_path.parent.mkdir(parents=True, exist_ok=True)

    company_records = build_company_records()
    emissions_records = build_emissions_records(company_records)

    with sqlite3.connect(resolved_db_path) as connection:
        _create_schema(connection, force_reset=force_reset)

        _upsert_records(
            connection=connection,
            table="Companies",
            rows=company_records,
            columns=["Ticker", "Company_Name", "Sector", "Market_Cap"],
        )
        _upsert_records(
            connection=connection,
            table="Emissions_Data",
            rows=emissions_records,
            columns=[
                "Ticker",
                "Year",
                "Scope_1_MTCO2e",
                "Scope_2_MTCO2e",
                "Scope_3_MTCO2e",
            ],
        )
        _upsert_records(
            connection=connection,
            table="Policies",
            rows=POLICY_LIBRARY,
            columns=[
                "Policy_ID",
                "Name",
                "Year",
                "Category",
                "Carbon_Tax_INR_Per_Ton",
                "Green_Subsidy_INR_Cr",
                "Target_Scope",
                "Affected_Sectors",
                "Applicability_Factor",
            ],
        )
        connection.execute(
            """
            INSERT INTO Metadata (Key, Value)
            VALUES ('seed_version', ?)
            ON CONFLICT(Key) DO UPDATE SET Value = excluded.Value
            """,
            (str(SEED_VERSION),),
        )
        connection.commit()

    return {
        "companies": len(company_records),
        "emissions_rows": len(emissions_records),
        "policies": len(POLICY_LIBRARY),
        "db_path": str(resolved_db_path),
    }


def main() -> None:
    """CLI entrypoint for database seeding."""
    parser = argparse.ArgumentParser(
        description="Seed the Indian Climate Policy Tracker SQLite database."
    )
    parser.add_argument(
        "--db-path",
        default=str(DB_PATH),
        help="Path to the SQLite database file.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Drop and recreate tables before seeding.",
    )
    args = parser.parse_args()

    summary = seed_database(db_path=args.db_path, force_reset=args.force)
    print(
        "Seeded database:",
        f'{summary["companies"]} companies,',
        f'{summary["emissions_rows"]} emissions rows,',
        f'{summary["policies"]} policies,',
        f'path={summary["db_path"]}',
    )


if __name__ == "__main__":
    main()
