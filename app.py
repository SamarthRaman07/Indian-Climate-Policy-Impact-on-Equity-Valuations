from __future__ import annotations

from datetime import date
from typing import Sequence

import pandas as pd
import streamlit as st

from climate_tracker.analytics import (
    apply_company_filters,
    apply_policy_filters,
    build_policy_impact_table,
    build_sector_risk_summary,
    build_top_emitters_frame,
    calculate_dashboard_kpis,
    run_projection_model,
    summarize_active_policy_mix,
)
from climate_tracker.charts import (
    build_emissions_ledger_chart,
    build_policy_impact_matrix,
)
from climate_tracker.config import (
    DB_PATH,
    DEFAULT_EMISSIONS_YEAR,
    DEFAULT_SHADOW_CARBON_PRICE,
    POLICY_CATEGORY_ORDER,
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
    "Stress-test India's large-cap equity universe against Scope 1, 2, and 3 "
    "emissions, carbon pricing, and supportive climate-policy incentives."
)
TARGET_SCOPE_OPTIONS = ["Scope 1", "Scope 2", "Scope 3", "All"]
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


st.set_page_config(
    page_title=PAGE_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Apply a sleek, minimal premium-SaaS visual system."""
    st.markdown(
        """
        <style>
            #MainMenu, footer, header, [data-testid="stToolbar"] {
                visibility: hidden;
                display: none;
            }

            .stApp {
                background:
                    linear-gradient(180deg, #f5f7f6 0%, #eef2f1 100%);
                color: #0f172a;
            }

            html, body, [class*="css"] {
                font-family: "Avenir Next", "Segoe UI", sans-serif;
            }

            .block-container {
                padding-top: 1.75rem;
                padding-bottom: 2rem;
                max-width: 92rem;
            }

            [data-testid="stSidebar"] {
                background: rgba(255, 255, 255, 0.96);
                border-right: 1px solid rgba(15, 23, 42, 0.06);
            }

            [data-testid="stMetric"] {
                background: rgba(255, 255, 255, 0.92);
                border: 1px solid rgba(15, 23, 42, 0.06);
                padding: 0.9rem 1rem;
                border-radius: 18px;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
            }

            .page-header {
                padding: 0.1rem 0 1.2rem;
                margin-bottom: 1rem;
                border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            }

            .page-title {
                margin: 0;
                font-size: 2.45rem;
                line-height: 1.05;
                font-weight: 700;
                letter-spacing: -0.03em;
                color: #0f172a;
            }

            .page-credit {
                margin: 0.35rem 0 0;
                color: #64748b;
                font-size: 0.96rem;
                font-weight: 500;
            }

            .page-description {
                margin: 0.75rem 0 0;
                max-width: 58rem;
                color: #475569;
                font-size: 1rem;
                line-height: 1.55;
            }

            .info-card {
                background: rgba(255, 255, 255, 0.92);
                border: 1px solid rgba(15, 23, 42, 0.06);
                border-radius: 18px;
                padding: 1rem 1.05rem;
                box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
            }

            .info-label {
                color: #64748b;
                font-size: 0.76rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.35rem;
            }

            .info-title {
                color: #0f172a;
                font-size: 1.08rem;
                font-weight: 700;
                margin-bottom: 0.35rem;
            }

            .info-copy {
                color: #475569;
                font-size: 0.92rem;
                line-height: 1.5;
                margin: 0;
            }

            .stTabs [data-baseweb="tab-list"] {
                gap: 0.55rem;
                margin-top: 0.2rem;
            }

            .stTabs [data-baseweb="tab"] {
                background: rgba(255, 255, 255, 0.88);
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


def format_mtco2e(value: float) -> str:
    """Format emissions in million tonnes of CO2 equivalent."""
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
    """Safely render a Plotly figure without exposing runtime tracebacks."""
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
    """Render the page title, credit line, and compact context summary."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{PAGE_TITLE}</h1>
            <p class="page-credit">{PAGE_CREDIT}</p>
            <p class="page-description">
                {PAGE_DESCRIPTION}
                Snapshot date: {date.today().isoformat()} | Universe in view:
                {universe_count} companies | Active policy set: {active_policy_count}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_simulator_display_frame(simulator_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare a lean, presentation-ready simulator table."""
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


def main() -> None:
    """Render the emissions-led Indian climate policy application."""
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

    sync_multiselect_state(
        "active_policy_names",
        policy_pool_names,
        policy_pool_names,
    )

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
            "so the simulator represents a neutral baseline."
        )

    emissions_tab, simulator_tab, matrix_tab = st.tabs(
        [
            "Emissions Ledger",
            "Financial Shock Simulator",
            "Policy Impact Matrix",
        ]
    )

    with emissions_tab:
        left_column, right_column = st.columns([2.15, 1.0], gap="large")

        with left_column:
            st.markdown("### Scope 1-2-3 Emissions Ledger")
            st.caption(
                "Stacked emissions breakdown for the 20 heaviest emitters in the "
                "visible universe."
            )
            render_plotly_chart(
                build_emissions_ledger_chart(top_emitters_df),
                key="emissions_ledger_chart",
            )

        with right_column:
            st.markdown(
                """
                <div class="info-card">
                    <div class="info-label">Policy Mix</div>
                    <div class="info-title">Scenario Coverage</div>
                    <p class="info-copy">
                        The active policy stack below shows the balance of carbon
                        pricing pressure and supportive subsidy pools used in the
                        current scenario.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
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
            "A clean company-level view of annual liability, five-year impact, and "
            "projected market-cap sensitivity under the active scenario."
        )
        st.dataframe(
            build_simulator_display_frame(simulator_df),
            use_container_width=True,
            hide_index=True,
            column_config=simulator_column_config(),
        )

    with matrix_tab:
        matrix_left, matrix_right = st.columns([2.15, 1.0], gap="large")

        with matrix_left:
            st.markdown("### Emissions vs Financial Impact")
            st.caption(
                "Bubble size reflects market cap. Higher points indicate larger "
                "projected five-year INR impact."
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
                        A compact sector roll-up of emissions, annual carbon
                        liability, and average market-cap hit under the live scenario.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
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


if __name__ == "__main__":
    main()
