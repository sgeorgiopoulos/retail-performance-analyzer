# Retail Performance Analyzer

A Python reporting tool for exploring the financial and operating performance of a retail business. It reads a structured Excel workbook, validates the data, calculates summary measures, and creates a standalone HTML report with charts and store comparisons.

The included workbook contains fictional data for 15 stores from January 2024 through December 2025.

## Report preview

![Report overview with financial KPIs and monthly revenue](docs/screenshots/report-overview.png)

The report covers revenue, profitability, cost structure, sales and traffic, store comparisons, inventory losses, and data quality.

![Monthly EBITDA and margin charts](docs/screenshots/performance-sections.png)

![Cost breakdown and category totals](docs/screenshots/operating-sections.png)

![Revenue and EBITDA comparison by store](docs/screenshots/store-comparison.png)

Charts include interactive tooltips with exact values.

![Monthly chart with an interactive tooltip](docs/screenshots/interactive-hover.png)

![Workbook validation and completeness summary](docs/screenshots/data-quality.png)

## Run

Requires Python 3.11 or newer.

```bash
python -m venv .venv
```

Activate the environment and install dependencies:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

The report is written to `outputs/business_performance_report.html` and opened in the default browser. PNG chart exports are saved under `outputs/charts/`. The HTML report can be viewed offline.

## Input workbook

The default workbook is `data/retail_data.xlsx`. It must contain these worksheets and columns:

| Worksheet | Required columns |
| --- | --- |
| `Stores` | `store_id`, `store_name`, `city` |
| `Sales` | `month`, `store_id`, `revenue_eur`, `transactions`, `units_sold` |
| `Traffic` | `month`, `store_id`, `visitors` |
| `Costs` | `month`, `store_id`, `cogs_eur`, `payroll_eur`, `rent_eur`, `logistics_eur`, `marketing_eur`, `other_operating_eur` |
| `Inventory` | `month`, `store_id`, `inventory_loss_eur` |

Each monthly worksheet must have one row for every store and month. Dates must be the first day of the month; store IDs must match the `Stores` sheet; counts and monetary values must be non-negative. The validator checks worksheet structure, missing values, duplicate records, and matching store/month coverage. Critical errors stop the analysis; warnings appear in the report.

## Measures

- Gross profit = revenue - cost of goods sold (COGS)
- EBITDA = gross profit - operating expenses
- Gross profit and EBITDA margins = corresponding profit / revenue
- Average basket value = revenue / transactions
- Conversion rate = transactions / store visits
- Cost shares use revenue as the base for COGS and total operating expenses for other expense categories

Ratios use aggregate totals and show as N/A when the denominator is zero. Year-over-year changes are shown only for adjacent complete calendar years.

Inventory losses are reported separately and excluded from EBITDA. Expense inputs do not include depreciation, amortization, interest, or income taxes. The resulting EBITDA is therefore based only on the expense categories in the workbook. Store visits may not represent unique people, so conversion rates depend on how visits and transactions are recorded.

## Project files

```text
data/       Sample Excel workbook
docs/       Report screenshots
outputs/    Generated HTML report and chart exports
src/        Data loading, validation, analysis, charts, and report generation
tests/      Unit tests for financial calculations
run.py      Application entry point
```

The included data is synthetic and is intended for demonstration, not business decisions.
