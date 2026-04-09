from __future__ import annotations

from datetime import date
from typing import Sequence

import pandas as pd
import streamlit as st

from climate_tracker.analytics import (
    apply_company_filters,
    apply_policy_filters,
    build_active_policy_impact_summary,
    build_policy_impact_table,
    build_sector_risk_summary,
    build_top_emitters_frame,
    calculate_dashboard_kpis,
    run_projection_model,
    summarize_active_policy_mix,
)
from climate_tracker.charts import (
    build_active_policy_impact_chart,
    build_emissions_ledger_chart,
    build_policy_impact_matrix,
)
from climate_tracker.config import (
    DB_PATH,
    DEFAULT_EMISSIONS_YEAR,
    DEFAULT_SHADOW_CARBON_PRICE,
    POLICY_CATEGORY_ORDER,
    POLICY_DESCRIPTIONS,
)
from climate_tracker.database import (
    get_available_emissions_years,
    get_company_emissions_view,
    get_policies_dataframe,
    init_database,
)


PAGE_TITLE = "Indian Climate Policy Impact on Equity Valuations"
PAGE_CREDIT = "A project by Samarth Raman"
PAGE_DESCRIPTION = (
    "Stress-test India's listed large-cap universe against policy risk, Scope 1-2-3 "
    "emissions, and projected five-year valuation sensitivity."
)
TARGET_SCOPE_OPTIONS = ["Scope 1", "Scope 2", "Scope 3", "All"]
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


st.set_page_config(
    page_title=PAGE_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Apply a cleaner, more premium visual system."""
    st.markdown(
        """
        <style>
            #MainMenu, footer, header, [data-testid="stToolbar"] {
                visibility: hidden;
                display: none;
            }

            .stApp {
                background: linear-gradient(180deg, #f7f8f7 0%, #eef2f1 100%);
                color: #0f172a;
            }

            html, body, [class*="css"] {
                font-family: "Avenir Next", "Segoe UI", sans-serif;
            }

            .block-container {
                padding-top: 1.6rem;
                padding-bottom: 2rem;
                max-width: 94rem;
            }

            [data-testid="stSidebar"] {
                background: rgba(255, 255, 255, 0.97);
                border-right: 1px solid rgba(15, 23, 42, 0.06);
            }

            [data-testid="stMetric"] {
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid rgba(15, 23, 42, 0.06);
                padding: 0.9rem 1rem;
                border-radius: 18px;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
            }

            .page-header {
                padding: 0.15rem 0 1rem;
                margin-bottom: 1rem;
                border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            }

            .page-title {
                margin: 0;
                font-size: 2.5rem;
                line-height: 1.04;
                font-weight: 700;
                letter-spacing: -0.03em;
                color: #0f172a;
            }

            .page-credit {
                margin: 0.3rem 0 0;
                color: #6b7280;
                font-size: 0.96rem;
                font-weight: 500;
            }

            .page-description {
                margin: 0.7rem 0 0;
                max-width: 60rem;
                color: #475569;
                font-size: 1rem;
                line-height: 1.55;
            }

            .info-card {
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 18px;
                padding: 1rem 1.05rem;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
                height: 100%;
            }

            .info-label {
                color: #64748b;
                font-size: 0.74rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.35rem;
            }

            .info-title {
                color: #0f172a;
                font-size: 1.05rem;
                font-weight: 700;
                margin-bottom: 0.35rem;
            }

            .info-copy {
                color: #475569;
                font-size: 0.92rem;
                line-height: 1.5;
                margin: 0;
            }

            .howto-card {
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 18px;
                padding: 1rem 1.05rem;
                min-height: 176px;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
            }

            .howto-step {
                color: #0f766e;
                font-size: 0.8rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.35rem;
            }

            .stTabs [data-baseweb="tab-list"] {
                gap: 0.55rem;
                margin-top: 0.2rem;
            }

            .stTabs [data-baseweb="tab"] {
                background: rgba(255, 255, 255, 0.9);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 999px;
                padding: 0.55rem 0.95rem;
                height: 2.75rem;
            }

            .stTabs [aria-selected="true"] {
                background: #0f172a;
                color: #ffffff;
                box-shadow: 0 8px 18px rgba(15, 23, 42, 0.16);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_inr_cr(value: float) -> str:
    """Format a number in INR crore."""
    return f"Rs {value:,.0f} Cr"


def format_signed_inr_cr(value: float) -> str:
    """Format a signed number in INR crore."""
    return f"{value:+,.0f} Cr"


def format_mtco2e(value: float) -> str:
    """Format emissions in million tonnes."""
    return f"{value / 1_000_000:,.2f} MtCO2e"


def sync_multiselect_state(
    key: str,
    options: Sequence[str],
    default_values: Sequence[str],
) -> None:
    """Keep dynamic multiselect state valid when the option list changes."""
    available_options = list(options)
    fallback_values = [value for value in default_values if value in available_options]
    current_values = st.session_state.get(key, fallback_values)
    current_values = [value for value in current_values if value in available_options]

    if not current_values and fallback_values:
        current_values = fallback_values

    st.session_state[key] = current_values


def finalize_plotly_figure(figure):
    """Enforce clean margins, transparent backgrounds, and gridless axes."""
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=12, t=24, b=12),
    )
    figure.update_xaxes(showgrid=False, zeroline=False)
    figure.update_yaxes(showgrid=False, zeroline=False)
    return figure


