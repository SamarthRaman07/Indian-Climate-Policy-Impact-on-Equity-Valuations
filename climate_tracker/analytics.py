from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Sequence

import numpy as np
import pandas as pd
import streamlit as st

from climate_tracker.config import (
    CACHE_TTL_SECONDS,
    DATA_STATUS_ORDER,
    DEFAULT_MONTE_CARLO_RUNS,
    INDIA_STATE_NAME_ALIASES,
    PROJECTION_HORIZON_YEARS,
    SECTOR_MODEL_ASSUMPTIONS,
)


def _parse_sector_list(affected_sectors: str) -> set[str]:
    return {sector.strip() for sector in str(affected_sectors).split(",") if sector.strip()}


def _normalize_state_name(state_name: str) -> str:
    return INDIA_STATE_NAME_ALIASES.get(str(state_name), str(state_name))


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def apply_company_filters(
    company_emissions_df: pd.DataFrame,
    selected_sector: str,
) -> pd.DataFrame:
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
    """Project scenario-based liability while preserving reported disclosures."""

    policies_df: pd.DataFrame
    shadow_carbon_price: float
    include_probabilistic_scope3: bool = False
    monte_carlo_runs: int = DEFAULT_MONTE_CARLO_RUNS
    projection_horizon_years: int = PROJECTION_HORIZON_YEARS
    annual_cost_escalation: float = 0.04
    ebitda_growth_rate: float = 0.045
    subsidy_realization_rate: float = 0.55

    @staticmethod
    def _policy_applies_to_sector(policy_row: pd.Series, sector: str) -> bool:
        affected_sectors = _parse_sector_list(policy_row["Affected_Sectors"])
        return "All" in affected_sectors or sector in affected_sectors

    @staticmethod
    def _scope3_range(sector: str) -> tuple[float, float]:
        assumptions = SECTOR_MODEL_ASSUMPTIONS.get(sector, {})
        return tuple(assumptions.get("scope3_multiplier_range", (4.0, 8.0)))

    @staticmethod
    def estimate_scope3_mean(
        sector: str,
        scope1_mtco2e: float,
        scope2_mtco2e: float,
    ) -> float:
        low, high = EmissionsValuationModel._scope3_range(sector)
        multiplier = (float(low) + float(high)) / 2
        return round((scope1_mtco2e + scope2_mtco2e) * multiplier, 2)

    @staticmethod
    def _target_scope_emissions(row: pd.Series, target_scope: str) -> float:
        if target_scope == "Scope 1":
            return float(row["Scope_1_MTCO2e"])
        if target_scope == "Scope 2":
            return float(row["Scope_2_MTCO2e"])
        if target_scope == "Scope 3":
            return float(row["Scope_3_MTCO2e"])
        return float(row["Total_Emissions_MTCO2e"])

    def _prepare_company_frame(self, company_emissions_df: pd.DataFrame) -> pd.DataFrame:
        prepared_df = company_emissions_df.copy()
        prepared_df["Has_Reported_Core"] = (
            prepared_df["Scope_1_MTCO2e"].notna() & prepared_df["Scope_2_MTCO2e"].notna()
        )
        prepared_df["Scope_3_Reported_MTCO2e"] = prepared_df["Scope_3_MTCO2e"]
        prepared_df["Scope_3_Estimated"] = False

        prepared_df["Scope_1_MTCO2e"] = prepared_df["Scope_1_MTCO2e"].astype(float)
        prepared_df["Scope_2_MTCO2e"] = prepared_df["Scope_2_MTCO2e"].astype(float)

        if self.include_probabilistic_scope3:
            missing_scope3_mask = (
                prepared_df["Scope_3_MTCO2e"].isna() & prepared_df["Has_Reported_Core"]
            )
            prepared_df.loc[missing_scope3_mask, "Scope_3_MTCO2e"] = prepared_df.loc[
                missing_scope3_mask
            ].apply(
                lambda row: self.estimate_scope3_mean(
                    sector=row["Sector"],
                    scope1_mtco2e=float(row["Scope_1_MTCO2e"]),
                    scope2_mtco2e=float(row["Scope_2_MTCO2e"]),
                ),
                axis=1,
            )
            prepared_df.loc[missing_scope3_mask, "Scope_3_Estimated"] = True

        prepared_df["Scope_1_MTCO2e"] = prepared_df["Scope_1_MTCO2e"].fillna(0.0)
        prepared_df["Scope_2_MTCO2e"] = prepared_df["Scope_2_MTCO2e"].fillna(0.0)
        prepared_df["Scope_3_MTCO2e"] = prepared_df["Scope_3_MTCO2e"].fillna(0.0)
        prepared_df["Reported_Emissions_MTCO2e"] = prepared_df[
            [
                "Scope_1_MTCO2e",
                "Scope_2_MTCO2e",
                "Scope_3_Reported_MTCO2e",
            ]
        ].fillna(0.0).sum(axis=1)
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
        prepared_df["Financial_Model_Status"] = np.where(
            prepared_df["Has_Reported_Core"],
            np.where(
                prepared_df["Data_Status"].eq("Verified - Full Scope 1/2/3"),
                "Ready - fully reported",
                np.where(
                    prepared_df["Scope_3_Estimated"],
                    "Ready - Monte Carlo Scope 3 estimate",
                    "Ready - Scope 3 not disclosed",
                ),
            ),
            np.where(
                prepared_df["Data_Status"].eq("Verified - partial segment coverage"),
                "Verified source - segment only, not model-ready",
                "Unavailable - missing Scope 1/2 disclosure",
            ),
        )

        return prepared_df

    def _calculate_policy_liability_cr(
        self,
        company_row: pd.Series,
        policy_row: pd.Series,
    ) -> float:
        cost_signal = float(policy_row["Modeled_Cost_Signal_INR_Per_Ton"])
        if cost_signal <= 0 or not bool(company_row["Has_Reported_Core"]):
            return 0.0

        scope1_cost = float(company_row["Scope_1_MTCO2e"]) * cost_signal
        scope2_cost = (
            float(company_row["Scope_2_MTCO2e"])
            * cost_signal
            * float(company_row["Grid_Pass_Through_Factor"])
        )
        scope3_cost = (
            float(company_row["Scope_3_MTCO2e"])
            * cost_signal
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
        if self.shadow_carbon_price <= 0 or not bool(company_row["Has_Reported_Core"]):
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
        subsidies = pd.Series(0.0, index=prepared_df.index, dtype="float64")
        supportive_policies = self.policies_df[
            self.policies_df["Official_Subsidy_Outlay_INR_Cr"] > 0
        ]
        if supportive_policies.empty:
            return subsidies

        for _, policy_row in supportive_policies.iterrows():
            eligibility_mask = prepared_df["Sector"].map(
                lambda sector: self._policy_applies_to_sector(policy_row, sector)
            ) & prepared_df["Has_Reported_Core"]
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
                float(policy_row["Official_Subsidy_Outlay_INR_Cr"])
                * float(policy_row["Applicability_Factor"])
                * self.subsidy_realization_rate
            )
            subsidies.loc[eligible_df.index] += subsidy_pool * allocation_share

        return subsidies.round(2)

    def _simulate_company_impact(
        self,
        company_row: pd.Series,
        subsidy_boost_cr: float,
    ) -> tuple[float, float, float]:
        if not bool(company_row["Has_Reported_Core"]):
            return (np.nan, np.nan, np.nan)

        rng = np.random.default_rng(abs(hash(str(company_row["Ticker"]))) % (2**32))
        scope1 = float(company_row["Scope_1_MTCO2e"])
        scope2 = float(company_row["Scope_2_MTCO2e"])
        scope3_reported = float(company_row["Scope_3_Reported_MTCO2e"] or 0.0)

        base_grid = float(company_row["Grid_Pass_Through_Factor"])
        base_supply = float(company_row["Supply_Chain_Factor"])
        grid_samples = np.clip(
            rng.normal(base_grid, max(0.04, base_grid * 0.10), self.monte_carlo_runs),
            0.05,
            1.25,
        )
        supply_samples = np.clip(
            rng.normal(
                base_supply,
                max(0.03, base_supply * 0.15),
                self.monte_carlo_runs,
            ),
            0.02,
            1.25,
        )

        if company_row["Scope_3_Reported_MTCO2e"] is not None and not pd.isna(
            company_row["Scope_3_Reported_MTCO2e"]
        ):
            scope3_samples = np.full(self.monte_carlo_runs, scope3_reported)
        elif self.include_probabilistic_scope3:
            low, high = self._scope3_range(str(company_row["Sector"]))
            scope3_samples = (
                (scope1 + scope2)
                * rng.uniform(float(low), float(high), self.monte_carlo_runs)
            )
        else:
            scope3_samples = np.zeros(self.monte_carlo_runs)

        annual_inr_samples = (
            scope1 * self.shadow_carbon_price
            + scope2 * self.shadow_carbon_price * grid_samples
            + scope3_samples * self.shadow_carbon_price * supply_samples
        )

        for _, policy_row in self.policies_df.iterrows():
            if not self._policy_applies_to_sector(policy_row, str(company_row["Sector"])):
                continue
            cost_signal = float(policy_row["Modeled_Cost_Signal_INR_Per_Ton"])
            if cost_signal <= 0:
                continue

            factor = float(policy_row["Applicability_Factor"])
            if policy_row["Target_Scope"] == "Scope 1":
                annual_inr_samples += scope1 * cost_signal * factor
            elif policy_row["Target_Scope"] == "Scope 2":
                annual_inr_samples += scope2 * cost_signal * grid_samples * factor
            elif policy_row["Target_Scope"] == "Scope 3":
                annual_inr_samples += scope3_samples * cost_signal * supply_samples * factor
            else:
                annual_inr_samples += (
                    scope1 * cost_signal
                    + scope2 * cost_signal * grid_samples
                    + scope3_samples * cost_signal * supply_samples
                ) * factor

        liability_horizon_factor = sum(
            (1 + self.annual_cost_escalation) ** year
            for year in range(self.projection_horizon_years)
        )
        five_year_samples = (
            annual_inr_samples / 10_000_000 * liability_horizon_factor
        ) - subsidy_boost_cr

        return (
            round(float(np.percentile(five_year_samples, 10)), 2),
            round(float(np.percentile(five_year_samples, 50)), 2),
            round(float(np.percentile(five_year_samples, 90)), 2),
        )

    def evaluate(self, company_emissions_df: pd.DataFrame) -> pd.DataFrame:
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
        prepared_df["Official_Subsidy_Boost_INR_Cr"] = self._allocate_subsidies_cr(
            prepared_df
        )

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
            - prepared_df["Official_Subsidy_Boost_INR_Cr"]
        ).round(2)
        prepared_df["Projected_Five_Year_EBITDA_Proxy_INR_Cr"] = (
            prepared_df["EBITDA_Proxy_INR_Cr"] * ebitda_horizon_factor
        ).round(2)
        prepared_df["Projected_EBITDA_Hit_Pct"] = (
            prepared_df["Projected_Five_Year_Financial_Impact_INR_Cr"]
            / prepared_df["Projected_Five_Year_EBITDA_Proxy_INR_Cr"]
            * 100
        ).replace([np.inf, -np.inf], np.nan)
        prepared_df["Projected_Market_Cap_Hit_Pct"] = (
            prepared_df["Projected_EBITDA_Hit_Pct"]
            * prepared_df["Market_Cap_Sensitivity"]
        ).clip(lower=-18.0, upper=55.0)
        prepared_df["Projected_Market_Cap_Impact_INR_Cr"] = (
            prepared_df["Market_Cap"]
            * prepared_df["Projected_Market_Cap_Hit_Pct"]
            / 100
        ).round(2)

        monte_carlo_bands = prepared_df.apply(
            lambda row: self._simulate_company_impact(
                row,
                float(row["Official_Subsidy_Boost_INR_Cr"]),
            ),
            axis=1,
            result_type="expand",
        )
        monte_carlo_bands.columns = [
            "Five_Year_Impact_P10_INR_Cr",
            "Five_Year_Impact_P50_INR_Cr",
            "Five_Year_Impact_P90_INR_Cr",
        ]
        prepared_df = pd.concat([prepared_df, monte_carlo_bands], axis=1)

        return prepared_df.sort_values(
            ["Projected_Market_Cap_Hit_Pct", "Annual_Carbon_Liability_INR_Cr"],
            ascending=[False, False],
            na_position="last",
        ).reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def run_projection_model(
    company_emissions_df: pd.DataFrame,
    policies_df: pd.DataFrame,
    shadow_carbon_price: float,
    include_probabilistic_scope3: bool,
) -> pd.DataFrame:
    model = EmissionsValuationModel(
        policies_df=policies_df,
        shadow_carbon_price=shadow_carbon_price,
        include_probabilistic_scope3=include_probabilistic_scope3,
    )
    return model.evaluate(company_emissions_df)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_top_emitters_frame(
    projection_df: pd.DataFrame,
    top_n: int = 20,
) -> pd.DataFrame:
    ranked_df = projection_df[
        projection_df["Has_Reported_Core"]
    ].sort_values("Total_Emissions_MTCO2e", ascending=False)
    return ranked_df.head(top_n).reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_policy_impact_table(projection_df: pd.DataFrame) -> pd.DataFrame:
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
            "Data_Status",
            "Financial_Model_Status",
            "Reporting_Period",
            "Source_Name",
            "Total_Emissions_MTCO2e",
            "Annual_Carbon_Liability_INR_Cr",
            "Official_Subsidy_Boost_INR_Cr",
            "Projected_Five_Year_Financial_Impact_INR_Cr",
            "Projected_EBITDA_Hit_Pct",
            "Projected_Market_Cap_Hit_Pct",
            "Projected_Market_Cap_Impact_INR_Cr",
            "Five_Year_Impact_P10_INR_Cr",
            "Five_Year_Impact_P50_INR_Cr",
            "Five_Year_Impact_P90_INR_Cr",
            "Triggered_Policy_Count",
        ]
    ].reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def calculate_dashboard_kpis(
    projection_df: pd.DataFrame,
    active_policies_df: pd.DataFrame,
) -> Dict[str, float | int | str]:
    if projection_df.empty:
        return {
            "total_emissions": 0.0,
            "annual_liability": 0.0,
            "five_year_impact": 0.0,
            "worst_hit_pct": 0.0,
            "worst_hit_company": "N/A",
            "verified_company_count": 0,
            "full_scope3_count": 0,
            "probabilistic_scope3_count": 0,
            "active_policy_count": int(active_policies_df["Policy_ID"].nunique()),
        }

    modeled_df = projection_df[projection_df["Has_Reported_Core"]].copy()
    if modeled_df.empty:
        return {
            "total_emissions": 0.0,
            "annual_liability": 0.0,
            "five_year_impact": 0.0,
            "worst_hit_pct": 0.0,
            "worst_hit_company": "N/A",
            "verified_company_count": 0,
            "full_scope3_count": 0,
            "probabilistic_scope3_count": 0,
            "active_policy_count": int(active_policies_df["Policy_ID"].nunique()),
        }

    worst_row = modeled_df.sort_values(
        "Projected_Market_Cap_Hit_Pct",
        ascending=False,
        na_position="last",
    ).iloc[0]
    return {
        "total_emissions": float(modeled_df["Total_Emissions_MTCO2e"].sum()),
        "annual_liability": float(modeled_df["Annual_Carbon_Liability_INR_Cr"].sum()),
        "five_year_impact": float(
            modeled_df["Projected_Five_Year_Financial_Impact_INR_Cr"].sum()
        ),
        "worst_hit_pct": float(worst_row["Projected_Market_Cap_Hit_Pct"] or 0.0),
        "worst_hit_company": str(worst_row["Company_Name"]),
        "verified_company_count": int(modeled_df["Ticker"].nunique()),
        "full_scope3_count": int(modeled_df["Scope_3_Reported_MTCO2e"].notna().sum()),
        "probabilistic_scope3_count": int(modeled_df["Scope_3_Estimated"].sum()),
        "active_policy_count": int(active_policies_df["Policy_ID"].nunique()),
    }


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_sector_risk_summary(projection_df: pd.DataFrame) -> pd.DataFrame:
    modeled_df = projection_df[projection_df["Has_Reported_Core"]].copy()
    if modeled_df.empty:
        return pd.DataFrame(
            columns=[
                "Sector",
                "Companies",
                "Total_Emissions_MTCO2e",
                "Annual_Carbon_Liability_INR_Cr",
                "Projected_Market_Cap_Hit_Pct",
            ]
        )

    return (
        modeled_df.groupby("Sector", as_index=False)
        .agg(
            Companies=("Ticker", "nunique"),
            Total_Emissions_MTCO2e=("Total_Emissions_MTCO2e", "sum"),
            Annual_Carbon_Liability_INR_Cr=("Annual_Carbon_Liability_INR_Cr", "sum"),
            Projected_Market_Cap_Hit_Pct=("Projected_Market_Cap_Hit_Pct", "mean"),
        )
        .sort_values(
            ["Projected_Market_Cap_Hit_Pct", "Annual_Carbon_Liability_INR_Cr"],
            ascending=[False, False],
        )
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def summarize_active_policy_mix(active_policies_df: pd.DataFrame) -> pd.DataFrame:
    if active_policies_df.empty:
        return pd.DataFrame(
            columns=[
                "Category",
                "Policies",
                "Modeled_Cost_Signal_INR_Per_Ton",
                "Official_Subsidy_Outlay_INR_Cr",
            ]
        )

    return (
        active_policies_df.groupby("Category", as_index=False)
        .agg(
            Policies=("Policy_ID", "nunique"),
            Modeled_Cost_Signal_INR_Per_Ton=(
                "Modeled_Cost_Signal_INR_Per_Ton",
                "sum",
            ),
            Official_Subsidy_Outlay_INR_Cr=("Official_Subsidy_Outlay_INR_Cr", "sum"),
        )
        .sort_values("Policies", ascending=False)
        .reset_index(drop=True)
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_active_policy_impact_summary(
    company_emissions_df: pd.DataFrame,
    active_policies_df: pd.DataFrame,
    include_probabilistic_scope3: bool,
) -> pd.DataFrame:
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
        include_probabilistic_scope3=include_probabilistic_scope3,
    )
    prepared_df = base_model._prepare_company_frame(company_emissions_df)
    policy_summaries = []

    for _, policy_row in active_policies_df.sort_values(
        ["Category", "Year", "Policy_ID"],
        ascending=[True, False, True],
    ).iterrows():
        eligibility_mask = prepared_df["Sector"].map(
            lambda sector: base_model._policy_applies_to_sector(policy_row, sector)
        ) & prepared_df["Has_Reported_Core"]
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
            include_probabilistic_scope3=include_probabilistic_scope3,
        ).evaluate(company_emissions_df)
        single_policy_projection = single_policy_projection[
            single_policy_projection["Has_Reported_Core"]
        ]

        annual_policy_cost = (
            single_policy_projection["Annual_Carbon_Liability_INR_Cr"].sum()
            - (
                single_policy_projection["Official_Subsidy_Boost_INR_Cr"].sum()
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
                "Projected_Market_Cap_Impact_INR_Cr": round(float(market_cap_impact), 2),
                "Direction": "Headwind" if five_year_impact >= 0 else "Tailwind",
            }
        )

    return pd.DataFrame(policy_summaries).sort_values(
        ["Five_Year_Impact_INR_Cr", "Annual_Impact_INR_Cr"],
        ascending=[False, False],
    ).reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_data_quality_summary(projection_df: pd.DataFrame) -> pd.DataFrame:
    if projection_df.empty:
        return pd.DataFrame(columns=["Data_Status", "Companies"])
    summary_df = (
        projection_df.groupby("Data_Status", as_index=False)
        .agg(Companies=("Ticker", "nunique"))
        .reset_index(drop=True)
    )
    summary_df["Data_Status"] = pd.Categorical(
        summary_df["Data_Status"],
        categories=DATA_STATUS_ORDER,
        ordered=True,
    )
    return summary_df.sort_values(
        ["Data_Status", "Companies"],
        ascending=[True, False],
        na_position="last",
    ).reset_index(drop=True)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_map_facility_frame(
    facility_locations_df: pd.DataFrame,
    projection_df: pd.DataFrame,
) -> pd.DataFrame:
    if facility_locations_df.empty:
        return pd.DataFrame()

    projection_columns = [
        "Ticker",
        "Company_Name",
        "Sector",
        "Total_Emissions_MTCO2e",
        "Reporting_Period",
        "Data_Status",
        "Source_Name",
        "Financial_Model_Status",
    ]
    map_df = facility_locations_df.merge(
        projection_df[projection_columns],
        on="Ticker",
        how="left",
        suffixes=("_Facility", ""),
    )
    map_df["State_Normalized"] = map_df["State"].map(_normalize_state_name)
    map_df["Marker_Size"] = np.where(
        map_df["Total_Emissions_MTCO2e"].fillna(0) > 0,
        np.clip(map_df["Total_Emissions_MTCO2e"].fillna(0) / 15_000_000, 8, 24),
        9,
    )
    return map_df


