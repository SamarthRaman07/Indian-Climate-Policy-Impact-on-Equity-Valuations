from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List

from climate_tracker.config import DB_PATH, DEFAULT_EMISSIONS_YEAR, SEED_VERSION

try:
    import yfinance as yf
except Exception:  # pragma: no cover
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
    {"Ticker": "DMART.NS", "Company_Name": "Avenue Supermarts", "Sector": "Consumer Staples"},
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
        "Name": "PAT Scheme",
        "Year": 2024,
        "Category": "Regulatory",
        "Modeled_Cost_Signal_INR_Per_Ton": 250,
        "Official_Subsidy_Outlay_INR_Cr": 0,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Materials,Energy,Utilities,Industrials",
        "Applicability_Factor": 0.80,
        "Official_Source_Name": "Bureau of Energy Efficiency",
        "Official_Source_URL": "https://beeindia.gov.in/en/content/perform-achieve-and-trade",
        "Summary": "Energy-efficiency trading mechanism for designated consumers.",
        "Impact_Notes": "The cost signal used in the model is an analyst scenario coefficient, not a statutory carbon tax.",
        "Is_Modeled_Signal": 1,
    },
    {
        "Policy_ID": 2,
        "Name": "Carbon Credit Trading Scheme",
        "Year": 2023,
        "Category": "Regulatory",
        "Modeled_Cost_Signal_INR_Per_Ton": 450,
        "Official_Subsidy_Outlay_INR_Cr": 0,
        "Target_Scope": "All",
        "Affected_Sectors": "Materials,Energy,Utilities,Industrials,Automobiles",
        "Applicability_Factor": 0.70,
        "Official_Source_Name": "Ministry of Power - Lok Sabha Reply on Carbon Credit Trading Scheme",
        "Official_Source_URL": "https://powermin.gov.in/sites/default/files/uploads/LS12032026_Eng_0.pdf",
        "Summary": "India's carbon market framework under the Energy Conservation Act.",
        "Impact_Notes": "The app uses a modeled carbon-cost signal because the scheme does not publish a fixed statutory INR-per-ton price.",
        "Is_Modeled_Signal": 1,
    },
    {
        "Policy_ID": 3,
        "Name": "National Green Hydrogen Mission",
        "Year": 2023,
        "Category": "Transition",
        "Modeled_Cost_Signal_INR_Per_Ton": 0,
        "Official_Subsidy_Outlay_INR_Cr": 19_744,
        "Target_Scope": "Scope 1",
        "Affected_Sectors": "Energy,Materials,Utilities,Industrials",
        "Applicability_Factor": 0.65,
        "Official_Source_Name": "Ministry of New and Renewable Energy",
        "Official_Source_URL": "https://mnre.gov.in/en/mnre/hydro/",
        "Summary": "National mission to scale green hydrogen production and use.",
        "Impact_Notes": "The support pool reflects the official mission outlay.",
        "Is_Modeled_Signal": 0,
    },
    {
        "Policy_ID": 4,
        "Name": "FAME II",
        "Year": 2019,
        "Category": "Financial",
        "Modeled_Cost_Signal_INR_Per_Ton": 0,
        "Official_Subsidy_Outlay_INR_Cr": 10_000,
        "Target_Scope": "Scope 3",
        "Affected_Sectors": "Automobiles,Transportation",
        "Applicability_Factor": 0.60,
        "Official_Source_Name": "National Automotive Board / Ministry of Heavy Industries",
        "Official_Source_URL": "https://fame2uat.heavyindustries.gov.in/",
        "Summary": "Demand-support scheme for electric vehicles and buses.",
        "Impact_Notes": "The support pool reflects the stated outlay under the scheme portal.",
        "Is_Modeled_Signal": 0,
    },
]

