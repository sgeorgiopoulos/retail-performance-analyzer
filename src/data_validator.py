"""Check workbook structure and data quality without changing source values."""

import pandas as pd

from .data_loader import SHEETS


REQUIRED_COLUMNS = {
    "Stores": ["store_id", "store_name", "city"],
    "Sales": ["month", "store_id", "revenue_eur", "transactions", "units_sold"],
    "Traffic": ["month", "store_id", "visitors"],
    "Costs": ["month", "store_id", "cogs_eur", "payroll_eur", "rent_eur",
              "logistics_eur", "marketing_eur", "other_operating_eur"],
    "Inventory": ["month", "store_id", "inventory_loss_eur"],
}
MONTHLY_SHEETS = SHEETS[1:]
NUMERIC_COLUMNS = {
    "Sales": ["revenue_eur", "transactions", "units_sold"],
    "Traffic": ["visitors"],
    "Costs": ["cogs_eur", "payroll_eur", "rent_eur", "logistics_eur",
              "marketing_eur", "other_operating_eur"],
    "Inventory": ["inventory_loss_eur"],
}
COUNT_COLUMNS = {"Sales": ["transactions", "units_sold"], "Traffic": ["visitors"]}


def validate_data(data: dict[str, pd.DataFrame]) -> dict:
    """Return critical errors, warnings, and basic completeness counts."""
    errors: list[str] = []
    warnings: list[str] = []
    completeness: dict[str, dict[str, int]] = {}

    workbook_sheets = data.get("_workbook_sheets")
    if workbook_sheets is not None and set(workbook_sheets) != set(SHEETS):
        missing = sorted(set(SHEETS) - set(workbook_sheets))
        extra = sorted(set(workbook_sheets) - set(SHEETS))
        details = []
        if missing:
            details.append(f"missing: {', '.join(missing)}")
        if extra:
            details.append(f"unexpected: {', '.join(extra)}")
        errors.append("The workbook must contain exactly the five required worksheets (" + "; ".join(details) + ").")

    for sheet in SHEETS:
        frame = data.get(sheet)
        if frame is None:
            errors.append(f"Missing worksheet: {sheet}.")
            continue
        if frame.empty:
            errors.append(f"Worksheet '{sheet}' is missing or empty.")
            continue
        missing_columns = [column for column in REQUIRED_COLUMNS[sheet] if column not in frame.columns]
        if missing_columns:
            errors.append(f"Worksheet '{sheet}' is missing columns: {', '.join(missing_columns)}.")
            continue
        null_count = int(frame[REQUIRED_COLUMNS[sheet]].isna().sum().sum())
        blank_text = [column for column in REQUIRED_COLUMNS[sheet]
                      if frame[column].dtype == "object" or pd.api.types.is_string_dtype(frame[column].dtype)]
        for column in blank_text:
            null_count += int(frame[column].astype("string").str.strip().eq("").sum())
        completeness[sheet] = {"rows": len(frame), "missing_required_values": null_count}
        if null_count:
            errors.append(f"Worksheet '{sheet}' contains {null_count} missing required value(s).")

    if errors:
        return {"errors": errors, "warnings": warnings, "completeness": completeness}

    stores = data["Stores"]
    if stores["store_id"].isna().any() or stores["store_id"].astype(str).str.strip().eq("").any():
        errors.append("The Stores worksheet contains an invalid store identifier.")
    if stores["store_id"].duplicated().any():
        errors.append("The Stores worksheet contains duplicate store_id values.")
    known_ids = set(stores["store_id"].astype(str))
    monthly_keys: dict[str, set[tuple[str, pd.Timestamp]]] = {}

    for sheet in MONTHLY_SHEETS:
        frame = data[sheet]
        if frame["month"].isna().any():
            errors.append(f"Worksheet '{sheet}' contains invalid month values.")
        elif not frame["month"].dt.is_month_start.all():
            errors.append(f"Worksheet '{sheet}' month values must be the first day of each month.")

        if frame["store_id"].isna().any() or frame["store_id"].astype(str).str.strip().eq("").any():
            errors.append(f"Worksheet '{sheet}' contains an invalid store identifier.")
        unknown = set(frame["store_id"].dropna().astype(str)) - known_ids
        if unknown:
            errors.append(f"Worksheet '{sheet}' refers to unknown store_id values: {', '.join(sorted(unknown))}.")
        if frame.duplicated(["store_id", "month"]).any():
            errors.append(f"Worksheet '{sheet}' contains duplicate store/month combinations.")
        monthly_keys[sheet] = set(zip(frame["store_id"].astype(str), frame["month"]))

        for column in NUMERIC_COLUMNS[sheet]:
            values = pd.to_numeric(frame[column], errors="coerce")
            invalid = values.isna().sum()
            if invalid:
                errors.append(f"Worksheet '{sheet}' column '{column}' contains {invalid} non-numeric or invalid value(s).")
            elif (values < 0).any():
                errors.append(f"Worksheet '{sheet}' column '{column}' contains negative values.")
            elif column in COUNT_COLUMNS.get(sheet, []) and ((values % 1) != 0).any():
                errors.append(f"Worksheet '{sheet}' column '{column}' must contain whole-number counts.")

    if monthly_keys and any(keys != monthly_keys["Sales"] for keys in monthly_keys.values()):
        errors.append("Sales, Traffic, Costs, and Inventory must cover the same store/month combinations.")

    sales = data["Sales"]
    traffic = data["Traffic"]
    if pd.to_numeric(sales["revenue_eur"], errors="coerce").eq(0).any():
        warnings.append("Zero revenue values prevent margin percentages from being calculated for those records.")
    if pd.to_numeric(sales["transactions"], errors="coerce").eq(0).any():
        warnings.append("Zero transaction values prevent average basket value and units per transaction from being calculated for those records.")
    if pd.to_numeric(traffic["visitors"], errors="coerce").eq(0).any():
        warnings.append("Zero visitor values prevent conversion rates from being calculated for those records.")
    joined = sales[["store_id", "month", "transactions"]].merge(
        traffic[["store_id", "month", "visitors"]], on=["store_id", "month"], how="inner"
    )
    if (joined["transactions"] > joined["visitors"]).any():
        warnings.append("Some store/month records have more transactions than visits.")

    return {"errors": errors, "warnings": warnings, "completeness": completeness}
