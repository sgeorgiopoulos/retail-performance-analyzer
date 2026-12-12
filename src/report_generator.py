"""Build a structured, locally viewable HTML performance report."""

from datetime import datetime
from html import escape
from pathlib import Path

import pandas as pd


EURO = lambda value: "N/A" if pd.isna(value) else f"EUR {value:,.0f}"
PERCENT = lambda value: "N/A" if pd.isna(value) else f"{value:,.1f}%"
INTEGER = lambda value: "N/A" if pd.isna(value) else f"{value:,.0f}"
DECIMAL = lambda value: "N/A" if pd.isna(value) else f"{value:,.2f}"


def _table(frame: pd.DataFrame, formats: dict[str, str] | None = None) -> str:
    """Render a sortable, escaped HTML table with formatted display values."""
    formats = formats or {}
    formatted = frame.copy()
    for column, kind in formats.items():
        if column in formatted:
            formatter = {
                "euro": EURO,
                "percent": PERCENT,
                "decimal": DECIMAL,
                "integer": INTEGER,
            }[kind]
            formatted[column] = formatted[column].map(formatter)
    html_table = formatted.to_html(index=False, border=0, classes="data-table", escape=True, na_rep="N/A")
    return html_table.replace("<table ", '<table data-sortable="true" ', 1)


def _formats(frame: pd.DataFrame, euro: set[str] | None = None,
             percent: set[str] | None = None, integer: set[str] | None = None) -> dict[str, str]:
    """Create a table format map using display column names."""
    result = {column: "euro" for column in (euro or set())}
    result.update({column: "percent" for column in (percent or set())})
    result.update({column: "integer" for column in (integer or set())})
    return {column: kind for column, kind in result.items() if column in frame.columns}


def _chart(path: str, alt: str, note: str) -> str:
    source = escape(path, quote=True)
    return (
        f'<figure class="chart-card"><img src="{source}" alt="{escape(alt, quote=True)}" '
        f'loading="lazy"><figcaption>{escape(note)}</figcaption></figure>'
    )


