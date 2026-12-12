"""Read the five worksheets used by the analyzer."""

from pathlib import Path

import pandas as pd


SHEETS = ("Stores", "Sales", "Traffic", "Costs", "Inventory")


def load_data(file_path: str | Path) -> dict[str, pd.DataFrame]:
    """Load every available worksheet, preserving missing sheets for validation."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Excel workbook not found: {path}")

    try:
        workbook = pd.ExcelFile(path, engine="openpyxl")
        data = {
            sheet: pd.read_excel(workbook, sheet_name=sheet)
            if sheet in workbook.sheet_names
            else pd.DataFrame()
            for sheet in SHEETS
        }
        data["_workbook_sheets"] = workbook.sheet_names
    except Exception as exc:
        raise ValueError(f"Could not read the Excel workbook: {exc}") from exc

    if "store_id" in data["Stores"].columns:
        data["Stores"]["store_id"] = data["Stores"]["store_id"].astype("string").str.strip()

    for sheet in SHEETS[1:]:
        frame = data[sheet]
        if "store_id" in frame.columns:
            frame["store_id"] = frame["store_id"].astype("string").str.strip()
        if "month" in frame.columns:
            frame["month"] = pd.to_datetime(frame["month"], errors="coerce")

    return data
