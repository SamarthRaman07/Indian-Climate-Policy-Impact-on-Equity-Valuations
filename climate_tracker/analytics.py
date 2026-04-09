from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Sequence

import numpy as np
import pandas as pd
import streamlit as st

from climate_tracker.config import (
    CACHE_TTL_SECONDS,
    PROJECTION_HORIZON_YEARS,
    SECTOR_MODEL_ASSUMPTIONS,
    SECTOR_SCOPE3_MULTIPLIERS,
)


def _parse_sector_list(affected_sectors: str) -> set[str]:
    """Convert comma-separated sectors into a clean set."""
    return {sector.strip() for sector in affected_sectors.split(",") if sector.strip()}


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def apply_company_filters(
    company_emissions_df: pd.DataFrame,
    selected_sector: str,
) -> pd.DataFrame:
    """Apply the global sector filter to the company universe."""
    if selected_sector == "All":
        return company_emissions_df.copy().reset_index(drop=True)

    return (
        company_emissions_df[company_emissions_df["Sector"] == selected_sector]
        .copy()
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def apply_policy_filters(
    policies_df: pd.DataFrame,
    selected_categories: Sequence[str],
    selected_target_scopes: Sequence[str],
    active_policy_names: Sequence[str],
) -> pd.DataFrame:
    """Restrict the policy library to active dashboard selections."""
    filtered_df = policies_df.copy()

    if selected_categories:
        filtered_df = filtered_df[filtered_df["Category"].isin(list(selected_categories))]
    if selected_target_scopes:
        filtered_df = filtered_df[
            filtered_df["Target_Scope"].isin(list(selected_target_scopes))
        ]
    if active_policy_names:
        filtered_df = filtered_df[filtered_df["Name"].isin(list(active_policy_names))]
    else:
        filtered_df = filtered_df.head(0)

    return filtered_df.sort_values(
        ["Category", "Year", "Policy_ID"],
        ascending=[True, False, True],
    ).reset_index(drop=True)


@dataclass
class EmissionsValuationModel:
    """Project policy-driven carbon liability and valuation shock for each company."""

    policies_df: pd.DataFrame
    shadow_carbon_price: float
    projection_horizon_years: int = PROJECTION_HORIZON_YEARS
    annual_cost_escalation: float = 0.04
    ebitda_growth_rate: float = 0.045
    subsidy_realization_rate: float = 0.55

    @staticmethod
    def estimate_scope3_fallback(
        sector: str,
        scope1_mtco2e: float,
        scope2_mtco2e: float,
    ) -> float:
        """Estimate missing Scope 3 using a sector-specific multiplier."""
        multiplier = SECTOR_SCOPE3_MULTIPLIERS.get(sector, 5.0)
        return round((scope1_mtco2e + scope2_mtco2e) * multiplier, 2)

    def _prepare_company_frame(self, company_emissions_df: pd.DataFrame) -> pd.DataFrame:
        """Fill missing emissions fields and attach sector modelling assumptions."""
        prepared_df = company_emissions_df.copy()
        prepared_df["Scope_3_Reported_MTCO2e"] = prepared_df["Scope_3_MTCO2e"]
        prepared_df["Scope_3_Estimated"] = prepared_df["Scope_3_MTCO2e"].isna()

        prepared_df["Scope_3_MTCO2e"] = prepared_df.apply(
            lambda row: self.estimate_scope3_fallback(
                sector=row["Sector"],
                scope1_mtco2e=float(row["Scope_1_MTCO2e"]),
                scope2_mtco2e=float(row["Scope_2_MTCO2e"]),
            )
            if pd.isna(row["Scope_3_MTCO2e"])
            else float(row["Scope_3_MTCO2e"]),
            axis=1,
        )

        prepared_df["Total_Emissions_MTCO2e"] = prepared_df[
            ["Scope_1_MTCO2e", "Scope_2_MTCO2e", "Scope_3_MTCO2e"]
        ].sum(axis=1)
        prepared_df["Grid_Pass_Through_Factor"] = prepared_df["Sector"].map(
            lambda sector: SECTOR_MODEL_ASSUMPTIONS[sector]["grid_pass_through_factor"]
        )
        prepared_df["Supply_Chain_Factor"] = prepared_df["Sector"].map(
            lambda sector: SECTOR_MODEL_ASSUMPTIONS[sector]["supply_chain_factor"]
        )
        prepared_df["EBITDA_Proxy_INR_Cr"] = prepared_df.apply(
            lambda row: float(row["Market_Cap"])
            / SECTOR_MODEL_ASSUMPTIONS[row["Sector"]]["ebitda_multiple"],
            axis=1,
        )
        prepared_df["Market_Cap_Sensitivity"] = prepared_df["Sector"].map(
            lambda sector: SECTOR_MODEL_ASSUMPTIONS[sector]["market_cap_sensitivity"]
        )
        prepared_df["Emissions_Intensity_tCO2e_per_MarketCapCr"] = (
            prepared_df["Total_Emissions_MTCO2e"] / prepared_df["Market_Cap"]
        )

        return prepared_df

    @staticmethod
    def _policy_applies_to_sector(policy_row: pd.Series, sector: str) -> bool:
        """Return True if a policy applies to a given sector."""
        affected_sectors = _parse_sector_list(str(policy_row["Affected_Sectors"]))
        return "All" in affected_sectors or sector in affected_sectors

    @staticmethod
    def _target_scope_emissions(row: pd.Series, target_scope: str) -> float:
        """Return the emissions pool relevant for a policy target scope."""
        if target_scope == "Scope 1":
            return float(row["Scope_1_MTCO2e"])
        if target_scope == "Scope 2":
            return float(row["Scope_2_MTCO2e"])
        if target_scope == "Scope 3":
            return float(row["Scope_3_MTCO2e"])
        return float(row["Total_Emissions_MTCO2e"])

    def _calculate_policy_liability_cr(
        self,
        company_row: pd.Series,
        policy_row: pd.Series,
    ) -> float:
        """Compute annual carbon liability for a single policy and company."""
        carbon_tax = float(policy_row["Carbon_Tax_INR_Per_Ton"])
        if carbon_tax <= 0:
            return 0.0

        scope1_cost = float(company_row["Scope_1_MTCO2e"]) * carbon_tax
        scope2_cost = (
            float(company_row["Scope_2_MTCO2e"])
            * carbon_tax
            * float(company_row["Grid_Pass_Through_Factor"])
        )
        scope3_cost = (
            float(company_row["Scope_3_MTCO2e"])
            * carbon_tax
            * float(company_row["Supply_Chain_Factor"])
        )

        if policy_row["Target_Scope"] == "Scope 1":
            base_liability_inr = scope1_cost
        elif policy_row["Target_Scope"] == "Scope 2":
            base_liability_inr = scope2_cost
        elif policy_row["Target_Scope"] == "Scope 3":
            base_liability_inr = scope3_cost
        else:
            base_liability_inr = scope1_cost + scope2_cost + scope3_cost

        return round(
            base_liability_inr * float(policy_row["Applicability_Factor"]) / 10_000_000,
            2,
        )

    def _calculate_shadow_liability_cr(self, company_row: pd.Series) -> float:
        """Apply the analyst-configured shadow carbon price to all companies."""
        if self.shadow_carbon_price <= 0:
            return 0.0

        total_shadow_inr = (
            float(company_row["Scope_1_MTCO2e"]) * self.shadow_carbon_price
            + float(company_row["Scope_2_MTCO2e"])
            * self.shadow_carbon_price
            * float(company_row["Grid_Pass_Through_Factor"])
            + float(company_row["Scope_3_MTCO2e"])
            * self.shadow_carbon_price
            * float(company_row["Supply_Chain_Factor"])
        )
        return round(total_shadow_inr / 10_000_000, 2)

    def _allocate_subsidies_cr(self, prepared_df: pd.DataFrame) -> pd.Series:
        """Allocate supportive policy pools across eligible companies."""
        subsidies = pd.Series(0.0, index=prepared_df.index, dtype="float64")

        supportive_policies = self.policies_df[
            self.policies_df["Green_Subsidy_INR_Cr"] > 0
        ]
        if supportive_policies.empty:
            return subsidies

        for _, policy_row in supportive_policies.iterrows():
            eligibility_mask = prepared_df["Sector"].map(
                lambda sector: self._policy_applies_to_sector(policy_row, sector)
            )
            eligible_df = prepared_df[eligibility_mask].copy()
            if eligible_df.empty:
                continue

            target_scope_values = eligible_df.apply(
                lambda row: self._target_scope_emissions(row, policy_row["Target_Scope"]),
                axis=1,
            )
            market_cap_share = eligible_df["Market_Cap"] / eligible_df["Market_Cap"].sum()
            emissions_share = target_scope_values / max(target_scope_values.sum(), 1.0)
            allocation_share = (0.60 * market_cap_share) + (0.40 * emissions_share)

            subsidy_pool = (
                float(policy_row["Green_Subsidy_INR_Cr"])
                * float(policy_row["Applicability_Factor"])
                * self.subsidy_realization_rate
            )
            subsidies.loc[eligible_df.index] += subsidy_pool * allocation_share

        return subsidies.round(2)

    def evaluate(self, company_emissions_df: pd.DataFrame) -> pd.DataFrame:
        """Run the financial projection engine across the company universe."""
        prepared_df = self._prepare_company_frame(company_emissions_df)
        prepared_df["Policy_Carbon_Liability_INR_Cr"] = 0.0
        prepared_df["Triggered_Policy_Count"] = 0

        for _, policy_row in self.policies_df.iterrows():
            eligibility_mask = prepared_df["Sector"].map(
                lambda sector: self._policy_applies_to_sector(policy_row, sector)
            )
            if not eligibility_mask.any():
                continue

            policy_liabilities = prepared_df.loc[eligibility_mask].apply(
                lambda row: self._calculate_policy_liability_cr(row, policy_row),
                axis=1,
            )
            prepared_df.loc[eligibility_mask, "Policy_Carbon_Liability_INR_Cr"] += (
                policy_liabilities
            )
            prepared_df.loc[eligibility_mask, "Triggered_Policy_Count"] += 1

        prepared_df["Shadow_Carbon_Liability_INR_Cr"] = prepared_df.apply(
            self._calculate_shadow_liability_cr,
            axis=1,
        )
        prepared_df["Annual_Carbon_Liability_INR_Cr"] = (
            prepared_df["Policy_Carbon_Liability_INR_Cr"]
            + prepared_df["Shadow_Carbon_Liability_INR_Cr"]
        ).round(2)
        prepared_df["Green_Subsidy_Boost_INR_Cr"] = self._allocate_subsidies_cr(
            prepared_df
        )
        prepared_df["Net_Annual_Impact_INR_Cr"] = (
            prepared_df["Annual_Carbon_Liability_INR_Cr"]
            - (prepared_df["Green_Subsidy_Boost_INR_Cr"] / self.projection_horizon_years)
        ).round(2)

        liability_horizon_factor = sum(
            (1 + self.annual_cost_escalation) ** year
            for year in range(self.projection_horizon_years)
        )
        ebitda_horizon_factor = sum(
            (1 + self.ebitda_growth_rate) ** year
            for year in range(self.projection_horizon_years)
        )

        prepared_df["Projected_Five_Year_Financial_Impact_INR_Cr"] = (
            prepared_df["Annual_Carbon_Liability_INR_Cr"] * liability_horizon_factor
            - prepared_df["Green_Subsidy_Boost_INR_Cr"]
        ).round(2)
        prepared_df["Projected_Five_Year_EBITDA_Proxy_INR_Cr"] = (
            prepared_df["EBITDA_Proxy_INR_Cr"] * ebitda_horizon_factor
        ).round(2)
        prepared_df["Projected_EBITDA_Hit_Pct"] = (
            prepared_df["Projected_Five_Year_Financial_Impact_INR_Cr"]
            / prepared_df["Projected_Five_Year_EBITDA_Proxy_INR_Cr"]
            * 100
        ).replace([np.inf, -np.inf], 0.0)
        prepared_df["Projected_Market_Cap_Hit_Pct"] = (
            prepared_df["Projected_EBITDA_Hit_Pct"]
            * prepared_df["Market_Cap_Sensitivity"]
        ).clip(lower=-18.0, upper=55.0)
        prepared_df["Projected_Market_Cap_Impact_INR_Cr"] = (
            prepared_df["Market_Cap"]
            * prepared_df["Projected_Market_Cap_Hit_Pct"]
            / 100
        ).round(2)

        return prepared_df.sort_values(
            ["Projected_Market_Cap_Hit_Pct", "Annual_Carbon_Liability_INR_Cr"],
            ascending=[False, False],
        ).reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def run_projection_model(
    company_emissions_df: pd.DataFrame,
    policies_df: pd.DataFrame,
    shadow_carbon_price: float,
) -> pd.DataFrame:
    """Cached wrapper around the valuation model."""
    model = EmissionsValuationModel(
        policies_df=policies_df,
        shadow_carbon_price=shadow_carbon_price,
    )
    return model.evaluate(company_emissions_df)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_top_emitters_frame(
    projection_df: pd.DataFrame,
    top_n: int = 20,
) -> pd.DataFrame:
    """Return the heaviest emitters for the emissions ledger tab."""
    return (
        projection_df.sort_values("Total_Emissions_MTCO2e", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_policy_impact_table(projection_df: pd.DataFrame) -> pd.DataFrame:
    """Create the main simulator table."""
    return projection_df[
        [
            "Company_Name",
            "Ticker",
            "Sector",
            "Market_Cap",
            "Scope_1_MTCO2e",
            "Scope_2_MTCO2e",
            "Scope_3_MTCO2e",
            "Scope_3_Estimated",
            "Total_Emissions_MTCO2e",
            "Annual_Carbon_Liability_INR_Cr",
            "Green_Subsidy_Boost_INR_Cr",
            "Projected_Five_Year_Financial_Impact_INR_Cr",
            "Projected_EBITDA_Hit_Pct",
            "Projected_Market_Cap_Hit_Pct",
            "Projected_Market_Cap_Impact_INR_Cr",
            "Triggered_Policy_Count",
        ]
    ].reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def calculate_dashboard_kpis(
    projection_df: pd.DataFrame,
    active_policies_df: pd.DataFrame,
) -> Dict[str, float | int | str]:
    """Calculate the high-level summary metrics shown above the tabs."""
    if projection_df.empty:
        return {
            "total_emissions": 0.0,
            "annual_liability": 0.0,
            "five_year_impact": 0.0,
            "worst_hit_pct": 0.0,
            "worst_hit_company": "N/A",
            "scope3_estimated_count": 0,
            "active_policy_count": int(active_policies_df["Policy_ID"].nunique()),
        }

    worst_row = projection_df.sort_values(
        "Projected_Market_Cap_Hit_Pct", ascending=False
    ).iloc[0]

    return {
        "total_emissions": float(projection_df["Total_Emissions_MTCO2e"].sum()),
        "annual_liability": float(projection_df["Annual_Carbon_Liability_INR_Cr"].sum()),
        "five_year_impact": float(
            projection_df["Projected_Five_Year_Financial_Impact_INR_Cr"].sum()
        ),
        "worst_hit_pct": float(worst_row["Projected_Market_Cap_Hit_Pct"]),
        "worst_hit_company": str(worst_row["Company_Name"]),
        "scope3_estimated_count": int(projection_df["Scope_3_Estimated"].sum()),
        "active_policy_count": int(active_policies_df["Policy_ID"].nunique()),
    }


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_sector_risk_summary(projection_df: pd.DataFrame) -> pd.DataFrame:
    """Create a compact sector roll-up for supporting analysis."""
    if projection_df.empty:
        return pd.DataFrame(
            columns=[
                "Sector",
                "Companies",
                "Total_Emissions_MTCO2e",
                "Annual_Carbon_Liability_INR_Cr",
                "Projected_Market_Cap_Hit_Pct",
            ]
        )

    summary_df = (
        projection_df.groupby("Sector", as_index=False)
        .agg(
            Companies=("Ticker", "nunique"),
            Total_Emissions_MTCO2e=("Total_Emissions_MTCO2e", "sum"),
            Annual_Carbon_Liability_INR_Cr=("Annual_Carbon_Liability_INR_Cr", "sum"),
            Projected_Market_Cap_Hit_Pct=(
                "Projected_Market_Cap_Hit_Pct",
                "mean",
            ),
        )
        .sort_values(
            ["Projected_Market_Cap_Hit_Pct", "Annual_Carbon_Liability_INR_Cr"],
            ascending=[False, False],
        )
        .reset_index(drop=True)
    )
    return summary_df


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def summarize_active_policy_mix(active_policies_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize the active policies by category and pricing direction."""
    if active_policies_df.empty:
        return pd.DataFrame(
            columns=[
                "Category",
                "Policies",
                "Carbon_Tax_INR_Per_Ton",
                "Green_Subsidy_INR_Cr",
            ]
        )

    return (
        active_policies_df.groupby("Category", as_index=False)
        .agg(
            Policies=("Policy_ID", "nunique"),
            Carbon_Tax_INR_Per_Ton=("Carbon_Tax_INR_Per_Ton", "sum"),
            Green_Subsidy_INR_Cr=("Green_Subsidy_INR_Cr", "sum"),
        )
        .sort_values("Policies", ascending=False)
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_active_policy_impact_summary(
    company_emissions_df: pd.DataFrame,
    active_policies_df: pd.DataFrame,
) -> pd.DataFrame:
    """Estimate stand-alone company coverage and financial impact for each policy."""
    empty_columns = [
        "Policy_ID",
        "Name",
        "Category",
        "Year",
        "Target_Scope",
        "Affected_Sectors",
        "Eligible_Companies",
        "Target_Emissions_MTCO2e",
        "Annual_Impact_INR_Cr",
        "Five_Year_Impact_INR_Cr",
        "Projected_Market_Cap_Impact_INR_Cr",
        "Direction",
    ]
    if active_policies_df.empty or company_emissions_df.empty:
        return pd.DataFrame(columns=empty_columns)

    base_model = EmissionsValuationModel(
        policies_df=active_policies_df.head(0),
        shadow_carbon_price=0,
    )
    prepared_df = base_model._prepare_company_frame(company_emissions_df)
    policy_summaries = []

    for _, policy_row in active_policies_df.sort_values(
        ["Category", "Year", "Policy_ID"],
        ascending=[True, False, True],
    ).iterrows():
        eligibility_mask = prepared_df["Sector"].map(
            lambda sector: base_model._policy_applies_to_sector(policy_row, sector)
        )
        eligible_df = prepared_df[eligibility_mask].copy()
        target_emissions = (
            eligible_df.apply(
                lambda row: base_model._target_scope_emissions(
                    row,
                    str(policy_row["Target_Scope"]),
                ),
                axis=1,
            ).sum()
            if not eligible_df.empty
            else 0.0
        )

        single_policy_df = pd.DataFrame([policy_row.to_dict()])
        single_policy_projection = EmissionsValuationModel(
            policies_df=single_policy_df,
            shadow_carbon_price=0,
        ).evaluate(company_emissions_df)

        annual_policy_cost = (
            single_policy_projection["Annual_Carbon_Liability_INR_Cr"].sum()
            - (
                single_policy_projection["Green_Subsidy_Boost_INR_Cr"].sum()
                / PROJECTION_HORIZON_YEARS
            )
        )
        five_year_impact = single_policy_projection[
            "Projected_Five_Year_Financial_Impact_INR_Cr"
        ].sum()
        market_cap_impact = single_policy_projection[
            "Projected_Market_Cap_Impact_INR_Cr"
        ].sum()

        policy_summaries.append(
            {
                "Policy_ID": int(policy_row["Policy_ID"]),
                "Name": str(policy_row["Name"]),
                "Category": str(policy_row["Category"]),
                "Year": int(policy_row["Year"]),
                "Target_Scope": str(policy_row["Target_Scope"]),
                "Affected_Sectors": str(policy_row["Affected_Sectors"]),
                "Eligible_Companies": int(eligible_df["Ticker"].nunique()),
                "Target_Emissions_MTCO2e": float(target_emissions),
                "Annual_Impact_INR_Cr": round(float(annual_policy_cost), 2),
                "Five_Year_Impact_INR_Cr": round(float(five_year_impact), 2),
                "Projected_Market_Cap_Impact_INR_Cr": round(
                    float(market_cap_impact),
                    2,
                ),
                "Direction": "Headwind" if five_year_impact >= 0 else "Tailwind",
            }
        )

    return pd.DataFrame(policy_summaries).sort_values(
        ["Five_Year_Impact_INR_Cr", "Annual_Impact_INR_Cr"],
        ascending=[False, False],
    ).reset_index(drop=True)