def generate_report(results: dict, chart_paths: dict[str, str], validation_results: dict,
                    output_path: str | Path, interactive_charts: dict[str, str] | None = None) -> Path:
    """Write the dashboard-style report and return its absolute path."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    monthly = results["monthly_summary"].sort_values("month").copy()
    annual = results["annual_summary"].copy()
    stores = results["store_summary"].copy()
    interactive_charts = interactive_charts or {}
    totals = results["totals"]
    start = monthly["month"].min().strftime("%B %Y")
    end = monthly["month"].max().strftime("%B %Y")
    peak_month = monthly.loc[monthly["revenue_eur"].idxmax()]
    leading_store = stores.loc[stores["revenue_eur"].idxmax()]

    def report_chart(key: str, alt: str, note: str) -> str:
        svg = interactive_charts.get(key)
        if svg:
            return (f'<figure class="chart-card"><div class="interactive-chart">{svg}</div>'
                    f'<figcaption>{escape(note)}</figcaption></figure>')
        return _chart(chart_paths[key], alt, note)

    monthly_view = monthly[["month", "revenue_eur", "change_eur", "change_pct", "gross_profit_eur",
                            "ebitda_eur", "ebitda_margin_pct", "transactions", "units_sold",
                            "units_per_transaction", "visitors", "conversion_rate_pct",
                            "inventory_loss_eur"]].copy()
    monthly_view["month"] = monthly_view["month"].dt.strftime("%b %Y")
    monthly_view = monthly_view.rename(columns={
        "month": "Month", "revenue_eur": "Revenue (EUR)", "change_eur": "Revenue change (EUR)",
        "change_pct": "Revenue change (%)", "gross_profit_eur": "Gross profit (EUR)",
        "ebitda_eur": "EBITDA (EUR)", "ebitda_margin_pct": "EBITDA margin (%)",
        "transactions": "Transactions", "units_sold": "Units sold",
        "units_per_transaction": "Units per transaction", "visitors": "Store visits",
        "conversion_rate_pct": "Conversion rate (%)", "inventory_loss_eur": "Inventory losses (EUR)",
    })

    annual_view = annual.rename(columns={
        "year": "Year", "months": "Months", "revenue_eur": "Revenue (EUR)",
        "gross_profit_eur": "Gross profit (EUR)", "gross_profit_margin_pct": "Gross profit margin (%)",
        "operating_expenses_eur": "Operating expenses (EUR)", "ebitda_eur": "EBITDA (EUR)",
        "ebitda_margin_pct": "EBITDA margin (%)", "revenue_yoy_pct": "Revenue YoY (%)",
        "ebitda_yoy_pct": "EBITDA YoY (%)", "transactions": "Transactions", "units_sold": "Units sold",
        "visitors": "Store visits", "inventory_loss_eur": "Inventory losses (EUR)",
        "average_monthly_revenue_eur": "Avg. monthly revenue (EUR)",
        "average_monthly_ebitda_eur": "Avg. monthly EBITDA (EUR)",
    })

    store_view = stores.rename(columns={
        "store_id": "Store ID", "store_name": "Store", "city": "City", "revenue_eur": "Revenue (EUR)",
        "transactions": "Transactions", "units_sold": "Units sold", "visitors": "Store visits",
        "gross_profit_eur": "Gross profit (EUR)", "gross_profit_margin_pct": "Gross profit margin (%)",
        "operating_expenses_eur": "Operating expenses (EUR)", "ebitda_eur": "EBITDA (EUR)",
        "ebitda_margin_pct": "EBITDA margin (%)", "conversion_rate_pct": "Conversion rate (%)",
        "average_basket_eur": "Average basket (EUR)", "inventory_loss_eur": "Inventory losses (EUR)",
    })

    store_financial = store_view[["Store ID", "Store", "City", "Revenue (EUR)",
                                  "Gross profit (EUR)", "Gross profit margin (%)",
                                  "Operating expenses (EUR)", "EBITDA (EUR)", "EBITDA margin (%)"]]
    store_sales = store_view[["Store ID", "Store", "Transactions", "Units sold", "Store visits",
                              "Average basket (EUR)", "Conversion rate (%)"]]
    store_inventory = store_view[["Store ID", "Store", "City", "Inventory losses (EUR)"]]

    cost_summary = results["cost_summary"].copy()
    annual_costs = results["annual_costs"].rename(columns={
        "year": "Year", "cogs_eur": "COGS (EUR)", "payroll_eur": "Payroll (EUR)",
        "rent_eur": "Rent (EUR)", "logistics_eur": "Logistics (EUR)",
        "marketing_eur": "Marketing (EUR)", "other_operating_eur": "Other operating (EUR)",
        "operating_expenses_eur": "Operating expenses (EUR)",
    })
    monthly_costs = results["monthly_costs"].copy()
    monthly_costs["month"] = monthly_costs["month"].dt.strftime("%b %Y")
    monthly_costs = monthly_costs.rename(columns={
        "month": "Month", "cogs_eur": "COGS (EUR)", "payroll_eur": "Payroll (EUR)",
        "rent_eur": "Rent (EUR)", "logistics_eur": "Logistics (EUR)",
        "marketing_eur": "Marketing (EUR)", "other_operating_eur": "Other operating (EUR)",
        "operating_expenses_eur": "Operating expenses (EUR)",
    })
    cost_changes = results["monthly_cost_changes"].copy()
    cost_changes["month"] = cost_changes["month"].dt.strftime("%b %Y")
    cost_changes = cost_changes.rename(columns={
        "month": "Month", "cost_category": "Cost category", "amount_eur": "Amount (EUR)",
        "change_eur": "Change (EUR)", "change_pct": "Change (%)",
    })
    inventory_monthly = monthly[["month", "inventory_loss_eur"]].copy()
    inventory_monthly["month"] = inventory_monthly["month"].dt.strftime("%b %Y")
    inventory_monthly = inventory_monthly.rename(columns={
        "month": "Month", "inventory_loss_eur": "Inventory losses (EUR)",
    })

    revenue_cards = [
        ("Total revenue", EURO(totals["revenue_eur"]), "Across the full reporting period"),
        ("Annual revenue growth", PERCENT(annual.iloc[-1]["revenue_yoy_pct"]), "Latest complete year vs. prior year"),
        ("Highest revenue month", EURO(peak_month["revenue_eur"]), peak_month["month"].strftime("%B %Y")),
        ("Leading store by revenue", EURO(leading_store["revenue_eur"]), escape(leading_store["store_name"])),
    ]
    revenue_card_html = "".join(
        f'<article class="metric-card"><span>{escape(label)}</span><strong>{escape(value)}</strong>'
        f'<small>{detail}</small></article>' for label, value, detail in revenue_cards
    )
    primary_kpis = [
        ("Revenue", totals["revenue_eur"], EURO),
        ("Gross profit", totals["gross_profit_eur"], EURO),
        ("Gross margin", totals["gross_profit_margin_pct"], PERCENT),
        ("EBITDA", totals["ebitda_eur"], EURO),
        ("EBITDA margin", totals["ebitda_margin_pct"], PERCENT),
        ("Operating expenses", totals["operating_expenses_eur"], EURO),
        ("Transactions", totals["transactions"], INTEGER),
        ("Store visits", totals["visitors"], INTEGER),
    ]
    kpi_html = "".join(
        f'<article class="kpi-card"><span>{escape(label)}</span><strong>{escape(formatter(value))}</strong></article>'
        for label, value, formatter in primary_kpis
    )

    validation_errors = validation_results.get("errors", [])
    validation_warnings = validation_results.get("warnings", [])
    quality_items = validation_errors + validation_warnings
    if quality_items:
        quality_html = "".join(
            f'<li class="quality-item {"error" if item in validation_errors else "warning"}">'
            f'<span class="quality-mark">{"Error" if item in validation_errors else "Warning"}</span>'
            f'<span>{escape(item)}</span></li>' for item in quality_items
        )
    else:
        quality_html = '<li class="quality-item success"><span class="quality-mark">Clear</span>' \
                       '<span>No critical errors or warnings were reported.</span></li>'
    completeness = pd.DataFrame([
        {"Worksheet": name, "Rows": info["rows"], "Missing required values": info["missing_required_values"]}
        for name, info in validation_results.get("completeness", {}).items()
    ])

    annual_formats = _formats(annual_view,
        euro={"Revenue (EUR)", "Gross profit (EUR)", "Operating expenses (EUR)", "EBITDA (EUR)",
              "Inventory losses (EUR)", "Avg. monthly revenue (EUR)", "Avg. monthly EBITDA (EUR)"},
        percent={"Gross profit margin (%)", "EBITDA margin (%)", "Revenue YoY (%)", "EBITDA YoY (%)"},
        integer={"Months", "Transactions", "Units sold", "Store visits"})
    monthly_formats = _formats(monthly_view,
        euro={"Revenue (EUR)", "Revenue change (EUR)", "Gross profit (EUR)", "EBITDA (EUR)", "Inventory losses (EUR)"},
        percent={"Revenue change (%)", "EBITDA margin (%)", "Conversion rate (%)"},
        integer={"Transactions", "Units sold", "Store visits"})
    store_formats = _formats(store_financial,
        euro={"Revenue (EUR)", "Gross profit (EUR)", "Operating expenses (EUR)", "EBITDA (EUR)"},
        percent={"Gross profit margin (%)", "EBITDA margin (%)"})
    sales_formats = _formats(store_sales,
        euro={"Average basket (EUR)"}, percent={"Conversion rate (%)"},
        integer={"Transactions", "Units sold", "Store visits"})
    cost_formats = _formats(cost_summary, euro={"Total (EUR)"}, percent={"Share of base (%)"})
    annual_cost_formats = _formats(annual_costs,
        euro={name for name in annual_costs.columns if name.endswith("(EUR)")})
    monthly_cost_formats = _formats(monthly_costs,
        euro={name for name in monthly_costs.columns if name.endswith("(EUR)")})
    change_formats = _formats(cost_changes,
        euro={"Amount (EUR)", "Change (EUR)"}, percent={"Change (%)"})
    inventory_formats = _formats(inventory_monthly, euro={"Inventory losses (EUR)"})
    store_inventory_formats = _formats(store_inventory, euro={"Inventory losses (EUR)"})

    completeness_html = _table(completeness) if not completeness.empty else "<p>No completeness details are available.</p>"
    generated_at = datetime.now().astimezone()
    generated = generated_at.strftime("%d %B %Y, %H:%M") + generated_at.strftime(" (UTC%z)")
    period = f"{start} - {end}"
    store_count = stores["store_id"].nunique()
    month_count = monthly["month"].nunique()

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:,">
  <title>Retail Business Performance | Performance report</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #172f46;
      --text: #334b60;
      --muted: #718397;
      --green: #2e7d5b;
      --blue: #3977a8;
      --canvas: #f3f6f8;
      --surface: #ffffff;
      --line: #e2e9ee;
      --soft-green: #eaf3ee;
      --soft-blue: #edf3f8;
      --amber: #a76a1d;
      --soft-amber: #fbf3e8;
      --red: #a34545;
      --soft-red: #faeeee;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; scroll-padding-top: 24px; }}
    body {{ margin: 0; background: var(--canvas); color: var(--ink); font: 14px/1.55 "Segoe UI", Arial, sans-serif; }}
    a {{ color: inherit; text-decoration: none; }}
    button {{ font: inherit; }}
    .app {{ min-height: 100vh; }}
    .sidebar {{ position: fixed; inset: 0 auto 0 0; z-index: 3; width: 238px; padding: 28px 18px; background: var(--surface); border-right: 1px solid var(--line); display: flex; flex-direction: column; }}
    .brand {{ display: flex; align-items: center; gap: 12px; padding: 2px 8px 26px; border-bottom: 1px solid var(--line); }}
    .brand-mark {{ width: 36px; height: 36px; display: grid; place-items: center; border-radius: 11px; background: var(--ink); color: white; font-size: 15px; font-weight: 700; letter-spacing: -.05em; }}
    .brand-name {{ font-size: 13px; font-weight: 700; line-height: 1.3; }}
    .brand-subtitle {{ color: var(--muted); font-size: 11px; margin-top: 3px; }}
    .nav-label {{ margin: 25px 9px 10px; color: var(--muted); font-size: 10px; text-transform: uppercase; letter-spacing: .12em; font-weight: 700; }}
    .nav {{ display: grid; gap: 4px; }}
    .nav a {{ padding: 10px 11px; border-radius: 8px; color: #53687b; font-size: 12px; font-weight: 600; transition: background .15s, color .15s; }}
    .nav a:hover, .nav a.active {{ background: var(--soft-green); color: var(--green); }}
    .sidebar-foot {{ margin-top: auto; padding: 15px 9px 0; border-top: 1px solid var(--line); color: var(--muted); font-size: 11px; }}
    .main {{ margin-left: 238px; padding: 27px clamp(22px, 4vw, 58px) 48px; }}
    .page {{ max-width: 1440px; margin: 0 auto; }}
    .topline {{ display: flex; justify-content: space-between; align-items: center; gap: 18px; margin: 0 2px 17px; color: var(--muted); font-size: 11px; }}
    .topline strong {{ color: var(--text); font-weight: 600; }}
    .hero {{ padding: 27px 31px; border: 1px solid var(--line); border-radius: 15px; background: var(--surface); box-shadow: 0 4px 14px rgba(23,47,70,.025); }}
    .eyebrow {{ color: var(--green); font-size: 10px; text-transform: uppercase; letter-spacing: .14em; font-weight: 750; }}
    h1 {{ margin: 6px 0 5px; font-size: clamp(25px, 3vw, 34px); line-height: 1.2; letter-spacing: -.035em; }}
    .hero-copy {{ margin: 0; color: var(--muted); font-size: 13px; }}
    .hero-meta {{ display: flex; flex-wrap: wrap; gap: 9px 24px; margin-top: 22px; color: var(--muted); font-size: 11px; }}
    .hero-meta b {{ color: var(--text); font-weight: 650; }}
    .hero-facts {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
    .fact-chip {{ display: inline-flex; gap: 7px; align-items: center; border: 1px solid var(--line); background: #fbfcfd; border-radius: 99px; padding: 6px 10px; color: var(--text); font-size: 11px; }}
    .fact-chip strong {{ color: var(--green); }}
    .section {{ margin-top: 24px; scroll-margin-top: 22px; }}
    .section-head {{ display: flex; align-items: end; justify-content: space-between; gap: 18px; margin: 0 2px 12px; }}
    .section-title {{ margin: 0; font-size: 19px; line-height: 1.25; letter-spacing: -.02em; }}
    .section-description {{ margin: 4px 0 0; color: var(--muted); font-size: 12px; }}
    .section-index {{ color: #a6b3be; font-size: 11px; font-weight: 700; letter-spacing: .1em; }}
    .panel {{ border: 1px solid var(--line); border-radius: 13px; background: var(--surface); box-shadow: 0 4px 14px rgba(23,47,70,.025); }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 11px; }}
    .kpi-card {{ min-height: 91px; padding: 15px 16px; border: 1px solid var(--line); border-radius: 11px; background: var(--surface); }}
    .kpi-card span, .metric-card span {{ display: block; color: var(--muted); font-size: 11px; }}
    .kpi-card strong {{ display: block; margin-top: 8px; color: var(--ink); font-size: 19px; line-height: 1.2; letter-spacing: -.025em; font-variant-numeric: tabular-nums; }}
    .metric-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 12px; }}
    .metric-card {{ padding: 14px 16px; border: 1px solid var(--line); border-radius: 11px; background: var(--surface); }}
    .metric-card strong {{ display: block; margin-top: 6px; color: var(--ink); font-size: 18px; font-variant-numeric: tabular-nums; }}
    .metric-card small {{ display: block; margin-top: 4px; color: var(--muted); font-size: 10px; }}
    .chart-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }}
    .chart-grid > .chart-card:only-child {{ grid-column: 1 / -1; }}
    .chart-card {{ min-width: 0; margin: 0; padding: 13px 15px 10px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); }}
    .chart-card img {{ display: block; width: 100%; height: auto; }}
    .interactive-chart {{ width: 100%; }} .interactive-svg {{ display: block; width: 100%; height: auto; overflow: visible; }}
    .chart-card figcaption {{ padding: 1px 5px 3px; color: var(--muted); font-size: 10px; }}
    .table-panel {{ margin-top: 12px; padding: 16px 18px; }}
    .table-panel h3, .subheading {{ margin: 0 0 10px; color: var(--ink); font-size: 13px; }}
    .table-wrap {{ overflow: auto; max-width: 100%; border: 1px solid var(--line); border-radius: 9px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 11px; white-space: nowrap; }}
    th, td {{ padding: 9px 11px; border-bottom: 1px solid #edf1f4; text-align: left; }}
    th {{ position: sticky; top: 0; z-index: 1; background: #f5f8fa; color: #617488; font-size: 9px; letter-spacing: .045em; text-transform: uppercase; }}
    th[role="button"] {{ cursor: pointer; }}
    th[role="button"]:hover {{ color: var(--green); }}
    td {{ color: #344b5e; font-variant-numeric: tabular-nums; }}
    tbody tr:nth-child(even) {{ background: #fafcfd; }}
    tbody tr:hover {{ background: #f1f7f4; }}
    tbody tr:last-child td {{ border-bottom: 0; }}
    details {{ margin-top: 10px; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }}
    details summary {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 12px 15px; color: var(--text); font-size: 11px; font-weight: 650; cursor: pointer; list-style: none; }}
    details summary::-webkit-details-marker {{ display: none; }}
    details summary::after {{ content: "+"; color: var(--green); font-size: 18px; font-weight: 400; line-height: 1; }}
    details[open] summary::after {{ content: "-"; }}
    .details-content {{ padding: 0 13px 13px; }}
    .details-content .table-wrap {{ max-height: 380px; }}
    .details-note {{ margin: 0 0 10px; color: var(--muted); font-size: 10px; }}
    .summary-cards {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }}
    .summary-card {{ padding: 15px; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }}
    .summary-card strong {{ display: block; color: var(--ink); font-size: 17px; }}
    .summary-card span {{ display: block; color: var(--muted); font-size: 10px; margin-top: 4px; }}
    .callout {{ padding: 13px 15px; border-left: 3px solid var(--green); border-radius: 0 8px 8px 0; background: var(--soft-green); color: #385e4c; font-size: 11px; }}
    .quality-list {{ display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }}
    .quality-item {{ display: flex; gap: 10px; align-items: flex-start; padding: 11px 13px; border: 1px solid var(--line); border-radius: 9px; background: var(--surface); color: var(--text); font-size: 11px; }}
    .quality-mark {{ min-width: 54px; color: var(--green); font-size: 9px; font-weight: 750; text-transform: uppercase; letter-spacing: .04em; }}
    .quality-item.warning {{ background: var(--soft-amber); border-color: #efdfc4; }}
    .quality-item.warning .quality-mark {{ color: var(--amber); }}
    .quality-item.error {{ background: var(--soft-red); border-color: #f0d7d7; }}
    .quality-item.error .quality-mark {{ color: var(--red); }}
    .chart-tooltip {{ position: fixed; z-index: 20; display: none; max-width: 310px; padding: 10px 12px; border: 1px solid #d6e0e7; border-radius: 8px; background: #fff; box-shadow: 0 8px 24px rgba(23,47,70,.16); color: var(--ink); font-size: 11px; line-height: 1.55; white-space: pre-line; pointer-events: none; }}
    footer {{ padding: 25px 5px 8px; color: var(--muted); text-align: center; font-size: 10px; }}
    @media (max-width: 1120px) {{
      .sidebar {{ width: 205px; padding-inline: 13px; }} .main {{ margin-left: 205px; }}
      .kpi-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
    }}
    @media (max-width: 820px) {{
      .sidebar {{ position: sticky; inset: 0 0 auto; width: 100%; height: auto; padding: 10px 14px; border-right: 0; border-bottom: 1px solid var(--line); }}
      .brand {{ padding: 0 3px 9px; border: 0; }} .brand-mark {{ width: 30px; height: 30px; }}
      .nav-label, .sidebar-foot {{ display: none; }} .nav {{ display: flex; gap: 5px; overflow-x: auto; padding-top: 5px; }}
      .nav a {{ flex: 0 0 auto; padding: 7px 9px; font-size: 10px; }}
      .main {{ margin-left: 0; padding: 17px 14px 32px; }} .hero {{ padding: 22px; }}
      .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .metric-grid, .summary-cards {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .chart-grid {{ grid-template-columns: 1fr; }} .section-head {{ align-items: flex-start; }}
    }}
    @media print {{
      .sidebar {{ display: none; }} .main {{ margin: 0; padding: 0; }} body {{ background: white; }}
      .panel, .hero, .chart-card {{ box-shadow: none; }} details:not([open]) > :not(summary) {{ display: block; }}
      .details-content .table-wrap {{ max-height: none; overflow: visible; }}
    }}
  </style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="brand"><div class="brand-mark">RB</div><div><div class="brand-name">Retail Performance</div><div class="brand-subtitle">Business intelligence report</div></div></div>
    <div class="nav-label">Report sections</div>
    <nav class="nav" aria-label="Report sections">
      <a href="#overview">Overview</a><a href="#revenue">Revenue</a><a href="#profitability">Profitability</a>
      <a href="#costs">Cost structure</a><a href="#sales">Sales and traffic</a><a href="#stores">Store comparison</a>
      <a href="#inventory">Inventory</a><a href="#quality">Data quality</a>
    </nav>
    <div class="sidebar-foot">Quantitative reporting<br>Generated {escape(generated)}</div>
  </aside>
  <main class="main"><div class="page">
    <div class="topline"><span>RETAIL BUSINESS PERFORMANCE ANALYZER</span><strong>Static report · Offline ready</strong></div>
    <header class="hero" id="overview">
      <div class="eyebrow">Performance dashboard</div>
      <h1>Business performance report</h1>
      <p class="hero-copy">A structured view of financial results, customer activity, store comparisons and inventory losses.</p>
      <div class="hero-meta"><span>Reporting period <b>{escape(period)}</b></span><span>Stores <b>{store_count}</b></span>
        <span>Months <b>{month_count}</b></span><span>Generated <b>{escape(generated)}</b></span></div>
      <div class="hero-facts"><span class="fact-chip">Peak monthly revenue <strong>{escape(peak_month['month'].strftime('%b %Y'))}</strong></span>
        <span class="fact-chip">Highest revenue store <strong>{escape(leading_store['store_name'])}</strong></span></div>
    </header>

    <section class="section" aria-labelledby="summary-title">
      <div class="section-head"><div><h2 class="section-title" id="summary-title">Performance at a glance</h2>
        <p class="section-description">Period totals and aggregate ratios across all stores.</p></div><span class="section-index">01 / 08</span></div>
      <div class="kpi-grid">{kpi_html}</div>
    </section>

    <section class="section" id="revenue" aria-labelledby="revenue-title">
      <div class="section-head"><div><h2 class="section-title" id="revenue-title">Revenue trends</h2>
        <p class="section-description">Monthly revenue values, rolling trend and complete-period comparisons.</p></div><span class="section-index">02 / 08</span></div>
      <div class="metric-grid">{revenue_card_html}</div>
      <div class="chart-grid">{report_chart('monthly_revenue', 'Monthly revenue columns and three-month rolling average', 'Monthly values with a 3-month rolling average. Hover over a month for exact revenue, sales, and traffic figures.')}</div>
      <details><summary>Annual revenue and financial summary</summary><div class="details-content"><p class="details-note">Annual totals are shown for each available calendar year. Year-over-year percentages are shown only for adjacent complete years.</p><div class="table-wrap">{_table(annual_view, annual_formats)}</div></div></details>
      <details><summary>Monthly revenue, sales and margin data</summary><div class="details-content"><p class="details-note">Select a column heading to sort. Change values compare each month with the immediately preceding month.</p><div class="table-wrap">{_table(monthly_view, monthly_formats)}</div></div></details>
    </section>

    <section class="section" id="profitability" aria-labelledby="profitability-title">
      <div class="section-head"><div><h2 class="section-title" id="profitability-title">Profitability</h2>
        <p class="section-description">Gross profit and EBITDA calculated from reported revenue and costs.</p></div><span class="section-index">03 / 08</span></div>
      <div class="chart-grid">{report_chart('monthly_ebitda', 'Monthly EBITDA columns and EBITDA margin line', 'Monthly EBITDA and margin. Hover over a month for revenue, gross profit, expenses, and margins.')}{report_chart('monthly_ebitda_margin', 'Monthly EBITDA margin columns', 'Monthly EBITDA margin as a percentage of revenue. Hover for the exact month and values.')}</div>
      <div class="callout" style="margin-top:12px">EBITDA = revenue - COGS - payroll - rent - logistics - marketing - other operating expenses. Inventory losses are presented separately and excluded from this calculation.</div>
      <details><summary>Profitability by store</summary><div class="details-content"><p class="details-note">Store ratios are calculated from each store's total numerator and denominator.</p><div class="table-wrap">{_table(store_financial, store_formats)}</div></div></details>
    </section>

    <section class="section" id="costs" aria-labelledby="costs-title">
      <div class="section-head"><div><h2 class="section-title" id="costs-title">Cost structure</h2>
        <p class="section-description">Cost totals by category, with the percentage base shown for each measure.</p></div><span class="section-index">04 / 08</span></div>
      <div class="chart-grid">{report_chart('operating_cost_breakdown', 'Horizontal cost category bars with total amounts and relevant cost ratios', 'Hover over a category to see its amount, comparison base, and share of that base.')}</div>
      <div class="callout" style="margin-top:12px">COGS is excluded from operating expenses in the EBITDA formula. COGS is shown as a percentage of revenue; payroll, rent, logistics, marketing, and other operating expenses are shown as percentages of total operating expenses.</div>
      <div class="panel table-panel"><h3>Cost category totals</h3><div class="table-wrap">{_table(cost_summary, cost_formats)}</div></div>
      <details><summary>Annual cost totals</summary><div class="details-content"><div class="table-wrap">{_table(annual_costs, annual_cost_formats)}</div></div></details>
      <details><summary>Monthly costs by category</summary><div class="details-content"><div class="table-wrap">{_table(monthly_costs, monthly_cost_formats)}</div></div></details>
      <details><summary>Monthly absolute and percentage changes</summary><div class="details-content"><p class="details-note">The first month has no prior month for comparison and is shown as N/A.</p><div class="table-wrap">{_table(cost_changes, change_formats)}</div></div></details>
    </section>

    <section class="section" id="sales" aria-labelledby="sales-title">
      <div class="section-head"><div><h2 class="section-title" id="sales-title">Sales and customer traffic</h2>
        <p class="section-description">Transactions, units sold, store visits, average basket and aggregate conversion.</p></div><span class="section-index">05 / 08</span></div>
      <div class="summary-cards">
        <article class="summary-card"><strong>{INTEGER(totals['transactions'])}</strong><span>Completed transactions</span></article>
        <article class="summary-card"><strong>{INTEGER(totals['units_sold'])}</strong><span>Units sold</span></article>
        <article class="summary-card"><strong>{EURO(totals['average_basket_eur'])}</strong><span>Average basket value</span></article>
        <article class="summary-card"><strong>{PERCENT(totals['conversion_rate_pct'])}</strong><span>Aggregate conversion rate</span></article>
      </div>
      <div class="chart-grid" style="margin-top:12px">{report_chart('monthly_traffic', 'Monthly store visits as columns with rolling average', 'Hover over a month for visits, transactions, conversion, and the 3-month average.')}{report_chart('monthly_conversion_rate', 'Aggregate monthly conversion rate', 'Hover for monthly transactions, store visits, and the aggregate conversion rate.')}</div>
      <details><summary>Sales and customer measures by store</summary><div class="details-content"><div class="table-wrap">{_table(store_sales, sales_formats)}</div></div></details>
    </section>

    <section class="section" id="stores" aria-labelledby="stores-title">
      <div class="section-head"><div><h2 class="section-title" id="stores-title">Store comparison</h2>
        <p class="section-description">Consistent period totals for every store. Sort table columns to compare measures.</p></div><span class="section-index">06 / 08</span></div>
      <div class="chart-grid">{report_chart('revenue_by_store', 'Stores ranked by total revenue', 'Hover over a store for its city, revenue, transactions, visits, basket value, and conversion rate.')}{report_chart('ebitda_by_store', 'Stores ranked by total EBITDA', 'Hover over a store for EBITDA, margin, gross profit, and operating expenses.')}</div>
      <details><summary>Full financial comparison by store</summary><div class="details-content"><div class="table-wrap">{_table(store_financial, store_formats)}</div></div></details>
      <details><summary>Sales and customer measures by store</summary><div class="details-content"><div class="table-wrap">{_table(store_sales, sales_formats)}</div></div></details>
      <details><summary>All store performance indicators</summary><div class="details-content"><p class="details-note">All values are descriptive measures; no store classification or performance threshold is applied.</p><div class="table-wrap">{_table(store_view, _formats(store_view, euro={'Revenue (EUR)','Gross profit (EUR)','Operating expenses (EUR)','EBITDA (EUR)','Average basket (EUR)','Inventory losses (EUR)'}, percent={'Gross profit margin (%)','EBITDA margin (%)','Conversion rate (%)'}, integer={'Transactions','Units sold','Store visits'}))}</div></div></details>
    </section>

    <section class="section" id="inventory" aria-labelledby="inventory-title">
      <div class="section-head"><div><h2 class="section-title" id="inventory-title">Inventory losses</h2>
        <p class="section-description">Estimated inventory loss totals by month and store.</p></div><span class="section-index">07 / 08</span></div>
      <div class="summary-cards"><article class="summary-card"><strong>{EURO(totals['inventory_loss_eur'])}</strong><span>Total estimated inventory losses</span></article>
        <article class="summary-card"><strong>{EURO(totals['inventory_loss_eur'] / store_count if store_count else float('nan'))}</strong><span>Average loss per store over the period</span></article></div>
      <div class="chart-grid" style="margin-top:12px">{report_chart('monthly_inventory_losses', 'Monthly inventory loss columns and rolling average', 'Hover over a month for estimated inventory loss and the 3-month average.')}</div>
      <details><summary>Monthly inventory loss totals</summary><div class="details-content"><div class="table-wrap">{_table(inventory_monthly, inventory_formats)}</div></div></details>
      <details><summary>Inventory losses by store</summary><div class="details-content"><div class="table-wrap">{_table(store_inventory, store_inventory_formats)}</div></div></details>
    </section>

    <section class="section" id="quality" aria-labelledby="quality-title">
      <div class="section-head"><div><h2 class="section-title" id="quality-title">Data quality</h2>
        <p class="section-description">Workbook validation status and required-field completeness.</p></div><span class="section-index">08 / 08</span></div>
      <ul class="quality-list">{quality_html}</ul>
      <div class="panel table-panel"><h3>Worksheet completeness</h3><div class="table-wrap">{completeness_html}</div></div>
    </section>
    <footer>Retail Business Performance Analyzer · Descriptive and quantitative reporting · No automated recommendations</footer>
  </div></main>
</div>
<script>
  const chartTooltip = document.createElement('div');
  chartTooltip.className = 'chart-tooltip';
  chartTooltip.setAttribute('role', 'tooltip');
  document.body.appendChild(chartTooltip);
  const showChartTooltip = (mark, x, y) => {{
    chartTooltip.textContent = mark.getAttribute('data-tooltip') || mark.getAttribute('aria-label') || '';
    chartTooltip.style.display = 'block';
    const tip = chartTooltip.getBoundingClientRect();
    chartTooltip.style.left = `${{Math.min(x + 14, window.innerWidth - tip.width - 12)}}px`;
    chartTooltip.style.top = `${{Math.min(y + 14, window.innerHeight - tip.height - 12)}}px`;
  }};
  document.addEventListener('pointerover', event => {{
    const mark = event.target.closest('.chart-mark');
    if (mark) showChartTooltip(mark, event.clientX, event.clientY);
  }});
  document.addEventListener('pointermove', event => {{
    const mark = event.target.closest('.chart-mark');
    if (mark && chartTooltip.style.display === 'block') showChartTooltip(mark, event.clientX, event.clientY);
  }});
  document.addEventListener('pointerout', event => {{
    const mark = event.target.closest('.chart-mark');
    if (mark && !mark.contains(event.relatedTarget)) chartTooltip.style.display = 'none';
  }});
  document.addEventListener('focusin', event => {{
    const mark = event.target.closest('.chart-mark');
    if (mark) {{ const rect = mark.getBoundingClientRect(); showChartTooltip(mark, rect.left + rect.width / 2, rect.top + rect.height / 2); }}
  }});
  document.addEventListener('focusout', event => {{
    if (event.target.closest('.chart-mark')) chartTooltip.style.display = 'none';
  }});
  document.querySelectorAll('table[data-sortable]').forEach(table => {{
    table.querySelectorAll('th').forEach((heading, columnIndex) => {{
      heading.tabIndex = 0;
      heading.setAttribute('role', 'button');
      heading.setAttribute('aria-label', `Sort by ${{heading.textContent.trim()}}`);
      const sortTable = () => {{
      const body = table.tBodies[0];
      const ascending = heading.dataset.direction !== 'ascending';
      const rows = Array.from(body.rows);
      rows.sort((left, right) => {{
        const leftText = left.cells[columnIndex].textContent.trim().replaceAll(',', '').replace(/^EUR /, '');
        const rightText = right.cells[columnIndex].textContent.trim().replaceAll(',', '').replace(/^EUR /, '');
        const leftValue = Number.parseFloat(leftText.replace('%', ''));
        const rightValue = Number.parseFloat(rightText.replace('%', ''));
        const comparison = Number.isNaN(leftValue) || Number.isNaN(rightValue)
          ? leftText.localeCompare(rightText)
          : leftValue - rightValue;
        return ascending ? comparison : -comparison;
      }});
      rows.forEach(row => body.appendChild(row));
      table.querySelectorAll('th').forEach(cell => {{ cell.dataset.direction = ''; cell.removeAttribute('aria-sort'); }});
      heading.dataset.direction = ascending ? 'ascending' : 'descending';
      heading.setAttribute('aria-sort', ascending ? 'ascending' : 'descending');
      }};
      heading.addEventListener('click', sortTable);
      heading.addEventListener('keydown', event => {{
        if (event.key === 'Enter' || event.key === ' ') {{ event.preventDefault(); sortTable(); }}
      }});
    }});
  }});
  const sections = document.querySelectorAll('main .section, #overview');
  const links = document.querySelectorAll('.nav a');
  const observer = new IntersectionObserver(entries => {{
    entries.forEach(entry => {{
      if (entry.isIntersecting) {{
        links.forEach(link => link.classList.toggle('active', link.hash === `#${{entry.target.id}}`));
      }}
    }});
  }}, {{ rootMargin: '-15% 0px -72% 0px' }});
  sections.forEach(section => observer.observe(section));
</script>
</body>
</html>"""
    output.write_text(html, encoding="utf-8")
    return output.resolve()