def render_plotly_chart(figure, key: str) -> None:
    """Safely render a Plotly figure."""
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
    """Render the app header."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{PAGE_TITLE}</h1>
            <p class="page-credit">{PAGE_CREDIT}</p>
            <p class="page-description">
                {PAGE_DESCRIPTION} Snapshot date: {date.today().isoformat()} |
                Universe in view: {universe_count} companies | Active policies:
                {active_policy_count}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_simulator_display_frame(simulator_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare a cleaner simulator table."""
    display_df = simulator_df.copy()
    display_df["Scope 3 Status"] = display_df["Scope_3_Estimated"].map(
        {True: "Estimated", False: "Reported"}
    )
    display_df = display_df.rename(
        columns={
            "Company_Name": "Company",
            "Market_Cap": "Market Cap (INR Cr)",
            "Scope_1_MTCO2e": "Scope 1",
            "Scope_2_MTCO2e": "Scope 2",
            "Scope_3_MTCO2e": "Scope 3",
            "Total_Emissions_MTCO2e": "Total Emissions",
            "Annual_Carbon_Liability_INR_Cr": "Annual Liability (INR Cr)",
            "Green_Subsidy_Boost_INR_Cr": "Green Subsidy (INR Cr)",
            "Projected_Five_Year_Financial_Impact_INR_Cr": (
                "Five-Year Impact (INR Cr)"
            ),
            "Projected_Market_Cap_Hit_Pct": "Market Cap Hit (%)",
            "Projected_Market_Cap_Impact_INR_Cr": "Market Cap Impact (INR Cr)",
            "Triggered_Policy_Count": "Triggered Policies",
        }
    )
    return display_df[
        [
            "Company",
            "Ticker",
            "Sector",
            "Market Cap (INR Cr)",
            "Scope 1",
            "Scope 2",
            "Scope 3",
            "Scope 3 Status",
            "Total Emissions",
            "Annual Liability (INR Cr)",
            "Green Subsidy (INR Cr)",
            "Five-Year Impact (INR Cr)",
            "Market Cap Hit (%)",
            "Market Cap Impact (INR Cr)",
            "Triggered Policies",
        ]
    ].reset_index(drop=True)


def simulator_column_config() -> dict[str, st.column_config.Column]:
    """Column configuration for the simulator table."""
    return {
        "Market Cap (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Scope 1": st.column_config.NumberColumn(format="%.0f"),
        "Scope 2": st.column_config.NumberColumn(format="%.0f"),
        "Scope 3": st.column_config.NumberColumn(format="%.0f"),
        "Total Emissions": st.column_config.NumberColumn(format="%.0f"),
        "Annual Liability (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Green Subsidy (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Five-Year Impact (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Market Cap Hit (%)": st.column_config.NumberColumn(format="%.2f"),
        "Market Cap Impact (INR Cr)": st.column_config.NumberColumn(format="%.0f"),
        "Triggered Policies": st.column_config.NumberColumn(format="%d"),
    }


