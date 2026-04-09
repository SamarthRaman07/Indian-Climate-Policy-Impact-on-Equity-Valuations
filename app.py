from __future__ import annotations

from datetime import date
from typing import Sequence

import pandas as pd
import streamlit as st

from climate_tracker.analytics import (
    apply_company_filters,
    apply_policy_filters,
    build_active_policy_impact_summary,
    build_data_quality_summary,
    build_map_facility_frame,
    build_policy_impact_table,
    build_sector_risk_summary,
    build_state_facility_summary,
    build_top_emitters_frame,
    calculate_dashboard_kpis,
    run_projection_model,
    summarize_active_policy_mix,
)
from climate_tracker.charts import (
    build_active_policy_impact_chart,
    build_emissions_ledger_chart,
    build_india_state_impact_map,
    build_policy_impact_matrix,
)
from climate_tracker.config import (
    APP_SUBTITLE,
    APP_TITLE,
    DB_PATH,
    DEFAULT_EMISSIONS_YEAR,
    DEFAULT_INCLUDE_SCOPE3_MONTE_CARLO,
    DEFAULT_SHADOW_CARBON_PRICE,
    INDIA_MAP_CREDITS,
    POLICY_CATEGORY_ORDER,
    POLICY_DESCRIPTIONS,
)
from climate_tracker.database import (
    get_available_emissions_years,
    get_company_emissions_view,
    get_emissions_sources_dataframe,
    get_facility_locations_dataframe,
    get_policies_dataframe,
    init_database,
)


PAGE_TITLE = APP_TITLE
PAGE_CREDIT = "A project by Samarth Raman"
TARGET_SCOPE_OPTIONS = ["Scope 1", "Scope 2", "Scope 3", "All"]
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