OFFICIAL_EMISSIONS_DISCLOSURES = [
    {
        "Source_ID": "TCS_FY24_AR",
        "Ticker": "TCS.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 21_949,
        "Scope_2_MTCO2e": 73_722,
        "Scope_3_MTCO2e": 494_721,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "TCS Annual Report 2023-24",
        "Source_URL": "https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2023-24/ar/annual-report-2023-2024.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Search-indexed annual report text shows Scope 1 21,949 tCO2e, Scope 2 73,722 tCO2e, Scope 3 494,721 tCO2e.",
    },
    {
        "Source_ID": "INFY_FY24_AR",
        "Ticker": "INFY.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 7_150,
        "Scope_2_MTCO2e": 55_881,
        "Scope_3_MTCO2e": 180_737,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Infosys Annual Report 2023-24",
        "Source_URL": "https://www.infosys.com/investors/reports-filings/annual-report/annual/documents/infosys-ar-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Annual report snippet reports the full Scope 1, 2 and 3 inventory for FY24.",
    },
    {
        "Source_ID": "WIPRO_FY24_AR",
        "Ticker": "WIPRO.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 6_515,
        "Scope_2_MTCO2e": 32_413,
        "Scope_3_MTCO2e": 172_188,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Wipro Integrated Annual Report 2023-24",
        "Source_URL": "https://www.wipro.com/content/dam/nexus/en/investor/corporate-governance/stock-exchange-filing/integrated-annual-report-for-the-financial-year-2023-24-25-jun-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Scope 3 total is derived from the report's total emissions mix and category table for FY24.",
    },
    {
        "Source_ID": "HCLTECH_FY24_ESG",
        "Ticker": "HCLTECH.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 12_508,
        "Scope_2_MTCO2e": 154_918,
        "Scope_3_MTCO2e": 247_460,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "HCLTech ESG Facts & Stats 2025",
        "Source_URL": "https://www.hcltech.com/sites/default/files/documents/resources/pdf-landing-page/files/2025/10/15/esg-facts-n-stats-final.pdf",
        "Source_Type": "Official ESG fact sheet",
        "Assurance": "Company disclosure",
        "Notes": "Fact sheet publishes FY24 and FY25 GHG totals; FY24 values used here.",
    },
    {
        "Source_ID": "TECHM_FY24_ESG",
        "Ticker": "TECHM.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 10_574,
        "Scope_2_MTCO2e": 68_088,
        "Scope_3_MTCO2e": 34_852.79,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Tech Mahindra ESG Report FY2024-25",
        "Source_URL": "https://insights.techmahindra.com/investors/esg-report-fy2024-25.pdf",
        "Source_Type": "Official ESG report",
        "Assurance": "DNV verification for FY25; FY24 values disclosed in report trend tables",
        "Notes": "FY24 Scope 1 and 2 come from the annual report trend table and FY24 Scope 3 from the ESG report time series.",
    },
    {
        "Source_ID": "TATASTEEL_FY24_SCORECARD",
        "Ticker": "TATASTEEL.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 61_000_000,
        "Scope_2_MTCO2e": 4_100_000,
        "Scope_3_MTCO2e": 27_000_000,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Tata Steel FY2024 Sustainability Performance Scorecard",
        "Source_URL": "https://www.tatasteel.com/media/releases/india/2024/tata-steel-releases-fy2024-sustainability-performance-scorecard/",
        "Source_Type": "Official sustainability release",
        "Assurance": "Company disclosure",
        "Notes": "Scope 2 recorded on a location-based basis to preserve comparability with the company scorecard.",
    },
    {
        "Source_ID": "JSWSTEEL_FY24_AR",
        "Ticker": "JSWSTEEL.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 52_106_566,
        "Scope_2_MTCO2e": 1_061_079,
        "Scope_3_MTCO2e": 6_967_897,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "JSW Steel Annual Report 2024-25",
        "Source_URL": "https://www.jsw.in/investors/steel/jsw-steel-financials-annual-reports",
        "Source_Type": "Official annual report portal",
        "Assurance": "Company disclosure",
        "Notes": "Latest annual report portal exposes FY24 trend values for Scope 1, 2 and 3.",
    },
    {
        "Source_ID": "ULTRATECH_FY24_AR",
        "Ticker": "ULTRACEMCO.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 71_237_860,
        "Scope_2_MTCO2e": 1_884_387,
        "Scope_3_MTCO2e": 8_250_585,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "UltraTech Integrated Annual Report 2023-24",
        "Source_URL": "https://www.ultratechcement.com/images/pdf/annual-report/Integrated-Annual-Report-2023-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Integrated report discloses the full FY24 inventory across Scopes 1, 2 and 3.",
    },
    {
        "Source_ID": "NTPC_FY24_AR",
        "Ticker": "NTPC.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 352_470_000,
        "Scope_2_MTCO2e": 70_000,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Scope 1/2 only",
        "Source_Name": "NTPC Annual Report 2023-24",
        "Source_URL": "https://ntpc.co.in/sites/default/files/annual-report/complete-reports/NTPC%20Annual%20Report%202024---%20F_240805_212459_0.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "KPMG assurance mentioned in report",
        "Notes": "The annual report publishes Scope 1 and Scope 2 only in million metric tonnes CO2e.",
    },
    {
        "Source_ID": "JSWENERGY_FY24_AR",
        "Ticker": "JSWENERGY.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 18_524_364,
        "Scope_2_MTCO2e": 36_578,
        "Scope_3_MTCO2e": 1_788_822,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "JSW Energy Annual Report 2024-25",
        "Source_URL": "https://www.jsw.in/investors/energy/jsw-energy-financials-annual-reports",
        "Source_Type": "Official annual report portal",
        "Assurance": "Company disclosure",
        "Notes": "Portal-exposed annual report tables publish FY24 absolute emissions by scope.",
    },
    {
        "Source_ID": "IOC_FY24_AR",
        "Ticker": "IOC.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 22_000_000,
        "Scope_2_MTCO2e": 760_000,
        "Scope_3_MTCO2e": 351_090_000,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "IndianOil Annual Report 2023-24",
        "Source_URL": "https://iocl.com/uploads/Annual_Report-2024-25/chairmans-perspective.html",
        "Source_Type": "Official annual report site",
        "Assurance": "Company disclosure",
        "Notes": "FY24 Scope 1, 2 and 3 values were indexed from the official annual-report content.",
    },
    {
        "Source_ID": "ITC_FY24_AR",
        "Ticker": "ITC.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 1_146_000,
        "Scope_2_MTCO2e": 242_000,
        "Scope_3_MTCO2e": 253_000,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "ITC Integrated Report and Annual Accounts 2024",
        "Source_URL": "https://www.itcportal.com/investor/pdf/ITC-Integrated-Report-and-Annual-Accounts-2024.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "ITC reports Scope 1 and 2 in kilotonnes and Scope 3 at approximately 0.253 million tonnes CO2e.",
    },
    {
        "Source_ID": "SUNPHARMA_FY24_AR",
        "Ticker": "SUNPHARMA.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 45_606.57,
        "Scope_2_MTCO2e": 323_237.43,
        "Scope_3_MTCO2e": 379_788.32,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Sun Pharma Annual Report 2023-24",
        "Source_URL": "https://sunpharma.com/wp-content/uploads/2024/08/Annual-Report-2023-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Scope 1 derived as the difference between combined Scope 1 and 2 and the disclosed Scope 2 total in the annual report.",
    },
    {
        "Source_ID": "POWERGRID_FY24_AGM",
        "Ticker": "POWERGRID.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 73_497,
        "Scope_2_MTCO2e": 270_872,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Scope 1/2 only",
        "Source_Name": "POWERGRID 35th AGM Integrated Report filing",
        "Source_URL": "https://www.powergrid.in/sites/default/files/agm_egm_files/3NSEBSE_35AGM_dt31072024.pdf",
        "Source_Type": "Official AGM filing",
        "Assurance": "Grant Thornton Bharat LLP assurance mentioned in report",
        "Notes": "The report publishes exact Scope 1 and Scope 2 values for FY24.",
    },
    {
        "Source_ID": "HDFCBANK_FY25_AR",
        "Ticker": "HDFCBANK.NS",
        "Year": 2025,
        "Scope_1_MTCO2e": 77_999.50,
        "Scope_2_MTCO2e": 284_877.91,
        "Scope_3_MTCO2e": 230_310.04,
        "Reporting_Period": "FY 2024-25",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "HDFC Bank Annual Report 2024-25",
        "Source_URL": "https://www.hdfcbank.com/content/bbp/repositories/723fb80a-2dde-42a3-9793-7ae1be57c87f/?path=%2FFooter%2FAbout+Us%2FInvestor+Relation%2Fannual+reports%2Fpdf%2F2025%2FHDFC_Bank_Annual_Report_2024_25.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "Annual report discloses exact Scope 1, Scope 2 market-based, and Scope 3 emissions for FY25.",
    },
    {
        "Source_ID": "BHARTIARTL_FY24_IF",
        "Ticker": "BHARTIARTL.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 638_894.39,
        "Scope_2_MTCO2e": 1_757_669.70,
        "Scope_3_MTCO2e": 11_685_397.63,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Bharti Airtel Integrated Filing 2024-25",
        "Source_URL": "https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_90556_13052025195310_iXBRL_WEB.html",
        "Source_Type": "Official NSE integrated filing",
        "Assurance": "Company disclosure",
        "Notes": "The official integrated filing publishes FY24 and FY25 Scope 1, 2, and 3 values; FY24 figures are used here.",
    },
    {
        "Source_ID": "ICICIBANK_FY24_ESG",
        "Ticker": "ICICIBANK.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 25_085.20,
        "Scope_2_MTCO2e": 101_164.93,
        "Scope_3_MTCO2e": 161_250.00,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "ICICI Bank ESG Report 2024-25",
        "Source_URL": "https://www.icicibank.com/ms/aboutus/annual-reports/2024-25/esg/embracing-the-4r-approach-to-environmental-sustainability.html",
        "Source_Type": "Official ESG report page",
        "Assurance": "Grant Thornton Bharat LLP assurance referenced for BRSR Core",
        "Notes": "The official ESG page publishes the FY24 and FY25 GHG inventory table; FY24 values are used here.",
    },
    {
        "Source_ID": "HINDUNILVR_FY24_BRSR",
        "Ticker": "HINDUNILVR.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 16_705,
        "Scope_2_MTCO2e": 28_784,
        "Scope_3_MTCO2e": 9_582_781,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Hindustan Unilever BRSR 2023-24",
        "Source_URL": "https://nsearchives.nseindia.com/corporate/HINDUNILVR_14062024162244_BRSR24.pdf",
        "Source_Type": "Official BRSR filing",
        "Assurance": "Company disclosure",
        "Notes": "Scope 3 follows the report's disclosed total inclusive of indirect consumer-use emissions; the company notes the period basis in the report.",
    },
    {
        "Source_ID": "HDFCLIFE_FY24_ESG",
        "Ticker": "HDFCLIFE.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 161.83,
        "Scope_2_MTCO2e": 10_769.80,
        "Scope_3_MTCO2e": 6_563.75,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "HDFC Life ESG Report FY 2023-24",
        "Source_URL": "https://www.hdfclife.com/content/dam/hdfclifeinsurancecompany/about-us/pdf/investor-relations/environment-social-and-governance/esg-report/ESG-Report-FY-2023-24.pdf",
        "Source_Type": "Official ESG report",
        "Assurance": "Company disclosure",
        "Notes": "The official ESG report provides the FY24 Scope 1, Scope 2, and Scope 3 inventory with category-level breakouts.",
    },
    {
        "Source_ID": "TATAPOWER_FY24_AR",
        "Ticker": "TATAPOWER.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 38_672_000,
        "Scope_2_MTCO2e": 2_886_000,
        "Scope_3_MTCO2e": 26_464_000,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Tata Power Integrated Annual Report 2023-24",
        "Source_URL": "https://www.tatapower.com/company-financials/annual-reports/105annualreport-2023-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "The report discloses Scope 1, Scope 2, and Scope 3 in million tCO2e for FY24.",
    },
    {
        "Source_ID": "TATACONSUM_FY24_AR",
        "Ticker": "TATACONSUM.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 64_038,
        "Scope_2_MTCO2e": 53_040,
        "Scope_3_MTCO2e": 174_973,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Full Scope 1/2/3",
        "Source_Name": "Tata Consumer Products Integrated Annual Report 2023-24",
        "Source_URL": "https://www.tataconsumer.com/sites/g/files/gfwrlq316/files/2024-06/tata-consumer-ar-2023-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure; report notes the inventory was under verification",
        "Notes": "The report discloses Scope 1, Scope 2, and Scope 3 totals and notes the reporting-year inclusion of Tata Coffee Ltd.",
    },
    {
        "Source_ID": "MARUTI_FY24_AR",
        "Ticker": "MARUTI.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 212_545,
        "Scope_2_MTCO2e": 202_067,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Scope 1/2 only",
        "Source_Name": "Maruti Suzuki Annual Integrated Report 2024-25",
        "Source_URL": "https://nsearchives.nseindia.com/corporate/MARUTIASHISH_05082025211028_STXintimation_BRSR_2025.pdf",
        "Source_Type": "Official annual report / BRSR filing",
        "Assurance": "Bureau Veritas (India) Private Limited assurance referenced in report",
        "Notes": "The FY25 report publishes the FY24 Scope 1 and Scope 2 values used here.",
    },
    {
        "Source_ID": "KOTAKBANK_FY24_AR",
        "Ticker": "KOTAKBANK.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 10_352.70,
        "Scope_2_MTCO2e": 102_447.50,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Scope 1/2 only",
        "Source_Name": "Kotak Mahindra Bank Integrated Annual Report 2023-24",
        "Source_URL": "https://nsearchives.nseindia.com/annual_reports/AR_26266_KOTAKBANK_2023_2024_27092024172838.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "Company disclosure",
        "Notes": "The annual report publishes FY24 bank-level Scope 1 and Scope 2 values and explains methodology changes around off-site ATMs.",
    },
    {
        "Source_ID": "TATAMOTORS_FY24_AR",
        "Ticker": "TATAMOTORS.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": 43_325,
        "Scope_2_MTCO2e": 164_749,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Scope 1/2 only",
        "Source_Name": "Tata Motors Integrated Annual Report 2023-24",
        "Source_URL": "https://www.tatamotors.com/wp-content/uploads/2024/05/tata-motor-IAR-2023-24.pdf",
        "Source_Type": "Official annual report",
        "Assurance": "KPMG Assurance and Consulting Services LLP assurance referenced in report",
        "Notes": "The official report publishes FY24 Scope 1 and Scope 2 totals; indexed search did not expose a clean consolidated FY24 Scope 3 total.",
    },
    {
        "Source_ID": "RELIANCE_FY24_SEGMENT_AR",
        "Ticker": "RELIANCE.NS",
        "Year": 2024,
        "Scope_1_MTCO2e": None,
        "Scope_2_MTCO2e": None,
        "Scope_3_MTCO2e": None,
        "Reporting_Period": "FY 2023-24",
        "Coverage": "Segment disclosures - not consolidated",
        "Source_Name": "Reliance Industries Annual Report / BRSR 2023-24",
        "Source_URL": "https://www.ril.com/ar2023-24/pdf/BRSR202324.pdf",
        "Source_Type": "Official BRSR filing",
        "Assurance": "Company disclosure",
        "Data_Status": "Verified - partial segment coverage",
        "Notes": "The indexed official filing exposes segment-level emissions, including O2C and E&P Scope 1+2 and Jio's Scope 1/2/3, but not a clean consolidated company-wide split suitable for direct modeling.",
    },
]