def build_policy_impact_display_frame(policy_impact_df: pd.DataFrame) -> pd.DataFrame:
    """Rename policy impact columns for display."""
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
    """Render plain-English descriptions for the active policies."""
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
        name = str(policy_row["Name"])
        policy_copy = POLICY_DESCRIPTIONS.get(
            name,
            {
                "brief": "A climate policy used in the current scenario.",
                "impact": "Its effect is estimated through the model's emissions and valuation engine.",
            },
        )
        impact_row = impact_lookup.get(policy_id, {})
        with st.expander(f"{name} ({int(policy_row['Year'])})", expanded=False):
            st.markdown(f"**What it is:** {policy_copy['brief']}")
            st.markdown(f"**Modeled impact:** {policy_copy['impact']}")
            details_left, details_mid, details_right = st.columns(3)
            details_left.metric(
                "Annual Effect",
                format_signed_inr_cr(float(impact_row.get("Annual_Impact_INR_Cr", 0.0))),
                delta=str(impact_row.get("Direction", "Neutral")),
            )
            details_mid.metric(
                "Five-Year Effect",
                format_signed_inr_cr(
                    float(impact_row.get("Five_Year_Impact_INR_Cr", 0.0))
                ),
                delta=f'{int(impact_row.get("Eligible_Companies", 0))} companies',
            )
            details_right.metric(
                "Market Cap Effect",
                format_signed_inr_cr(
                    float(impact_row.get("Projected_Market_Cap_Impact_INR_Cr", 0.0))
                ),
                delta=str(policy_row["Target_Scope"]),
            )
            st.caption(
                f"Category: {policy_row['Category']} | "
                f"Affected sectors: {policy_row['Affected_Sectors']}"
            )