st.set_page_config(
    page_title=PAGE_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            #MainMenu, footer, header, [data-testid="stToolbar"] {
                visibility: hidden;
                display: none;
            }

            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(15, 118, 110, 0.08), transparent 30%),
                    radial-gradient(circle at top right, rgba(37, 99, 235, 0.06), transparent 28%),
                    linear-gradient(180deg, #f7faf9 0%, #edf3f1 100%);
                color: #0f172a;
            }

            html, body, [class*="css"] {
                font-family: "Avenir Next", "Segoe UI", sans-serif;
            }

            .block-container {
                max-width: 96rem;
                padding-top: 1.5rem;
                padding-bottom: 2rem;
                animation: pageFade 420ms ease-out;
            }

            [data-testid="stSidebar"] {
                background: rgba(255, 255, 255, 0.96);
                border-right: 1px solid rgba(15, 23, 42, 0.06);
            }

            [data-testid="stMetric"] {
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid rgba(15, 23, 42, 0.06);
                padding: 0.95rem 1rem;
                border-radius: 20px;
                box-shadow: 0 12px 24px rgba(15, 23, 42, 0.05);
                transition: transform 180ms ease, box-shadow 220ms ease;
            }

            [data-testid="stMetric"]:hover {
                transform: translateY(-4px);
                box-shadow: 0 16px 28px rgba(15, 23, 42, 0.08);
            }

            .page-header {
                padding: 0.1rem 0 1.15rem;
                margin-bottom: 1rem;
                border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            }

            .page-title {
                margin: 0;
                font-size: 2.6rem;
                line-height: 1.03;
                font-weight: 750;
                letter-spacing: -0.035em;
                color: #0f172a;
            }

            .page-credit {
                margin: 0.35rem 0 0;
                color: #64748b;
                font-size: 0.96rem;
                font-weight: 500;
            }

            .page-description {
                margin: 0.8rem 0 0;
                max-width: 62rem;
                color: #475569;
                font-size: 1rem;
                line-height: 1.6;
            }

            .surface-card {
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 20px;
                padding: 1rem 1.05rem;
                box-shadow: 0 12px 26px rgba(15, 23, 42, 0.05);
                transition: transform 180ms ease, box-shadow 220ms ease;
            }

            .surface-card:hover {
                transform: translateY(-4px);
                box-shadow: 0 18px 30px rgba(15, 23, 42, 0.08);
            }

            [data-testid="stDataFrame"],
            [data-testid="stPlotlyChart"] {
                background: rgba(255, 255, 255, 0.92);
                border: 1px solid rgba(15, 23, 42, 0.05);
                border-radius: 20px;
                padding: 0.35rem;
                box-shadow: 0 12px 26px rgba(15, 23, 42, 0.045);
                transition: transform 180ms ease, box-shadow 220ms ease;
            }

            [data-testid="stDataFrame"]:hover,
            [data-testid="stPlotlyChart"]:hover {
                transform: translateY(-2px);
                box-shadow: 0 16px 32px rgba(15, 23, 42, 0.07);
            }

            .surface-label {
                color: #64748b;
                font-size: 0.74rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.35rem;
            }

            .surface-title {
                color: #0f172a;
                font-size: 1.05rem;
                font-weight: 700;
                margin-bottom: 0.35rem;
            }

            .surface-copy {
                color: #475569;
                font-size: 0.92rem;
                line-height: 1.56;
                margin: 0;
            }

            .stTabs [data-baseweb="tab-list"] {
                gap: 0.6rem;
                margin-top: 0.15rem;
            }

            .stTabs [data-baseweb="tab"] {
                background: rgba(255, 255, 255, 0.88);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 999px;
                padding: 0.58rem 1rem;
                height: 2.8rem;
                transition: transform 160ms ease, box-shadow 180ms ease;
            }

            .stTabs [data-baseweb="tab"]:hover {
                transform: translateY(-2px);
            }

            .stTabs [aria-selected="true"] {
                background: #0f172a;
                color: #ffffff;
                box-shadow: 0 10px 18px rgba(15, 23, 42, 0.14);
            }

            .note {
                color: #64748b;
                font-size: 0.88rem;
                line-height: 1.55;
            }

            @keyframes pageFade {
                from {
                    opacity: 0;
                    transform: translateY(8px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_inr_cr(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"Rs {float(value):,.0f} Cr"


def format_mtco2e(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value) / 1_000_000:,.2f} MtCO2e"


def sync_multiselect_state(
    key: str,
    options: Sequence[str],
    default_values: Sequence[str],
) -> None:
    available_options = list(options)
    fallback_values = [value for value in default_values if value in available_options]
    current_values = st.session_state.get(key, fallback_values)
    current_values = [value for value in current_values if value in available_options]
    if not current_values and fallback_values:
        current_values = fallback_values
    st.session_state[key] = current_values


def finalize_plotly_figure(figure):
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=12, t=24, b=12),
    )
    figure.update_xaxes(showgrid=False, zeroline=False)
    figure.update_yaxes(showgrid=False, zeroline=False)
    return figure


def render_plotly_chart(figure, key: str) -> None:
    try:
        st.plotly_chart(
            finalize_plotly_figure(figure),
            use_container_width=True,
            config=PLOTLY_CONFIG,
            key=key,
        )
    except Exception:
        st.error("This chart could not be rendered for the current selection.")


def render_header(universe_count: int, active_policy_count: int) -> None:
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{PAGE_TITLE}</h1>
            <p class="page-credit">{PAGE_CREDIT}</p>
            <p class="page-description">
                {APP_SUBTITLE}
                Snapshot date: {date.today().isoformat()} |
                Tracked universe: {universe_count} companies |
                Active policies: {active_policy_count}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_simulator_display_frame(simulator_df: pd.DataFrame) -> pd.DataFrame:
    display_df = simulator_df.copy()
    display_df["Scope 3 Basis"] = display_df["Scope_3_Estimated"].map(
        {True: "Monte Carlo estimate", False: "Reported / not used"}
    )
    display_df = display_df.rename(
        columns={
            "Company_Name": "Company",
            "Market_Cap": "Market Cap (INR Cr)",
            "Scope_1_MTCO2e": "Scope 1",
            "Scope_2_MTCO2e": "Scope 2",
            "Scope_3_MTCO2e": "Scope 3",
            "Data_Status": "Disclosure Status",
            "Financial_Model_Status": "Model Status",
            "Reporting_Period": "Reporting Period",
            "Source_Name": "Source",
            "Total_Emissions_MTCO2e": "Total Emissions",
            "Annual_Carbon_Liability_INR_Cr": "Annual Impact (INR Cr)",
            "Official_Subsidy_Boost_INR_Cr": "Policy Support (INR Cr)",
            "Projected_Five_Year_Financial_Impact_INR_Cr": "Five-Year Impact (INR Cr)",
            "Projected_Market_Cap_Hit_Pct": "Market Cap Hit (%)",
            "Projected_Market_Cap_Impact_INR_Cr": "Market Cap Impact (INR Cr)",
            "Five_Year_Impact_P10_INR_Cr": "P10 (INR Cr)",
            "Five_Year_Impact_P50_INR_Cr": "P50 (INR Cr)",
            "Five_Year_Impact_P90_INR_Cr": "P90 (INR Cr)",
            "Triggered_Policy_Count": "Policies",
        }
    )
    return display_df[
        [
            "Company",
            "Ticker",
            "Sector",
            "Disclosure Status",
            "Model Status",
            "Reporting Period",
            "Source",
            "Market Cap (INR Cr)",
            "Scope 1",
            "Scope 2",
            "Scope 3",
            "Scope 3 Basis",
            "Total Emissions",
            "Annual Impact (INR Cr)",
            "Policy Support (INR Cr)",
            "Five-Year Impact (INR Cr)",
            "P10 (INR Cr)",
            "P50 (INR Cr)",
            "P90 (INR Cr)",
            "Market Cap Hit (%)",
            "Market Cap Impact (INR Cr)",
            "Policies",
        ]
    ].reset_index(drop=True)


def simulator_column_config() -> dict[str, st.column_config.Column]:
    return {
        "Market Cap (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Scope 1": st.column_config.NumberColumn(format="%.0f"),
        "Scope 2": st.column_config.NumberColumn(format="%.0f"),
        "Scope 3": st.column_config.NumberColumn(format="%.0f"),
        "Total Emissions": st.column_config.NumberColumn(format="%.0f"),
        "Annual Impact (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Policy Support (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Five-Year Impact (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "P10 (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "P50 (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "P90 (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Market Cap Hit (%)": st.column_config.NumberColumn(format="%.2f"),
        "Market Cap Impact (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Policies": st.column_config.NumberColumn(format="%d"),
    }


def build_policy_impact_display_frame(policy_impact_df: pd.DataFrame) -> pd.DataFrame:
    if policy_impact_df.empty:
        return policy_impact_df
    return policy_impact_df.rename(
        columns={
            "Name": "Policy",
            "Target_Scope": "Target Scope",
            "Affected_Sectors": "Affected Sectors",
            "Eligible_Companies": "Eligible Companies",
            "Target_Emissions_MTCO2e": "Target Emissions",
            "Annual_Impact_INR_Cr": "Annual Impact (INR Cr)",
            "Five_Year_Impact_INR_Cr": "Five-Year Impact (INR Cr)",
            "Projected_Market_Cap_Impact_INR_Cr": "Market Cap Impact (INR Cr)",
        }
    )


def render_policy_explainers(
    active_policies_df: pd.DataFrame,
    policy_impact_df: pd.DataFrame,
) -> None:
    if active_policies_df.empty:
        st.info("No policies are active in the current scenario.")
        return

    impact_lookup = {
        int(row["Policy_ID"]): row for _, row in policy_impact_df.iterrows()
    }

    for _, policy_row in active_policies_df.sort_values(
        ["Category", "Year", "Policy_ID"],
        ascending=[True, False, True],
    ).iterrows():
        policy_id = int(policy_row["Policy_ID"])
        impact_row = impact_lookup.get(policy_id, {})
        copy = POLICY_DESCRIPTIONS.get(
            str(policy_row["Name"]),
            {
                "brief": str(policy_row["Summary"]),
                "impact": str(policy_row["Impact_Notes"]),
            },
        )
        with st.expander(f"{policy_row['Name']} ({int(policy_row['Year'])})"):
            st.markdown(f"**What it is:** {copy['brief']}")
            st.markdown(f"**How it affects valuations here:** {copy['impact']}")
            st.markdown(
                f"**Official source:** [{policy_row['Official_Source_Name']}]"
                f"({policy_row['Official_Source_URL']})"
            )
            if int(policy_row.get("Is_Modeled_Signal", 0)) == 1:
                st.caption(
                    "The INR-per-ton parameter shown in the simulator is a scenario "
                    "assumption layered on top of the official policy, not a statutory tax."
                )
            col1, col2, col3 = st.columns(3)
            col1.metric(
                "Eligible Companies",
                f"{int(impact_row.get('Eligible_Companies', 0))}",
                delta=str(policy_row["Target_Scope"]),
            )
            col2.metric(
                "Annual Impact",
                format_inr_cr(float(impact_row.get("Annual_Impact_INR_Cr", 0.0))),
                delta=str(impact_row.get("Direction", "Neutral")),
            )
            col3.metric(
                "Five-Year Impact",
                format_inr_cr(float(impact_row.get("Five_Year_Impact_INR_Cr", 0.0))),
                delta=policy_row["Category"],
            )


def render_resources_page(
    emissions_sources_df: pd.DataFrame,
    policies_df: pd.DataFrame,
    facility_locations_df: pd.DataFrame,
) -> None:
    left_col, right_col = st.columns([1.2, 1.0], gap="large")

    with left_col:
        st.markdown("### Emissions Sources")
        st.caption(
            "Only official company disclosures are used in the verified emissions layer. "
            "Rows below link directly to company reports or official filing pages."
        )
        st.dataframe(
            emissions_sources_df.rename(
                columns={
                    "Reporting_Period": "Period",
                    "Coverage": "Coverage",
                    "Source_Name": "Source",
                    "Source_URL": "URL",
                    "Source_Type": "Type",
                    "Assurance": "Assurance",
                    "Notes": "Notes",
                }
            ),
            use_container_width=True,
            hide_index=True,
            column_config={
                "URL": st.column_config.LinkColumn("URL"),
            },
        )

    with right_col:
        st.markdown("### Policy Sources")
        st.caption(
            "Official policy links are separated from modeled scenario coefficients so "
            "the dashboard does not confuse public policy facts with analyst assumptions."
        )
        st.dataframe(
            policies_df[
                [
                    "Name",
                    "Category",
                    "Official_Source_Name",
                    "Official_Source_URL",
                    "Modeled_Cost_Signal_INR_Per_Ton",
                    "Official_Subsidy_Outlay_INR_Cr",
                ]
            ].rename(
                columns={
                    "Name": "Policy",
                    "Official_Source_Name": "Source",
                    "Official_Source_URL": "URL",
                    "Modeled_Cost_Signal_INR_Per_Ton": "Modeled Cost Signal (INR/t)",
                    "Official_Subsidy_Outlay_INR_Cr": "Official Support (INR Cr)",
                }
            ),
            use_container_width=True,
            hide_index=True,
            column_config={
                "URL": st.column_config.LinkColumn("URL"),
                "Modeled Cost Signal (INR/t)": st.column_config.NumberColumn(
                    format="%.0f"
                ),
                "Official Support (INR Cr)": st.column_config.NumberColumn(
                    format="%.0f"
                ),
            },
        )

    st.markdown("### Other Data Credits")
    st.markdown(
        """
        - Market capitalization is fetched via `yfinance` with offline fallbacks for resilience.
        - Facility markers use major operating-site names from official company materials; hover labels explicitly show linked company-level emissions, not plant-level inventories.
        - Monte Carlo ranges are scenario outputs built on top of reported emissions and do not overwrite the underlying official disclosures.
        """
    )
    credit_col, facility_col = st.columns([0.9, 1.1], gap="large")
    with credit_col:
        st.markdown("### Map Boundary Credits")
        st.dataframe(
            pd.DataFrame(INDIA_MAP_CREDITS),
            use_container_width=True,
            hide_index=True,
            column_config={"URL": st.column_config.LinkColumn("URL")},
        )
    with facility_col:
        st.markdown("### Facility Location Sources")
        st.dataframe(
            facility_locations_df[
                ["Ticker", "Facility_Name", "State", "Site_Type", "Source_Name", "Source_URL"]
            ].rename(
                columns={
                    "Facility_Name": "Facility",
                    "Source_Name": "Source",
                    "Source_URL": "URL",
                }
            ),
            use_container_width=True,
            hide_index=True,
            column_config={"URL": st.column_config.LinkColumn("URL")},
        )


def render_how_to_use() -> None:
    cards = st.columns(3, gap="large")
    cards[0].markdown(
        """
        <div class="surface-card">
            <div class="surface-label">1. Set the scenario</div>
            <div class="surface-title">Start in the sidebar</div>
            <p class="surface-copy">
                Pick a reporting year, sector, active policies, and your shadow carbon
                price. The verified disclosures stay fixed; only the scenario layer moves.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    cards[1].markdown(
        """
        <div class="surface-card">
            <div class="surface-label">2. Read the data status</div>
            <div class="surface-title">Check reported vs modeled</div>
            <p class="surface-copy">
                Companies with full official disclosure are prioritized. If Scope 3 is
                missing and Monte Carlo estimation is turned on, the app labels that
                company explicitly.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    cards[2].markdown(
        """
        <div class="surface-card">
            <div class="surface-label">3. Use the resources page</div>
            <div class="surface-title">Verify every important number</div>
            <p class="surface-copy">
                The resources page holds report links, policy links, and source notes so
                you can audit where the emissions and policy assumptions came from.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Interpretation notes")
    st.markdown(
        """
        - `Disclosure Status` tells you whether a company has full Scope 1/2/3 reporting, only Scope 1/2, or no verified emissions yet.
        - `Modeled Cost Signal` in the policy engine is not a statutory tax unless the source explicitly says so; it is a scenario coefficient tied to an official policy.
        - `P10 / P50 / P90` values are Monte Carlo scenario bands around the five-year impact, not alternative historical disclosures.
        - Facility markers are mapped to major operating-site cities while the hover box shows company-wide reported emissions for the matching reporting year.
        """
    )
    st.markdown("### How the Monte Carlo simulation works")
    st.markdown(
        """
        - The simulator starts with official Scope 1 and Scope 2 disclosures as fixed inputs. Those reported values are never randomized or overwritten.
        - For each company, the model runs hundreds of scenarios and samples uncertainty around grid pass-through and supply-chain cost factors using sector-specific distributions.
        - If you turn on `Monte Carlo Scope 3 estimates`, only companies missing a reported Scope 3 value receive a probabilistic Scope 3 range based on sector multipliers applied to Scope 1 plus Scope 2.
        - Each run produces a five-year INR impact. The app then summarizes the distribution with `P10`, `P50`, and `P90`, which you can read as a downside-light, median, and downside-heavier scenario band.
        - Monte Carlo improves scenario realism; it does not convert unverified data into verified data. The resources page still shows which underlying emissions are officially disclosed.
        """
    )


def main() -> None:
    inject_custom_css()

    try:
        init_database(str(DB_PATH))
        available_years = get_available_emissions_years(str(DB_PATH))
        policies_df = get_policies_dataframe(str(DB_PATH))
        emissions_sources_df = get_emissions_sources_dataframe(str(DB_PATH))
        facility_locations_df = get_facility_locations_dataframe(str(DB_PATH))
    except Exception:
        st.error("The application could not initialize its source-backed database.")
        st.info("Run `python3 seed_db.py --force` and refresh the app.")
        return

    if not available_years:
        st.error("No emissions reporting years are available in the database.")
        return

    default_year = (
        DEFAULT_EMISSIONS_YEAR
        if DEFAULT_EMISSIONS_YEAR in available_years
        else available_years[0]
    )

    with st.sidebar:
        st.markdown("## Scenario Controls")
        selected_year = st.selectbox(
            "Emissions Reporting Year",
            available_years,
            index=available_years.index(default_year),
        )

    try:
        company_emissions_df = get_company_emissions_view(selected_year, str(DB_PATH))
    except Exception:
        st.error("Company emissions data could not be loaded for the selected year.")
        return

    if company_emissions_df.empty:
        st.warning("No companies are available for the selected emissions year.")
        return

    available_sectors = sorted(company_emissions_df["Sector"].dropna().unique().tolist())
    available_categories = [
        category
        for category in POLICY_CATEGORY_ORDER
        if category in policies_df["Category"].dropna().unique().tolist()
    ]

    sync_multiselect_state(
        "selected_categories",
        available_categories,
        available_categories,
    )
    sync_multiselect_state(
        "selected_target_scopes",
        TARGET_SCOPE_OPTIONS,
        TARGET_SCOPE_OPTIONS,
    )

    with st.sidebar:
        selected_sector = st.selectbox("Sector", ["All"] + available_sectors, index=0)
        selected_categories = st.multiselect(
            "Policy Category",
            available_categories,
            key="selected_categories",
        )
        selected_target_scopes = st.multiselect(
            "Target Scope",
            TARGET_SCOPE_OPTIONS,
            key="selected_target_scopes",
        )
        shadow_carbon_price = st.slider(
            "Shadow Carbon Price (INR/ton)",
            min_value=0,
            max_value=5_000,
            value=DEFAULT_SHADOW_CARBON_PRICE,
            step=100,
        )
        include_probabilistic_scope3 = st.toggle(
            "Use Monte Carlo Scope 3 estimates where not disclosed",
            value=DEFAULT_INCLUDE_SCOPE3_MONTE_CARLO,
        )

    policy_pool_df = policies_df[
        policies_df["Category"].isin(selected_categories)
        & policies_df["Target_Scope"].isin(selected_target_scopes)
    ].copy()
    policy_pool_names = policy_pool_df["Name"].tolist()
    sync_multiselect_state("active_policy_names", policy_pool_names, policy_pool_names)

    with st.sidebar:
        active_policy_names = st.multiselect(
            "Active Policies",
            policy_pool_names,
            key="active_policy_names",
        )

    try:
        filtered_company_emissions_df = apply_company_filters(
            company_emissions_df=company_emissions_df,
            selected_sector=selected_sector,
        )
        active_policies_df = apply_policy_filters(
            policies_df=policies_df,
            selected_categories=selected_categories,
            selected_target_scopes=selected_target_scopes,
            active_policy_names=active_policy_names,
        )
        projection_df = run_projection_model(
            company_emissions_df=filtered_company_emissions_df,
            policies_df=active_policies_df,
            shadow_carbon_price=shadow_carbon_price,
            include_probabilistic_scope3=include_probabilistic_scope3,
        )
        kpis = calculate_dashboard_kpis(
            projection_df=projection_df,
            active_policies_df=active_policies_df,
        )
        top_emitters_df = build_top_emitters_frame(projection_df, top_n=20)
        simulator_df = build_policy_impact_table(projection_df)
        sector_summary_df = build_sector_risk_summary(projection_df)
        policy_mix_df = summarize_active_policy_mix(active_policies_df)
        policy_impact_df = build_active_policy_impact_summary(
            filtered_company_emissions_df,
            active_policies_df,
            include_probabilistic_scope3=include_probabilistic_scope3,
        )
        data_quality_df = build_data_quality_summary(projection_df)
        filtered_facility_locations_df = facility_locations_df[
            facility_locations_df["Ticker"].isin(projection_df["Ticker"].unique())
        ].copy()
        map_df = build_map_facility_frame(
            facility_locations_df=filtered_facility_locations_df,
            projection_df=projection_df,
        )
        state_summary_df = build_state_facility_summary(map_df)
    except Exception:
        st.error("The source-backed scenario engine could not complete this run.")
        st.info("Try adjusting the filters or reseeding the database.")
        return

    render_header(
        universe_count=int(projection_df["Ticker"].nunique()),
        active_policy_count=int(kpis["active_policy_count"]),
    )

    metric_columns = st.columns(4)
    metric_columns[0].metric(
        "Verified Coverage",
        f"{int(kpis['verified_company_count'])}/{int(projection_df['Ticker'].nunique())}",
        delta=f"{int(kpis['full_scope3_count'])} with full Scope 3",
    )
    metric_columns[1].metric(
        "Tracked Emissions",
        format_mtco2e(float(kpis["total_emissions"])),
        delta=(
            f"{int(kpis['probabilistic_scope3_count'])} Monte Carlo Scope 3"
            if include_probabilistic_scope3
            else "Official disclosures only"
        ),
    )
    metric_columns[2].metric(
        "Modeled Annual Impact",
        format_inr_cr(float(kpis["annual_liability"])),
        delta=f"Rs {shadow_carbon_price:,}/ton shadow price",
    )
    metric_columns[3].metric(
        "Worst Market Cap Hit",
        (
            f"{float(kpis['worst_hit_pct']):+.1f}%"
            if pd.notna(kpis["worst_hit_pct"])
            else "N/A"
        ),
        delta=str(kpis["worst_hit_company"]),
    )

    overview_tab, emissions_tab, simulator_tab, policies_tab, map_tab, resources_tab, help_tab = st.tabs(
        [
            "Overview",
            "Emissions Ledger",
            "Monte Carlo Simulator",
            "Active Policies",
            "India Operations Map",
            "Resources",
            "How To Use",
        ]
    )

    with overview_tab:
        left_col, right_col = st.columns([1.7, 1.0], gap="large")
        with left_col:
            st.markdown("### Verified Emissions vs Modeled Impact")
            st.caption(
                "Only companies with verified Scope 1 and Scope 2 disclosure are shown "
                "in the valuation matrix."
            )
            render_plotly_chart(
                build_policy_impact_matrix(projection_df),
                key="overview_policy_matrix",
            )
        with right_col:
            st.markdown(
                """
                <div class="surface-card">
                    <div class="surface-label">Data Integrity</div>
                    <div class="surface-title">What changed</div>
                    <p class="surface-copy">
                        Synthetic emissions have been removed from the verified layer.
                        Companies without sourced disclosures now stay explicitly marked
                        as unavailable instead of being backfilled with fake values.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)
            st.dataframe(
                data_quality_df,
                use_container_width=True,
                hide_index=True,
                column_config={"Companies": st.column_config.NumberColumn(format="%d")},
            )
            st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)
            st.dataframe(
                sector_summary_df.rename(
                    columns={
                        "Total_Emissions_MTCO2e": "Total Emissions",
                        "Annual_Carbon_Liability_INR_Cr": "Annual Impact (INR Cr)",
                        "Projected_Market_Cap_Hit_Pct": "Avg Market Cap Hit (%)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Companies": st.column_config.NumberColumn(format="%d"),
                    "Total Emissions": st.column_config.NumberColumn(format="%.0f"),
                    "Annual Impact (INR Cr)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "Avg Market Cap Hit (%)": st.column_config.NumberColumn(
                        format="%.2f"
                    ),
                },
            )

    with emissions_tab:
        left_col, right_col = st.columns([2.0, 1.0], gap="large")
        with left_col:
            st.markdown("### Scope 1-2-3 Emissions Ledger")
            st.caption(
                "The chart ranks the largest verified emitters in the current filtered universe."
            )
            render_plotly_chart(
                build_emissions_ledger_chart(top_emitters_df),
                key="emissions_ledger_chart",
            )
        with right_col:
            st.markdown(
                """
                <div class="surface-card">
                    <div class="surface-label">Provenance</div>
                    <div class="surface-title">Verified first, modeled second</div>
                    <p class="surface-copy">
                        This page prioritizes company-reported emissions from official
                        reports. Monte Carlo estimation is optional and only applies to
                        missing Scope 3 values when you explicitly turn it on.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)
            st.dataframe(
                policy_mix_df.rename(
                    columns={
                        "Modeled_Cost_Signal_INR_Per_Ton": "Modeled Cost Signal (INR/t)",
                        "Official_Subsidy_Outlay_INR_Cr": "Official Support (INR Cr)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Policies": st.column_config.NumberColumn(format="%d"),
                    "Modeled Cost Signal (INR/t)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "Official Support (INR Cr)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                },
            )

        st.markdown("### Top Verified Emitters")
        st.dataframe(
            top_emitters_df[
                [
                    "Company_Name",
                    "Sector",
                    "Reporting_Period",
                    "Data_Status",
                    "Scope_1_MTCO2e",
                    "Scope_2_MTCO2e",
                    "Scope_3_MTCO2e",
                    "Source_Name",
                    "Total_Emissions_MTCO2e",
                ]
            ],
            use_container_width=True,
            hide_index=True,
            column_config={
                "Company_Name": st.column_config.TextColumn("Company"),
                "Scope_1_MTCO2e": st.column_config.NumberColumn("Scope 1", format="%.0f"),
                "Scope_2_MTCO2e": st.column_config.NumberColumn("Scope 2", format="%.0f"),
                "Scope_3_MTCO2e": st.column_config.NumberColumn("Scope 3", format="%.0f"),
                "Total_Emissions_MTCO2e": st.column_config.NumberColumn(
                    "Total Emissions",
                    format="%.0f",
                ),
            },
        )

    with simulator_tab:
        st.markdown("### Scenario Stress Table")
        st.caption(
            "P10 / P50 / P90 show the Monte Carlo range around the five-year impact. "
            "The underlying emissions remain sourced from official disclosures."
        )
        st.dataframe(
            build_simulator_display_frame(simulator_df),
            use_container_width=True,
            hide_index=True,
            column_config=simulator_column_config(),
        )

    with policies_tab:
        left_col, right_col = st.columns([1.8, 1.0], gap="large")
        with left_col:
            st.markdown("### Active Policy Impact")
            st.caption(
                "These bars show stand-alone modeled impact under the currently selected "
                "policy set. They are scenario outputs, not statutory tax liabilities."
            )
            render_plotly_chart(
                build_active_policy_impact_chart(policy_impact_df),
                key="active_policy_impact_chart",
            )
        with right_col:
            st.markdown(
                """
                <div class="surface-card">
                    <div class="surface-label">Policy framing</div>
                    <div class="surface-title">Official facts vs model coefficients</div>
                    <p class="surface-copy">
                        Each policy entry preserves its official source. Where the public
                        policy does not provide a fixed INR-per-ton number, the app uses
                        a clearly labeled modeled cost signal for scenario analysis.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)
            st.dataframe(
                build_policy_impact_display_frame(policy_impact_df)[
                    [
                        "Policy",
                        "Direction",
                        "Eligible Companies",
                        "Annual Impact (INR Cr)",
                        "Five-Year Impact (INR Cr)",
                    ]
                ]
                if not policy_impact_df.empty
                else pd.DataFrame(
                    columns=[
                        "Policy",
                        "Direction",
                        "Eligible Companies",
                        "Annual Impact (INR Cr)",
                        "Five-Year Impact (INR Cr)",
                    ]
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Eligible Companies": st.column_config.NumberColumn(format="%d"),
                    "Annual Impact (INR Cr)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "Five-Year Impact (INR Cr)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                },
            )
        st.markdown("### Brief Notes On Each Active Policy")
        render_policy_explainers(active_policies_df, policy_impact_df)

    with map_tab:
        st.markdown("### India Operations & Refinery Map")
        st.caption(
            "The state layer shows mapped facilities and linked company emissions for companies with assets in each state. "
            "Facility markers use official company location references and city-centroid coordinates."
        )
        map_metrics = st.columns(3)
        map_metrics[0].metric(
            "Mapped Facilities",
            f"{int(map_df['Location_ID'].nunique())}" if not map_df.empty else "0",
            delta=f"{int(map_df['Ticker'].nunique()) if not map_df.empty else 0} companies",
        )
        map_metrics[1].metric(
            "States With Assets",
            f"{int(state_summary_df['State'].nunique())}" if not state_summary_df.empty else "0",
            delta="Current filtered universe",
        )
        map_metrics[2].metric(
            "Mapped Refineries",
            f"{int(state_summary_df['Refinery_Count'].sum())}" if not state_summary_df.empty else "0",
            delta="Hover any state for details",
        )
        render_plotly_chart(
            build_india_state_impact_map(state_summary_df, map_df),
            key="india_state_impact_map",
        )
        state_focus_options = ["All"] + state_summary_df["State"].tolist()
        selected_map_state = st.selectbox(
            "Focus state",
            state_focus_options,
            index=0,
        )
        if selected_map_state == "All":
            focused_state_df = state_summary_df.copy()
            focused_facility_df = map_df.copy()
        else:
            focused_state_df = state_summary_df[
                state_summary_df["State"] == selected_map_state
            ].copy()
            focused_facility_df = map_df[
                map_df["State_Normalized"] == selected_map_state
            ].copy()

        state_left, state_right = st.columns([0.95, 1.45], gap="large")
        with state_left:
            st.markdown("### State Summary")
            st.dataframe(
                focused_state_df.rename(
                    columns={
                        "Tracked_Company_Emissions_MTCO2e": "Linked Company Emissions",
                        "Mapped_Facilities": "Facilities",
                        "Mapped_Companies": "Companies",
                        "Refinery_Count": "Refineries",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Linked Company Emissions": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "Facilities": st.column_config.NumberColumn(format="%d"),
                    "Companies": st.column_config.NumberColumn(format="%d"),
                    "Refineries": st.column_config.NumberColumn(format="%d"),
                },
            )
        with state_right:
            st.markdown("### Facility Inventory")
            st.dataframe(
                focused_facility_df[
                    [
                        "Company_Name",
                        "Facility_Name",
                        "City",
                        "State_Normalized",
                        "Site_Type",
                        "Reporting_Period",
                        "Total_Emissions_MTCO2e",
                        "Data_Status",
                        "Source_Name_Facility",
                        "Source_URL",
                    ]
                ].rename(
                    columns={
                        "Company_Name": "Company",
                        "State_Normalized": "State",
                        "Total_Emissions_MTCO2e": "Linked Company Emissions",
                        "Source_Name_Facility": "Facility Source",
                        "Source_URL": "URL",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Linked Company Emissions": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "URL": st.column_config.LinkColumn("URL"),
                },
            )
        st.caption(
            "Linked company emissions are company-level reported totals attached to states where mapped assets exist. "
            "They are not plant-level inventories and should not be read as official state greenhouse-gas inventories."
        )

    with resources_tab:
        render_resources_page(emissions_sources_df, policies_df, facility_locations_df)

    with help_tab:
        st.markdown("### How To Use This Website")
        render_how_to_use()


if __name__ == "__main__":
    main()