FACILITY_LOCATIONS = [
    {
        "Location_ID": "TATASTEEL_JAMSHEDPUR",
        "Ticker": "TATASTEEL.NS",
        "Facility_Name": "Jamshedpur Steel Works",
        "City": "Jamshedpur",
        "State": "Jharkhand",
        "Latitude": 22.8046,
        "Longitude": 86.2029,
        "Site_Type": "Steel Plant",
        "Source_Name": "Tata Steel India Operations",
        "Source_URL": "https://www.tatasteel.com/",
        "Notes": "Marker uses city-centroid coordinates for a major officially disclosed operating site.",
    },
    {
        "Location_ID": "TATASTEEL_KALINGANAGAR",
        "Ticker": "TATASTEEL.NS",
        "Facility_Name": "Kalinganagar Plant",
        "City": "Jajpur",
        "State": "Odisha",
        "Latitude": 20.9330,
        "Longitude": 86.1400,
        "Site_Type": "Steel Plant",
        "Source_Name": "Tata Steel India Operations",
        "Source_URL": "https://www.tatasteel.com/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "JSWSTEEL_VIJAYANAGAR",
        "Ticker": "JSWSTEEL.NS",
        "Facility_Name": "Vijayanagar Works",
        "City": "Toranagallu",
        "State": "Karnataka",
        "Latitude": 15.1436,
        "Longitude": 76.6468,
        "Site_Type": "Steel Plant",
        "Source_Name": "JSW Steel Operations",
        "Source_URL": "https://www.jsw.in/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "JSWSTEEL_DOLVI",
        "Ticker": "JSWSTEEL.NS",
        "Facility_Name": "Dolvi Works",
        "City": "Raigad",
        "State": "Maharashtra",
        "Latitude": 18.6850,
        "Longitude": 72.9560,
        "Site_Type": "Steel Plant",
        "Source_Name": "JSW Steel Operations",
        "Source_URL": "https://www.jsw.in/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "NTPC_VINDHYACHAL",
        "Ticker": "NTPC.NS",
        "Facility_Name": "Vindhyachal Super Thermal Power Station",
        "City": "Singrauli",
        "State": "Madhya Pradesh",
        "Latitude": 24.1990,
        "Longitude": 82.6690,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "NTPC Power Generation",
        "Source_URL": "https://ntpc.co.in/en/power-generation",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "NTPC_RAMAGUNDAM",
        "Ticker": "NTPC.NS",
        "Facility_Name": "Ramagundam Super Thermal Power Station",
        "City": "Ramagundam",
        "State": "Telangana",
        "Latitude": 18.7590,
        "Longitude": 79.4740,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "NTPC Power Generation",
        "Source_URL": "https://ntpc.co.in/en/power-generation",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "ULTRATECH_AWARPUR",
        "Ticker": "ULTRACEMCO.NS",
        "Facility_Name": "Awarpur Cement Works",
        "City": "Chandrapur",
        "State": "Maharashtra",
        "Latitude": 19.9508,
        "Longitude": 79.2952,
        "Site_Type": "Cement Plant",
        "Source_Name": "UltraTech Manufacturing Footprint",
        "Source_URL": "https://www.ultratechcement.com/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "IOC_PANIPAT",
        "Ticker": "IOC.NS",
        "Facility_Name": "Panipat Refinery",
        "City": "Panipat",
        "State": "Haryana",
        "Latitude": 29.3909,
        "Longitude": 76.9635,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "RELIANCE_JAMNAGAR",
        "Ticker": "RELIANCE.NS",
        "Facility_Name": "Jamnagar Refining Complex",
        "City": "Jamnagar",
        "State": "Gujarat",
        "Latitude": 22.4707,
        "Longitude": 70.0577,
        "Site_Type": "Refinery",
        "Source_Name": "Reliance Industries Manufacturing Division",
        "Source_URL": "https://www.ril.com/our-businesses/oil-to-chemicals.aspx",
        "Notes": "Marker uses city-centroid coordinates for the major refining and petrochemicals complex.",
    },
    {
        "Location_ID": "RELIANCE_HAZIRA",
        "Ticker": "RELIANCE.NS",
        "Facility_Name": "Hazira Manufacturing Division",
        "City": "Surat",
        "State": "Gujarat",
        "Latitude": 21.1315,
        "Longitude": 72.6859,
        "Site_Type": "Petrochemical Complex",
        "Source_Name": "Reliance Industries Manufacturing Division",
        "Source_URL": "https://www.ril.com/our-businesses/oil-to-chemicals.aspx",
        "Notes": "Marker uses city-centroid coordinates for a major Reliance petrochemical manufacturing location.",
    },
    {
        "Location_ID": "IOC_PARADIP",
        "Ticker": "IOC.NS",
        "Facility_Name": "Paradip Refinery",
        "City": "Paradip",
        "State": "Odisha",
        "Latitude": 20.3160,
        "Longitude": 86.6119,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/pages/refineries",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "IOC_HALDIA",
        "Ticker": "IOC.NS",
        "Facility_Name": "Haldia Refinery",
        "City": "Haldia",
        "State": "West Bengal",
        "Latitude": 22.0667,
        "Longitude": 88.0698,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/pages/refineries",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "IOC_GUJARAT",
        "Ticker": "IOC.NS",
        "Facility_Name": "Gujarat Refinery",
        "City": "Vadodara",
        "State": "Gujarat",
        "Latitude": 22.3072,
        "Longitude": 73.1812,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/pages/refineries",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "IOC_BARAUNI",
        "Ticker": "IOC.NS",
        "Facility_Name": "Barauni Refinery",
        "City": "Begusarai",
        "State": "Bihar",
        "Latitude": 25.4182,
        "Longitude": 86.1272,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/pages/refineries",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "IOC_DIGBOI",
        "Ticker": "IOC.NS",
        "Facility_Name": "Digboi Refinery",
        "City": "Digboi",
        "State": "Assam",
        "Latitude": 27.3931,
        "Longitude": 95.6184,
        "Site_Type": "Refinery",
        "Source_Name": "IndianOil Refineries",
        "Source_URL": "https://iocl.com/pages/refineries",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "BPCL_MUMBAI",
        "Ticker": "BPCL.NS",
        "Facility_Name": "Mumbai Refinery",
        "City": "Mumbai",
        "State": "Maharashtra",
        "Latitude": 19.0280,
        "Longitude": 72.8678,
        "Site_Type": "Refinery",
        "Source_Name": "BPCL Refineries",
        "Source_URL": "https://www.bharatpetroleum.in/our-businesses/refineries.aspx",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "BPCL_KOCHI",
        "Ticker": "BPCL.NS",
        "Facility_Name": "Kochi Refinery",
        "City": "Kochi",
        "State": "Kerala",
        "Latitude": 9.9312,
        "Longitude": 76.2673,
        "Site_Type": "Refinery",
        "Source_Name": "BPCL Refineries",
        "Source_URL": "https://www.bharatpetroleum.in/our-businesses/refineries.aspx",
        "Notes": "Marker uses city-centroid coordinates for a major refinery.",
    },
    {
        "Location_ID": "ONGC_HAZIRA",
        "Ticker": "ONGC.NS",
        "Facility_Name": "Hazira Gas Processing Plant",
        "City": "Surat",
        "State": "Gujarat",
        "Latitude": 21.1144,
        "Longitude": 72.6420,
        "Site_Type": "Gas Processing Plant",
        "Source_Name": "ONGC Asset Portfolio",
        "Source_URL": "https://ongcindia.com/web/eng/our-business",
        "Notes": "Marker uses city-centroid coordinates for a major ONGC processing asset.",
    },
    {
        "Location_ID": "ONGC_URAN",
        "Ticker": "ONGC.NS",
        "Facility_Name": "Uran Plant",
        "City": "Uran",
        "State": "Maharashtra",
        "Latitude": 18.8782,
        "Longitude": 72.9392,
        "Site_Type": "Gas Processing Plant",
        "Source_Name": "ONGC Asset Portfolio",
        "Source_URL": "https://ongcindia.com/web/eng/our-business",
        "Notes": "Marker uses city-centroid coordinates for a major ONGC processing asset.",
    },
    {
        "Location_ID": "GAIL_PATA",
        "Ticker": "GAIL.NS",
        "Facility_Name": "Pata Petrochemical Complex",
        "City": "Auraiya",
        "State": "Uttar Pradesh",
        "Latitude": 26.4635,
        "Longitude": 79.5090,
        "Site_Type": "Petrochemical Complex",
        "Source_Name": "GAIL Petrochemicals",
        "Source_URL": "https://www.gailonline.com/ourBusiness.html",
        "Notes": "Marker uses city-centroid coordinates for a major GAIL petrochemical location.",
    },
    {
        "Location_ID": "TATAPOWER_MUNDRA",
        "Ticker": "TATAPOWER.NS",
        "Facility_Name": "Mundra Thermal Power Station",
        "City": "Mundra",
        "State": "Gujarat",
        "Latitude": 22.8392,
        "Longitude": 69.7211,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "Tata Power Generation Assets",
        "Source_URL": "https://www.tatapower.com/our-business/generation/",
        "Notes": "Marker uses city-centroid coordinates for a major Tata Power generation asset.",
    },
    {
        "Location_ID": "TATAPOWER_TROMBAY",
        "Ticker": "TATAPOWER.NS",
        "Facility_Name": "Trombay Thermal Power Station",
        "City": "Mumbai",
        "State": "Maharashtra",
        "Latitude": 19.0013,
        "Longitude": 72.9479,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "Tata Power Generation Assets",
        "Source_URL": "https://www.tatapower.com/our-business/generation/",
        "Notes": "Marker uses city-centroid coordinates for a major Tata Power generation asset.",
    },
    {
        "Location_ID": "NTPC_SIPAT",
        "Ticker": "NTPC.NS",
        "Facility_Name": "Sipat Super Thermal Power Station",
        "City": "Bilaspur",
        "State": "Chhattisgarh",
        "Latitude": 22.0448,
        "Longitude": 82.2898,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "NTPC Power Generation",
        "Source_URL": "https://ntpc.co.in/en/power-generation",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "NTPC_SIMHADRI",
        "Ticker": "NTPC.NS",
        "Facility_Name": "Simhadri Super Thermal Power Station",
        "City": "Visakhapatnam",
        "State": "Andhra Pradesh",
        "Latitude": 17.6868,
        "Longitude": 83.2185,
        "Site_Type": "Thermal Power Plant",
        "Source_Name": "NTPC Power Generation",
        "Source_URL": "https://ntpc.co.in/en/power-generation",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
    {
        "Location_ID": "TATACHEM_MITHAPUR",
        "Ticker": "TATACHEM.NS",
        "Facility_Name": "Mithapur Chemicals Complex",
        "City": "Mithapur",
        "State": "Gujarat",
        "Latitude": 22.4202,
        "Longitude": 69.0166,
        "Site_Type": "Chemical Plant",
        "Source_Name": "Tata Chemicals Operations",
        "Source_URL": "https://www.tatachemicals.com/India/our-businesses/basic-chemistry-products/",
        "Notes": "Marker uses city-centroid coordinates for a major Tata Chemicals operating site.",
    },
    {
        "Location_ID": "TATASTEEL_MERAMANDALI",
        "Ticker": "TATASTEEL.NS",
        "Facility_Name": "Meramandali Steel Plant",
        "City": "Dhenkanal",
        "State": "Odisha",
        "Latitude": 20.6624,
        "Longitude": 85.5968,
        "Site_Type": "Steel Plant",
        "Source_Name": "Tata Steel India Operations",
        "Source_URL": "https://www.tatasteel.com/",
        "Notes": "Marker uses city-centroid coordinates for a major operating site.",
    },
]


def _fallback_market_cap_cr(rank: int, sector: str) -> float:
    """Generate a realistic fallback market-cap curve for large-cap equities."""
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
    """Fetch live market cap via yfinance and fall back when offline."""
    if yf is None:
        return fallback_market_cap_cr

    try:
        instrument = yf.Ticker(ticker)
        market_cap = None

        try:
            market_cap = (getattr(instrument, "fast_info", {}) or {}).get("market_cap")
        except Exception:
            market_cap = None

        if market_cap in (None, 0):
            try:
                market_cap = (instrument.info or {}).get("marketCap")
            except Exception:
                market_cap = None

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


def build_emissions_source_records() -> List[Dict[str, Any]]:
    """Return the source-provenance table for verified emissions disclosures."""
    return [
        {
            "Source_ID": row["Source_ID"],
            "Ticker": row["Ticker"],
            "Reporting_Period": row["Reporting_Period"],
            "Coverage": row["Coverage"],
            "Source_Name": row["Source_Name"],
            "Source_URL": row["Source_URL"],
            "Source_Type": row["Source_Type"],
            "Assurance": row["Assurance"],
            "Notes": row["Notes"],
        }
        for row in OFFICIAL_EMISSIONS_DISCLOSURES
    ]


def build_emissions_records(
    company_records: Iterable[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Seed one row per company-year and override with official disclosures."""
    company_index = {row["Ticker"]: row for row in company_records}
    available_years = {DEFAULT_EMISSIONS_YEAR}
    available_years.update(int(row["Year"]) for row in OFFICIAL_EMISSIONS_DISCLOSURES)

    emissions_records: List[Dict[str, Any]] = []
    official_lookup = {
        (row["Ticker"], int(row["Year"])): row for row in OFFICIAL_EMISSIONS_DISCLOSURES
    }

    for company in company_records:
        for year in sorted(available_years):
            record = official_lookup.get((company["Ticker"], year))
            if record is None:
                emissions_records.append(
                    {
                        "Ticker": company["Ticker"],
                        "Year": year,
                        "Scope_1_MTCO2e": None,
                        "Scope_2_MTCO2e": None,
                        "Scope_3_MTCO2e": None,
                        "Scope_3_Disclosed": 0,
                        "Data_Status": "Unavailable - verification pending",
                        "Source_ID": None,
                        "Reporting_Period": f"FY {year - 1}-{str(year)[-2:]}",
                    }
                )
                continue

            data_status = record.get("Data_Status")
            has_scope1 = record["Scope_1_MTCO2e"] is not None
            has_scope2 = record["Scope_2_MTCO2e"] is not None
            has_scope3 = record["Scope_3_MTCO2e"] is not None

            if data_status is None:
                if has_scope1 and has_scope2 and has_scope3:
                    data_status = "Verified - Full Scope 1/2/3"
                elif has_scope1 and has_scope2:
                    data_status = "Verified - Scope 1/2 only"
                else:
                    data_status = "Unavailable - verification pending"

            emissions_records.append(
                {
                    "Ticker": company["Ticker"],
                    "Year": int(record["Year"]),
                    "Scope_1_MTCO2e": record["Scope_1_MTCO2e"],
                    "Scope_2_MTCO2e": record["Scope_2_MTCO2e"],
                    "Scope_3_MTCO2e": record["Scope_3_MTCO2e"],
                    "Scope_3_Disclosed": int(has_scope3),
                    "Data_Status": data_status,
                    "Source_ID": record["Source_ID"],
                    "Reporting_Period": record["Reporting_Period"],
                }
            )

    return emissions_records


def _create_schema(connection: sqlite3.Connection, force_reset: bool) -> None:
    """Create the database schema, optionally dropping prior tables."""
    if force_reset:
        connection.executescript(
            """
            DROP TABLE IF EXISTS Facility_Locations;
            DROP TABLE IF EXISTS Emissions_Sources;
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

        CREATE TABLE IF NOT EXISTS Emissions_Sources (
            Source_ID TEXT PRIMARY KEY,
            Ticker TEXT NOT NULL,
            Reporting_Period TEXT NOT NULL,
            Coverage TEXT NOT NULL,
            Source_Name TEXT NOT NULL,
            Source_URL TEXT NOT NULL,
            Source_Type TEXT NOT NULL,
            Assurance TEXT,
            Notes TEXT,
            FOREIGN KEY (Ticker) REFERENCES Companies (Ticker)
        );

        CREATE TABLE IF NOT EXISTS Emissions_Data (
            Ticker TEXT NOT NULL,
            Year INTEGER NOT NULL,
            Scope_1_MTCO2e REAL,
            Scope_2_MTCO2e REAL,
            Scope_3_MTCO2e REAL,
            Scope_3_Disclosed INTEGER NOT NULL DEFAULT 0,
            Data_Status TEXT NOT NULL,
            Source_ID TEXT,
            Reporting_Period TEXT NOT NULL,
            PRIMARY KEY (Ticker, Year),
            FOREIGN KEY (Ticker) REFERENCES Companies (Ticker),
            FOREIGN KEY (Source_ID) REFERENCES Emissions_Sources (Source_ID)
        );

        CREATE TABLE IF NOT EXISTS Policies (
            Policy_ID INTEGER PRIMARY KEY,
            Name TEXT NOT NULL UNIQUE,
            Year INTEGER NOT NULL,
            Category TEXT NOT NULL
                CHECK (Category IN ('Regulatory', 'Transition', 'Financial')),
            Modeled_Cost_Signal_INR_Per_Ton REAL NOT NULL DEFAULT 0,
            Official_Subsidy_Outlay_INR_Cr REAL NOT NULL DEFAULT 0,
            Target_Scope TEXT NOT NULL
                CHECK (Target_Scope IN ('Scope 1', 'Scope 2', 'Scope 3', 'All')),
            Affected_Sectors TEXT NOT NULL,
            Applicability_Factor REAL NOT NULL DEFAULT 1.0,
            Official_Source_Name TEXT NOT NULL,
            Official_Source_URL TEXT NOT NULL,
            Summary TEXT NOT NULL,
            Impact_Notes TEXT NOT NULL,
            Is_Modeled_Signal INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS Facility_Locations (
            Location_ID TEXT PRIMARY KEY,
            Ticker TEXT NOT NULL,
            Facility_Name TEXT NOT NULL,
            City TEXT NOT NULL,
            State TEXT NOT NULL,
            Latitude REAL NOT NULL,
            Longitude REAL NOT NULL,
            Site_Type TEXT NOT NULL,
            Source_Name TEXT NOT NULL,
            Source_URL TEXT NOT NULL,
            Notes TEXT,
            FOREIGN KEY (Ticker) REFERENCES Companies (Ticker)
        );

        CREATE TABLE IF NOT EXISTS Metadata (
            Key TEXT PRIMARY KEY,
            Value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_company_sector ON Companies (Sector);
        CREATE INDEX IF NOT EXISTS idx_emissions_year ON Emissions_Data (Year);
        CREATE INDEX IF NOT EXISTS idx_policy_category ON Policies (Category);
        CREATE INDEX IF NOT EXISTS idx_source_ticker ON Emissions_Sources (Ticker);
        CREATE INDEX IF NOT EXISTS idx_facility_ticker ON Facility_Locations (Ticker);
        """
    )


def _upsert_records(
    connection: sqlite3.Connection,
    table: str,
    rows: Iterable[Dict[str, Any]],
    columns: List[str],
) -> None:
    """Generic helper for idempotent inserts."""
    row_list = list(rows)
    if not row_list:
        return

    placeholders = ", ".join(f":{column}" for column in columns)
    column_list = ", ".join(columns)
    conflict_targets = {
        "Companies": "(Ticker)",
        "Emissions_Sources": "(Source_ID)",
        "Emissions_Data": "(Ticker, Year)",
        "Policies": "(Policy_ID)",
        "Facility_Locations": "(Location_ID)",
    }
    excluded_keys = {
        "Companies": {"Ticker"},
        "Emissions_Sources": {"Source_ID"},
        "Emissions_Data": {"Ticker", "Year"},
        "Policies": {"Policy_ID"},
        "Facility_Locations": {"Location_ID"},
    }

    update_set = ", ".join(
        f"{column} = excluded.{column}"
        for column in columns
        if column not in excluded_keys[table]
    )

    connection.executemany(
        f"""
        INSERT INTO {table} ({column_list})
        VALUES ({placeholders})
        ON CONFLICT{conflict_targets[table]} DO UPDATE SET
            {update_set}
        """,
        row_list,
    )


def seed_database(
    db_path: str | Path = DB_PATH,
    force_reset: bool = False,
) -> Dict[str, int]:
    """Create and seed the SQLite database with source-backed emissions data."""
    resolved_db_path = Path(db_path)
    resolved_db_path.parent.mkdir(parents=True, exist_ok=True)

    company_records = build_company_records()
    emissions_source_records = build_emissions_source_records()
    emissions_records = build_emissions_records(company_records)

    with sqlite3.connect(resolved_db_path) as connection:
        _create_schema(connection, force_reset=force_reset)

        _upsert_records(
            connection,
            "Companies",
            company_records,
            ["Ticker", "Company_Name", "Sector", "Market_Cap"],
        )
        _upsert_records(
            connection,
            "Emissions_Sources",
            emissions_source_records,
            [
                "Source_ID",
                "Ticker",
                "Reporting_Period",
                "Coverage",
                "Source_Name",
                "Source_URL",
                "Source_Type",
                "Assurance",
                "Notes",
            ],
        )
        _upsert_records(
            connection,
            "Emissions_Data",
            emissions_records,
            [
                "Ticker",
                "Year",
                "Scope_1_MTCO2e",
                "Scope_2_MTCO2e",
                "Scope_3_MTCO2e",
                "Scope_3_Disclosed",
                "Data_Status",
                "Source_ID",
                "Reporting_Period",
            ],
        )
        _upsert_records(
            connection,
            "Policies",
            POLICY_LIBRARY,
            [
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
                "Summary",
                "Impact_Notes",
                "Is_Modeled_Signal",
            ],
        )
        _upsert_records(
            connection,
            "Facility_Locations",
            FACILITY_LOCATIONS,
            [
                "Location_ID",
                "Ticker",
                "Facility_Name",
                "City",
                "State",
                "Latitude",
                "Longitude",
                "Site_Type",
                "Source_Name",
                "Source_URL",
                "Notes",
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
        "emissions_sources": len(emissions_source_records),
        "facilities": len(FACILITY_LOCATIONS),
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
        f'{summary["emissions_sources"]} emissions sources,',
        f'{summary["facilities"]} mapped facilities,',
        f'path={summary["db_path"]}',
    )


if __name__ == "__main__":
    main()