def render_how_to_use() -> None:
    """Render the usage guide."""
    howto_columns = st.columns(3, gap="large")
    howto_columns[0].markdown(
        """
        <div class="howto-card">
            <div class="howto-step">1. Set The Scenario</div>
            <div class="info-title">Use the sidebar filters first</div>
            <p class="info-copy">
                Choose the emissions year, sector, active policy categories, target
                scopes, and shadow carbon price. The whole dashboard updates from
                those assumptions.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    howto_columns[1].markdown(
        """
        <div class="howto-card">
            <div class="howto-step">2. Read The Risk</div>
            <div class="info-title">Start with emissions and liability</div>
            <p class="info-copy">
                The ledger shows who emits the most, the simulator shows who is most
                exposed financially, and the matrix helps spot large emitters with
                disproportionate valuation risk.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    howto_columns[2].markdown(
        """
        <div class="howto-card">
            <div class="howto-step">3. Interpret Carefully</div>
            <div class="info-title">Use the numbers directionally</div>
            <p class="info-copy">
                The emissions data is a BRSR-style proxy dataset, not audited company
                disclosure. Scope 3 values are either modeled directly or estimated
                using sector multipliers when disclosure is missing.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Reading The Outputs")
    st.markdown(
        """
        - `Annual Carbon Liability` is the near-term modeled cost burden from active policies plus the shadow carbon price.
        - `Five-Year Impact` rolls that annual effect forward over the projection horizon and nets supportive subsidies.
        - `Market Cap Hit (%)` is an implied valuation sensitivity derived from the projected EBITDA shock by sector.
        - `Tailwind` in the policy views means the modeled effect is supportive rather than punitive.
        - `Scope 3 Estimated` means the app used a sector fallback because a proxy reported value was not available.
        """
    )

    st.markdown("### Why Reliance Looked Too High Before")
    st.info(
        "The earlier mock generator scaled Scope 3 too aggressively for very large "
        "energy and auto names. This version uses tighter sector multipliers plus "
        "company-level overrides for obvious heavy emitters, so the numbers are more "
        "directionally realistic."
    )


def main() -> None:
    """Render the Indian climate-policy equity valuation app."""
    inject_custom_css()

    try:
        init_database(str(DB_PATH))
        available_years = get_available_emissions_years(str(DB_PATH))
        policies_df = get_policies_dataframe(str(DB_PATH))
    except Exception:
        st.error("The application could not initialize its database connection.")
        st.info("Run `python3 seed_db.py --force` and refresh the app.")
        return

    if not available_years:
        st.error("No emissions reporting years are available in the database.")
        return

    if policies_df.empty:
        st.error("No climate policies were found in the database.")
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
        )
    except Exception:
        st.error("The financial projection engine could not complete this scenario.")
        st.info("Try adjusting the filters or reseeding the database.")
        return

    if projection_df.empty:
        st.warning(
            "No companies are available for the current sector filter. Adjust the "
            "sidebar controls to restore coverage."
        )
        return

    render_header(
        universe_count=int(projection_df["Ticker"].nunique()),
        active_policy_count=int(kpis["active_policy_count"]),
    )

    metric_columns = st.columns(4)
    metric_columns[0].metric(
        "Tracked Emissions",
        format_mtco2e(float(kpis["total_emissions"])),
        delta=f'{int(kpis["scope3_estimated_count"])} Scope 3 estimates',
    )
    metric_columns[1].metric(
        "Annual Carbon Liability",
        format_inr_cr(float(kpis["annual_liability"])),
        delta=f'Rs {shadow_carbon_price:,}/ton shadow price',
    )
    metric_columns[2].metric(
        "Five-Year Net Impact",
        format_inr_cr(float(kpis["five_year_impact"])),
        delta=f'{int(kpis["active_policy_count"])} active policies',
    )
    metric_columns[3].metric(
        "Worst Market Cap Hit",
        f'{float(kpis["worst_hit_pct"]):+.1f}%',
        delta=str(kpis["worst_hit_company"]),
    )

    if active_policies_df.empty and shadow_carbon_price == 0:
        st.info(
            "No active policies and no shadow carbon price are currently applied, "
            "so the simulator is showing a neutral baseline."
        )

    (
        emissions_tab,
        simulator_tab,
        matrix_tab,
        policies_tab,
        help_tab,
    ) = st.tabs(
        [
            "Emissions Ledger",
            "Financial Shock Simulator",
            "Policy Impact Matrix",
            "Active Policies",
            "How To Use",
        ]
    )

    with emissions_tab:
        left_column, right_column = st.columns([2.0, 1.05], gap="large")

        with left_column:
            st.markdown("### Scope 1-2-3 Emissions Ledger")
            st.caption(
                "The chart below highlights the 20 heaviest emitters in the visible "
                "universe and shows how their emissions split across Scope 1, 2, and 3."
            )
            render_plotly_chart(
                build_emissions_ledger_chart(top_emitters_df),
                key="emissions_ledger_chart",
            )

        with right_column:
            st.markdown(
                """
                <div class="info-card">
                    <div class="info-label">Methodology</div>
                    <div class="info-title">Why the numbers now look more realistic</div>
                    <p class="info-copy">
                        This version uses tighter sector multipliers and company-level
                        overrides for obvious heavy emitters such as Reliance, ONGC,
                        Coal India, and major auto OEMs. Scope 3 is still a proxy, but
                        it is no longer scaled as aggressively for very large companies.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

            if policy_mix_df.empty:
                st.info("No active policies are selected.")
            else:
                st.dataframe(
                    policy_mix_df.rename(
                        columns={
                            "Carbon_Tax_INR_Per_Ton": "Carbon Tax (INR/ton)",
                            "Green_Subsidy_INR_Cr": "Green Subsidy (INR Cr)",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Policies": st.column_config.NumberColumn(format="%d"),
                        "Carbon Tax (INR/ton)": st.column_config.NumberColumn(
                            format="%.0f"
                        ),
                        "Green Subsidy (INR Cr)": st.column_config.NumberColumn(
                            format="%.0f"
                        ),
                    },
                )

        st.markdown("### Top Emitters Snapshot")
        st.dataframe(
            top_emitters_df[
                [
                    "Company_Name",
                    "Sector",
                    "Scope_1_MTCO2e",
                    "Scope_2_MTCO2e",
                    "Scope_3_MTCO2e",
                    "Scope_3_Estimated",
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
                "Scope_3_Estimated": st.column_config.CheckboxColumn(
                    "Scope 3 Estimated"
                ),
                "Total_Emissions_MTCO2e": st.column_config.NumberColumn(
                    "Total Emissions",
                    format="%.0f",
                ),
            },
        )

    with simulator_tab:
        st.markdown("### Carbon Liability Shock Table")
        st.caption(
            "A company-level view of annual liability, five-year net impact, and "
            "implied market-cap sensitivity under the current scenario."
        )
        st.dataframe(
            build_simulator_display_frame(simulator_df),
            use_container_width=True,
            hide_index=True,
            column_config=simulator_column_config(),
        )

    with matrix_tab:
        matrix_left, matrix_right = st.columns([2.05, 1.0], gap="large")

        with matrix_left:
            st.markdown("### Emissions vs Financial Impact")
            st.caption(
                "Bubble size reflects market cap. Higher points imply larger modeled "
                "five-year financial stress under the selected policies."
            )
            render_plotly_chart(
                build_policy_impact_matrix(projection_df),
                key="policy_impact_matrix_chart",
            )

        with matrix_right:
            st.markdown(
                """
                <div class="info-card">
                    <div class="info-label">Sector Lens</div>
                    <div class="info-title">Average Risk By Sector</div>
                    <p class="info-copy">
                        Use this table to compare where emissions, annual liability,
                        and average valuation sensitivity are clustering in the
                        currently selected universe.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
            st.dataframe(
                sector_summary_df.rename(
                    columns={
                        "Annual_Carbon_Liability_INR_Cr": "Annual Liability (INR Cr)",
                        "Projected_Market_Cap_Hit_Pct": "Avg Market Cap Hit (%)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Companies": st.column_config.NumberColumn(format="%d"),
                    "Total_Emissions_MTCO2e": st.column_config.NumberColumn(
                        "Total Emissions",
                        format="%.0f",
                    ),
                    "Annual Liability (INR Cr)": st.column_config.NumberColumn(
                        format="%.0f"
                    ),
                    "Avg Market Cap Hit (%)": st.column_config.NumberColumn(
                        format="%.2f"
                    ),
                },
            )

    with policies_tab:
        policies_left, policies_right = st.columns([1.7, 1.1], gap="large")

        with policies_left:
            st.markdown("### Active Policy Impact")
            st.caption(
                "Each bar shows the stand-alone modeled five-year effect of a single "
                "active policy on the visible company universe."
            )
            render_plotly_chart(
                build_active_policy_impact_chart(policy_impact_df),
                key="active_policy_impact_chart",
            )

        with policies_right:
            st.markdown(
                """
                <div class="info-card">
                    <div class="info-label">Interpretation</div>
                    <div class="info-title">Headwind vs Tailwind</div>
                    <p class="info-copy">
                        Positive values are modeled headwinds, meaning they add cost or
                        valuation pressure. Negative values are modeled tailwinds,
                        meaning subsidies or transition support dominate.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
            if policy_impact_df.empty:
                st.info("No active policies are selected.")
            else:
                st.dataframe(
                    build_policy_impact_display_frame(policy_impact_df)[
                        [
                            "Policy",
                            "Direction",
                            "Eligible Companies",
                            "Annual Impact (INR Cr)",
                            "Five-Year Impact (INR Cr)",
                        ]
                    ],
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

    with help_tab:
        st.markdown("### How To Use This Website")
        render_how_to_use()


if __name__ == "__main__":
    main()
