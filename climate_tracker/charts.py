from __future__ import annotations

import json
from copy import deepcopy

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from climate_tracker.config import (
    INDIA_STATE_NAME_ALIASES,
    PRIMARY_INDIA_MAP_PATH,
    SCOPE_COLORS,
    SCOPE_LABEL_MAP,
    SECTOR_COLORS,
    SUPPLEMENTAL_INDIA_MAP_PATH,
)


def _apply_base_layout(figure: go.Figure, height: int | None = None) -> go.Figure:
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=16, r=16, t=28, b=16),
        font=dict(family="Avenir Next, Segoe UI, sans-serif", color="#0f172a"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
        ),
        transition=dict(duration=450, easing="cubic-in-out"),
        hoverlabel=dict(
            bgcolor="rgba(15,23,42,0.96)",
            font=dict(color="#f8fafc", family="Avenir Next, Segoe UI, sans-serif"),
            bordercolor="rgba(255,255,255,0.14)",
        ),
    )
    if height is not None:
        figure.update_layout(height=height)
    return figure


def build_emissions_ledger_chart(top_emitters_df: pd.DataFrame) -> go.Figure:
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

    figure = px.bar(
        scope_chart_df,
        x="Company_Name",
        y="Emissions_MTCO2e",
        color="Scope",
        category_orders={"Scope": ["Scope 1", "Scope 2", "Scope 3"]},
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
    modeled_df = projection_df[projection_df["Has_Reported_Core"]].copy()
    if modeled_df.empty:
        return _apply_base_layout(go.Figure(), height=560)

    figure = px.scatter(
        modeled_df,
        x="Total_Emissions_MTCO2e",
        y="Projected_Five_Year_Financial_Impact_INR_Cr",
        size="Market_Cap",
        color="Sector",
        color_discrete_map=SECTOR_COLORS,
        hover_name="Company_Name",
        hover_data={
            "Ticker": True,
            "Reporting_Period": True,
            "Total_Emissions_MTCO2e": ":,.0f",
            "Projected_Five_Year_Financial_Impact_INR_Cr": ":,.0f",
            "Annual_Carbon_Liability_INR_Cr": ":,.0f",
            "Projected_Market_Cap_Hit_Pct": ":.2f",
            "Market_Cap": ":,.0f",
            "Sector": True,
        },
    )
    figure.update_traces(
        marker=dict(opacity=0.84, line=dict(color="rgba(255,255,255,0.95)", width=1))
    )
    figure.update_xaxes(title="Total Emissions (tCO2e)", showgrid=False, zeroline=False)
    figure.update_yaxes(
        title="Modeled Five-Year Financial Impact (INR Cr)",
        showgrid=False,
        zeroline=False,
    )
    return _apply_base_layout(figure, height=560)


def build_active_policy_impact_chart(policy_impact_df: pd.DataFrame) -> go.Figure:
    if policy_impact_df.empty:
        return _apply_base_layout(go.Figure(), height=540)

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
        title="Modeled Five-Year Impact (INR Cr)",
        showgrid=False,
        zeroline=False,
    )
    figure.update_yaxes(title=None, showgrid=False, zeroline=False)
    figure.update_layout(showlegend=False)
    return _apply_base_layout(figure, height=540)


@st.cache_data(show_spinner=False)
def _load_complete_india_geojson() -> dict:
    primary_geojson = json.loads(PRIMARY_INDIA_MAP_PATH.read_text())
    supplemental_geojson = json.loads(SUPPLEMENTAL_INDIA_MAP_PATH.read_text())

    feature_collection = {"type": "FeatureCollection", "features": []}
    existing_names: set[str] = set()

    for feature in primary_geojson.get("features", []):
        feature_copy = deepcopy(feature)
        state_name = str(feature_copy["properties"].get("NAME_1", ""))
        feature_copy["properties"]["NAME_1"] = INDIA_STATE_NAME_ALIASES.get(
            state_name,
            state_name,
        )
        feature_collection["features"].append(feature_copy)
        existing_names.add(feature_copy["properties"]["NAME_1"])

    if "Ladakh" not in existing_names:
        for feature in supplemental_geojson.get("features", []):
            if str(feature["properties"].get("NAME_1")) != "Ladakh":
                continue
            feature_copy = deepcopy(feature)
            feature_collection["features"].append(feature_copy)
            break

    return feature_collection


