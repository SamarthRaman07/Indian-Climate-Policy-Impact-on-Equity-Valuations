from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from climate_tracker.config import SCOPE_COLORS, SCOPE_LABEL_MAP, SECTOR_COLORS


def _apply_base_layout(figure: go.Figure, height: int | None = None) -> go.Figure:
    """Apply the dashboard's visual language to Plotly figures."""
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=16, r=16, t=24, b=16),
        font=dict(family="Avenir Next, Segoe UI, sans-serif", color="#0f172a"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    if height is not None:
        figure.update_layout(height=height)
    return figure


def build_emissions_ledger_chart(top_emitters_df: pd.DataFrame) -> go.Figure:
    """Create the stacked emissions ledger for the heaviest emitters."""
    if top_emitters_df.empty:
        return _apply_base_layout(go.Figure(), height=540)

    ordered_df = top_emitters_df.sort_values("Total_Emissions_MTCO2e", ascending=False)
    scope_chart_df = ordered_df[
        ["Company_Name", "Scope_1_MTCO2e", "Scope_2_MTCO2e", "Scope_3_MTCO2e"]
    ].melt(
        id_vars="Company_Name",
        value_vars=["Scope_1_MTCO2e", "Scope_2_MTCO2e", "Scope_3_MTCO2e"],
        var_name="Scope",
        value_name="Emissions_MTCO2e",
    )
    scope_chart_df["Scope"] = scope_chart_df["Scope"].map(SCOPE_LABEL_MAP)
    scope_order = ["Scope 1", "Scope 2", "Scope 3"]

    figure = px.bar(
        scope_chart_df,
        x="Company_Name",
        y="Emissions_MTCO2e",
        color="Scope",
        category_orders={"Scope": scope_order},
        color_discrete_map=SCOPE_COLORS,
        custom_data=["Scope"],
    )
    figure.update_layout(barmode="stack")
    figure.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "%{customdata[0]}: %{y:,.0f} tCO2e<extra></extra>"
        )
    )
    figure.update_xaxes(title=None, showgrid=False, tickangle=-35)
    figure.update_yaxes(title="Emissions (tCO2e)", showgrid=False, zeroline=False)
    return _apply_base_layout(figure, height=560)


def build_policy_impact_matrix(projection_df: pd.DataFrame) -> go.Figure:
    """Create the emissions-versus-financial-impact scatter plot."""
    if projection_df.empty:
        return _apply_base_layout(go.Figure(), height=560)

    figure = px.scatter(
        projection_df,
        x="Total_Emissions_MTCO2e",
        y="Projected_Five_Year_Financial_Impact_INR_Cr",
        size="Market_Cap",
        color="Sector",
        color_discrete_map=SECTOR_COLORS,
        hover_name="Company_Name",
        hover_data={
            "Ticker": True,
            "Total_Emissions_MTCO2e": ":,.0f",
            "Projected_Five_Year_Financial_Impact_INR_Cr": ":,.0f",
            "Annual_Carbon_Liability_INR_Cr": ":,.0f",
            "Projected_Market_Cap_Hit_Pct": ":.2f",
            "Market_Cap": ":,.0f",
            "Sector": True,
        },
    )
    figure.update_traces(
        marker=dict(opacity=0.82, line=dict(color="rgba(255,255,255,0.9)", width=1))
    )
    figure.update_xaxes(title="Total Emissions (tCO2e)", showgrid=False, zeroline=False)
    figure.update_yaxes(
        title="Projected Five-Year Financial Impact (INR Cr)",
        showgrid=False,
        zeroline=False,
    )
    return _apply_base_layout(figure, height=560)


def build_active_policy_impact_chart(policy_impact_df: pd.DataFrame) -> go.Figure:
    """Plot modeled five-year impact for each active policy."""
    if policy_impact_df.empty:
        return _apply_base_layout(go.Figure(), height=560)

    ordered_df = policy_impact_df.sort_values(
        "Five_Year_Impact_INR_Cr",
        ascending=True,
    ).copy()
    ordered_df["Color"] = ordered_df["Direction"].map(
        {"Headwind": "#b91c1c", "Tailwind": "#0f766e"}
    )

    figure = go.Figure(
        go.Bar(
            x=ordered_df["Five_Year_Impact_INR_Cr"],
            y=ordered_df["Name"],
            orientation="h",
            marker=dict(color=ordered_df["Color"]),
            customdata=ordered_df[
                [
                    "Direction",
                    "Annual_Impact_INR_Cr",
                    "Projected_Market_Cap_Impact_INR_Cr",
                ]
            ],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Direction: %{customdata[0]}<br>"
                "Five-Year Impact: %{x:,.0f} Cr<br>"
                "Annual Impact: %{customdata[1]:,.0f} Cr<br>"
                "Projected Market Cap Impact: %{customdata[2]:,.0f} Cr"
                "<extra></extra>"
            ),
        )
    )
    figure.update_xaxes(
        title="Five-Year Financial Impact (INR Cr)",
        showgrid=False,
        zeroline=False,
    )
    figure.update_yaxes(title=None, showgrid=False, zeroline=False)
    figure.update_layout(showlegend=False)
    return _apply_base_layout(figure, height=560)