def _summarize_names(values: pd.Series, limit: int = 6) -> str:
    unique_values = [str(value) for value in values.dropna().astype(str).unique() if str(value)]
    if not unique_values:
        return "No mapped facilities"
    if len(unique_values) <= limit:
        return "<br>".join(unique_values)
    remaining = len(unique_values) - limit
    return "<br>".join(unique_values[:limit]) + f"<br>+{remaining} more"


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def build_state_facility_summary(map_df: pd.DataFrame) -> pd.DataFrame:
    empty_columns = [
        "State",
        "Mapped_Facilities",
        "Mapped_Companies",
        "Refinery_Count",
        "Tracked_Company_Emissions_MTCO2e",
        "Facility_List",
        "Refinery_List",
    ]
    if map_df.empty:
        return pd.DataFrame(columns=empty_columns)

    state_company_df = (
        map_df[
            [
                "State_Normalized",
                "Ticker",
                "Total_Emissions_MTCO2e",
            ]
        ]
        .drop_duplicates(subset=["State_Normalized", "Ticker"])
        .rename(columns={"State_Normalized": "State"})
    )

    emissions_by_state = (
        state_company_df.groupby("State", as_index=False)
        .agg(
            Tracked_Company_Emissions_MTCO2e=(
                "Total_Emissions_MTCO2e",
                "sum",
            ),
        )
    )

    state_summary_df = (
        map_df.groupby("State_Normalized", as_index=False)
        .agg(
            Mapped_Facilities=("Location_ID", "nunique"),
            Mapped_Companies=("Ticker", "nunique"),
            Refinery_Count=(
                "Site_Type",
                lambda values: int(
                    pd.Series(values).astype(str).str.contains("Refinery", case=False).sum()
                ),
            ),
            Facility_List=("Facility_Name", _summarize_names),
        )
        .rename(columns={"State_Normalized": "State"})
    )

    refinery_lookup = (
        map_df[map_df["Site_Type"].astype(str).str.contains("Refinery", case=False)]
        .groupby("State_Normalized")["Facility_Name"]
        .apply(_summarize_names)
        .to_dict()
    )
    state_summary_df["Refinery_List"] = state_summary_df["State"].map(
        lambda state: refinery_lookup.get(state, "No mapped refineries")
    )

    state_summary_df = state_summary_df.merge(
        emissions_by_state,
        on="State",
        how="left",
    )
    state_summary_df["Tracked_Company_Emissions_MTCO2e"] = state_summary_df[
        "Tracked_Company_Emissions_MTCO2e"
    ].fillna(0.0)

    return state_summary_df.sort_values(
        ["Tracked_Company_Emissions_MTCO2e", "Mapped_Facilities"],
        ascending=[False, False],
    ).reset_index(drop=True)
