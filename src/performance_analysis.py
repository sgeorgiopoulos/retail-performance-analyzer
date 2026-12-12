"""Descriptive financial and operating performance calculations."""

import numpy as np
import pandas as pd


COST_COLUMNS = ["cogs_eur", "payroll_eur", "rent_eur", "logistics_eur",
                "marketing_eur", "other_operating_eur"]
COST_LABELS = {
    "cogs_eur": "Cost of goods sold", "payroll_eur": "Payroll", "rent_eur": "Rent",
    "logistics_eur": "Logistics", "marketing_eur": "Marketing",
    "other_operating_eur": "Other operating expenses",
}


def _safe_divide(numerator, denominator):
    numerator_values, denominator_values = np.broadcast_arrays(
        np.asarray(numerator, dtype=float), np.asarray(denominator, dtype=float)
    )
    result = np.full(numerator_values.shape, np.nan, dtype=float)
    np.divide(numerator_values, denominator_values, out=result, where=denominator_values != 0)
    return result


def _with_changes(frame: pd.DataFrame, value_column: str) -> pd.DataFrame:
    result = frame.sort_values("month").copy()
    result["change_eur"] = result[value_column].diff()
    result["change_pct"] = np.where(result[value_column].shift(1).eq(0), np.nan,
                                    result[value_column].pct_change(fill_method=None) * 100)
    return result