def build_india_state_impact_map(
    state_summary_df: pd.DataFrame,
    facility_df: pd.DataFrame,
) -> go.Figure:
    geojson = _load_complete_india_geojson()
    if state_summary_df.empty:
        figure = go.Figure()
        figure.update_geos(
            fitbounds="locations",
            visible=False,
            showcountries=False,
            bgcolor="rgba(0,0,0,0)",
        )
        return _apply_base_layout(figure, height=660)

    choropleth_df = state_summary_df.copy()
    choropleth_df["Color_Value"] = choropleth_df["Tracked_Company_Emissions_MTCO2e"].clip(
        lower=0.0
    )

    figure = px.choropleth(
        choropleth_df,
        geojson=geojson,
        locations="State",
        featureidkey="properties.NAME_1",
        color="Color_Value",
        color_continuous_scale=[
            [0.00, "#e2e8f0"],
            [0.45, "#a7f3d0"],
            [1.00, "#0f766e"],
        ],
        custom_data=[
            "Mapped_Facilities",
            "Mapped_Companies",
            "Refinery_Count",
            "Tracked_Company_Emissions_MTCO2e",
            "Facility_List",
            "Refinery_List",
        ],
    )
    figure.update_traces(
        marker_line_color="rgba(255,255,255,0.72)",
        marker_line_width=0.9,
        hovertemplate=(
            "<b>%{location}</b><br>"
            "Mapped facilities: %{customdata[0]}<br>"
            "Mapped companies: %{customdata[1]}<br>"
            "Refineries: %{customdata[2]}<br>"
            "Linked company emissions: %{customdata[3]:,.0f} tCO2e<br>"
            "Facilities:<br>%{customdata[4]}<br>"
            "Refineries:<br>%{customdata[5]}"
            "<extra></extra>"
        ),
    )

    if not facility_df.empty:
        marker_df = facility_df.copy()
        figure.add_trace(
            go.Scattergeo(
                lat=marker_df["Latitude"],
                lon=marker_df["Longitude"],
                mode="markers",
                text=marker_df["Facility_Name"],
                customdata=marker_df[
                    [
                        "Company_Name",
                        "City",
                        "State_Normalized",
                        "Site_Type",
                        "Total_Emissions_MTCO2e",
                        "Reporting_Period",
                        "Data_Status",
                    ]
                ],
                marker=dict(
                    size=marker_df["Marker_Size"],
                    color=marker_df["Sector"].map(SECTOR_COLORS).fillna("#334155"),
                    line=dict(color="rgba(255,255,255,0.94)", width=1.0),
                    opacity=0.92,
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Company: %{customdata[0]}<br>"
                    "City: %{customdata[1]}<br>"
                    "State: %{customdata[2]}<br>"
                    "Type: %{customdata[3]}<br>"
                    "Linked company emissions: %{customdata[4]:,.0f} tCO2e<br>"
                    "Reporting period: %{customdata[5]}<br>"
                    "Data status: %{customdata[6]}"
                    "<extra></extra>"
                ),
                showlegend=False,
            )
        )

    figure.update_geos(
        fitbounds="locations",
        visible=False,
        showcountries=False,
        showcoastlines=False,
        showland=True,
        landcolor="rgba(255,255,255,0.18)",
        bgcolor="rgba(0,0,0,0)",
    )
    figure.update_layout(
        coloraxis_colorbar=dict(
            title="Linked company emissions (tCO2e)",
            thickness=14,
            len=0.64,
        )
    )
    return _apply_base_layout(figure, height=660)