def calculate_performance(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame | dict]:
    """Join validated worksheets and return tables for analysis and reporting."""
    stores = data["Stores"].copy()
    monthly = data["Sales"].merge(data["Traffic"], on=["store_id", "month"])
    monthly = monthly.merge(data["Costs"], on=["store_id", "month"])
    monthly = monthly.merge(data["Inventory"], on=["store_id", "month"])
    monthly = monthly.merge(stores, on="store_id", how="left")
    monthly["gross_profit_eur"] = monthly["revenue_eur"] - monthly["cogs_eur"]
    monthly["operating_expenses_eur"] = monthly[["payroll_eur", "rent_eur", "logistics_eur",
                                                  "marketing_eur", "other_operating_eur"]].sum(axis=1)
    monthly["ebitda_eur"] = monthly["gross_profit_eur"] - monthly["operating_expenses_eur"]
    monthly["gross_profit_margin_pct"] = _safe_divide(monthly["gross_profit_eur"], monthly["revenue_eur"]) * 100
    monthly["ebitda_margin_pct"] = _safe_divide(monthly["ebitda_eur"], monthly["revenue_eur"]) * 100
    monthly["average_basket_eur"] = _safe_divide(monthly["revenue_eur"], monthly["transactions"])
    monthly["units_per_transaction"] = _safe_divide(monthly["units_sold"], monthly["transactions"])
    monthly["conversion_rate_pct"] = _safe_divide(monthly["transactions"], monthly["visitors"]) * 100

    monthly_summary = monthly.groupby("month", as_index=False).agg(
        revenue_eur=("revenue_eur", "sum"), gross_profit_eur=("gross_profit_eur", "sum"),
        operating_expenses_eur=("operating_expenses_eur", "sum"), ebitda_eur=("ebitda_eur", "sum"),
        transactions=("transactions", "sum"), units_sold=("units_sold", "sum"), visitors=("visitors", "sum"),
        inventory_loss_eur=("inventory_loss_eur", "sum"),
    ).sort_values("month")
    monthly_summary["gross_profit_margin_pct"] = _safe_divide(monthly_summary["gross_profit_eur"], monthly_summary["revenue_eur"]) * 100
    monthly_summary["ebitda_margin_pct"] = _safe_divide(monthly_summary["ebitda_eur"], monthly_summary["revenue_eur"]) * 100
    monthly_summary["average_basket_eur"] = _safe_divide(monthly_summary["revenue_eur"], monthly_summary["transactions"])
    monthly_summary["units_per_transaction"] = _safe_divide(monthly_summary["units_sold"], monthly_summary["transactions"])
    monthly_summary["conversion_rate_pct"] = _safe_divide(monthly_summary["transactions"], monthly_summary["visitors"]) * 100
    monthly_summary = _with_changes(monthly_summary, "revenue_eur")
    monthly_summary["ebitda_change_eur"] = monthly_summary["ebitda_eur"].diff()
    monthly_summary["ebitda_change_pct"] = np.where(monthly_summary["ebitda_eur"].shift(1).eq(0), np.nan,
                                                      monthly_summary["ebitda_eur"].pct_change(fill_method=None) * 100)

    annual_summary = monthly.assign(year=monthly["month"].dt.year).groupby("year", as_index=False).agg(
        months=("month", "nunique"), revenue_eur=("revenue_eur", "sum"), gross_profit_eur=("gross_profit_eur", "sum"),
        operating_expenses_eur=("operating_expenses_eur", "sum"), ebitda_eur=("ebitda_eur", "sum"),
        transactions=("transactions", "sum"), units_sold=("units_sold", "sum"), visitors=("visitors", "sum"),
        inventory_loss_eur=("inventory_loss_eur", "sum"),
    ).sort_values("year")
    annual_summary["gross_profit_margin_pct"] = _safe_divide(annual_summary["gross_profit_eur"], annual_summary["revenue_eur"]) * 100
    annual_summary["ebitda_margin_pct"] = _safe_divide(annual_summary["ebitda_eur"], annual_summary["revenue_eur"]) * 100
    annual_summary["conversion_rate_pct"] = _safe_divide(annual_summary["transactions"], annual_summary["visitors"]) * 100
    annual_summary["average_monthly_revenue_eur"] = _safe_divide(annual_summary["revenue_eur"], annual_summary["months"])
    annual_summary["average_monthly_ebitda_eur"] = _safe_divide(annual_summary["ebitda_eur"], annual_summary["months"])
    annual_summary["revenue_yoy_pct"] = np.nan
    annual_summary["ebitda_yoy_pct"] = np.nan
    for index in range(1, len(annual_summary)):
        current, previous = annual_summary.iloc[index], annual_summary.iloc[index - 1]
        if current["year"] == previous["year"] + 1 and current["months"] == previous["months"] == 12:
            if previous["revenue_eur"] != 0:
                annual_summary.loc[index, "revenue_yoy_pct"] = (current["revenue_eur"] / previous["revenue_eur"] - 1) * 100
            if previous["ebitda_eur"] != 0:
                annual_summary.loc[index, "ebitda_yoy_pct"] = (current["ebitda_eur"] / previous["ebitda_eur"] - 1) * 100

    store_summary = monthly.groupby(["store_id", "store_name", "city"], as_index=False).agg(
        revenue_eur=("revenue_eur", "sum"), transactions=("transactions", "sum"),
        units_sold=("units_sold", "sum"), visitors=("visitors", "sum"),
        gross_profit_eur=("gross_profit_eur", "sum"), operating_expenses_eur=("operating_expenses_eur", "sum"),
        ebitda_eur=("ebitda_eur", "sum"), inventory_loss_eur=("inventory_loss_eur", "sum"),
    )
    store_summary["gross_profit_margin_pct"] = _safe_divide(store_summary["gross_profit_eur"], store_summary["revenue_eur"]) * 100
    store_summary["ebitda_margin_pct"] = _safe_divide(store_summary["ebitda_eur"], store_summary["revenue_eur"]) * 100
    store_summary["conversion_rate_pct"] = _safe_divide(store_summary["transactions"], store_summary["visitors"]) * 100
    store_summary["average_basket_eur"] = _safe_divide(store_summary["revenue_eur"], store_summary["transactions"])

    costs = monthly_summary[["month"]].copy()
    per_month_costs = monthly.groupby("month")[COST_COLUMNS].sum().reset_index()
    per_month_costs["operating_expenses_eur"] = per_month_costs[["payroll_eur", "rent_eur", "logistics_eur",
                                                                  "marketing_eur", "other_operating_eur"]].sum(axis=1)
    monthly_cost_changes = per_month_costs.melt(
        id_vars="month", value_vars=COST_COLUMNS, var_name="cost_category", value_name="amount_eur"
    ).sort_values(["cost_category", "month"])
    monthly_cost_changes["change_eur"] = monthly_cost_changes.groupby("cost_category")["amount_eur"].diff()
    previous_cost = monthly_cost_changes.groupby("cost_category")["amount_eur"].shift()
    monthly_cost_changes["change_pct"] = _safe_divide(
        monthly_cost_changes["change_eur"], previous_cost
    ) * 100
    monthly_cost_changes["cost_category"] = monthly_cost_changes["cost_category"].map(COST_LABELS)
    cost_summary = pd.DataFrame({
        "Cost category": [COST_LABELS[column] for column in COST_COLUMNS],
        "Total (EUR)": [monthly[column].sum() for column in COST_COLUMNS],
        "Percentage base": ["Revenue"] + ["Operating expenses"] * (len(COST_COLUMNS) - 1),
    })
    percentage_denominators = [monthly["revenue_eur"].sum()] + [
        monthly["operating_expenses_eur"].sum()
    ] * (len(COST_COLUMNS) - 1)
    cost_summary["Share of base (%)"] = (
        _safe_divide(cost_summary["Total (EUR)"], percentage_denominators) * 100
    )
    annual_costs = monthly.assign(year=monthly["month"].dt.year).groupby("year")[COST_COLUMNS].sum().reset_index()
    annual_costs["operating_expenses_eur"] = annual_costs[["payroll_eur", "rent_eur", "logistics_eur",
                                                          "marketing_eur", "other_operating_eur"]].sum(axis=1)

    total_revenue = monthly["revenue_eur"].sum()
    total_gp = monthly["gross_profit_eur"].sum()
    total_opex = monthly["operating_expenses_eur"].sum()
    total_ebitda = monthly["ebitda_eur"].sum()
    totals = {
        "revenue_eur": total_revenue, "gross_profit_eur": total_gp,
        "gross_profit_margin_pct": float(_safe_divide(total_gp, total_revenue) * 100),
        "operating_expenses_eur": total_opex, "ebitda_eur": total_ebitda,
        "ebitda_margin_pct": float(_safe_divide(total_ebitda, total_revenue) * 100),
        "transactions": int(monthly["transactions"].sum()), "units_sold": int(monthly["units_sold"].sum()),
        "visitors": int(monthly["visitors"].sum()),
        "average_basket_eur": float(_safe_divide(total_revenue, monthly["transactions"].sum())),
        "conversion_rate_pct": float(_safe_divide(monthly["transactions"].sum(), monthly["visitors"].sum()) * 100),
        "inventory_loss_eur": monthly["inventory_loss_eur"].sum(),
    }
    return {"monthly": monthly, "monthly_summary": monthly_summary, "annual_summary": annual_summary,
            "annual_costs": annual_costs, "monthly_costs": per_month_costs,
            "monthly_cost_changes": monthly_cost_changes, "cost_summary": cost_summary,
            "store_summary": store_summary, "totals": totals}
