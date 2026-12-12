"""Create consistent, report-ready charts with Matplotlib."""

from pathlib import Path
from html import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter


NAVY = "#17324D"
BLUE = "#3977A8"
GREEN = "#2E7D5B"
LIGHT_GREEN = "#DCEDE5"
AMBER = "#D38A35"
SLATE = "#65798B"
GRID = "#E7EDF2"
TEXT = "#33485B"


def _money_axis(value: float, _position: int) -> str:
    if abs(value) >= 1_000_000:
        return f"EUR {value / 1_000_000:.1f}m"
    if abs(value) >= 1_000:
        return f"EUR {value / 1_000:.0f}k"
    return f"EUR {value:,.0f}"


def _configure_axis(axis: plt.Axes) -> None:
    axis.set_axisbelow(True)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.spines["left"].set_color(GRID)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(colors=TEXT, labelsize=9, length=0, pad=8)
    axis.xaxis.label.set_color(TEXT)
    axis.yaxis.label.set_color(TEXT)


def create_charts(results: dict, output_dir: str | Path) -> dict[str, str]:
    """Save the nine report charts and return paths relative to the HTML report."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    monthly = results["monthly_summary"].sort_values("month").copy()
    stores = results["store_summary"].copy()
    charts: dict[str, str] = {}
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titleweight": "semibold",
        "axes.labelsize": 9,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })

    def save(name: str, figure: plt.Figure) -> None:
        figure.tight_layout(pad=1.5)
        figure.savefig(output / name, dpi=180, bbox_inches="tight")
        plt.close(figure)
        charts[name.removesuffix(".png")] = f"charts/{name}"

    def format_months(axis: plt.Axes) -> None:
        axis.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
        axis.tick_params(axis="x", labelrotation=0)
        axis.set_xlim(dates.iloc[0] - pd.Timedelta(days=15), dates.iloc[-1] + pd.Timedelta(days=15))

    # Revenue columns retain each month's value; the green line shows a short rolling average.
    figure, axis = plt.subplots(figsize=(10.5, 4.0))
    dates = monthly["month"]
    revenue = monthly["revenue_eur"]
    axis.bar(dates, revenue, width=20, color=BLUE, alpha=0.88, label="Monthly revenue")
    average = revenue.rolling(3, min_periods=1).mean()
    axis.plot(dates, average, color=GREEN, linewidth=2.4, marker="o", markersize=3.5,
              label="3-month average", zorder=4)
    axis.yaxis.set_major_formatter(FuncFormatter(_money_axis))
    axis.set_ylabel("Revenue (EUR)", labelpad=12)
    axis.set_title("Revenue by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    axis.legend(frameon=False, loc="upper left", ncol=2, labelcolor=TEXT)
    axis.annotate(_money_axis(revenue.iloc[-1], 0), (dates.iloc[-1], revenue.iloc[-1]),
                  xytext=(8, 8), textcoords="offset points", color=NAVY, fontsize=9, fontweight="bold")
    save("monthly_revenue.png", figure)

    # Profit uses columns, while margin uses a secondary axis for a clear scale comparison.
    figure, axis = plt.subplots(figsize=(10.5, 4.0))
    axis.bar(dates, monthly["ebitda_eur"], width=20, color=GREEN, alpha=0.9, label="EBITDA")
    axis.axhline(0, color=SLATE, linewidth=0.8)
    axis.yaxis.set_major_formatter(FuncFormatter(_money_axis))
    axis.set_ylabel("EBITDA (EUR)", labelpad=12)
    margin_axis = axis.twinx()
    margin_axis.plot(dates, monthly["ebitda_margin_pct"], color=AMBER, linewidth=2.1,
                     marker="D", markersize=3.5, label="EBITDA margin")
    margin_axis.set_ylabel("EBITDA margin (%)", color=AMBER, labelpad=12)
    margin_axis.tick_params(axis="y", colors=AMBER, labelsize=9, length=0, pad=8)
    margin_axis.spines["top"].set_visible(False)
    margin_axis.spines["right"].set_color(GRID)
    margin_axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    axis.set_title("EBITDA and margin by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    handles, labels = axis.get_legend_handles_labels()
    extra_handles, extra_labels = margin_axis.get_legend_handles_labels()
    axis.legend(handles + extra_handles, labels + extra_labels, frameon=False, loc="upper left",
                ncol=2, labelcolor=TEXT)
    save("monthly_ebitda.png", figure)

    # Margin is presented as a rate chart with a zero reference and direct latest-period label.
    figure, axis = plt.subplots(figsize=(10.5, 3.7))
    margins = monthly["ebitda_margin_pct"]
    colors = [GREEN if value >= 0 else AMBER for value in margins]
    axis.bar(dates, margins, width=20, color=colors, alpha=0.88)
    axis.axhline(0, color=SLATE, linewidth=0.8)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    axis.set_ylabel("EBITDA margin", labelpad=12)
    axis.set_title("EBITDA margin by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    axis.annotate(f"{margins.iloc[-1]:.1f}%", (dates.iloc[-1], margins.iloc[-1]),
                  xytext=(8, 7), textcoords="offset points", color=NAVY, fontsize=9, fontweight="bold")
    save("monthly_ebitda_margin.png", figure)

    # The cost summary includes COGS; percentages show each category against operating expenses.
    figure, axis = plt.subplots(figsize=(10.5, 4.2))
    cost = results["cost_summary"].sort_values("Total (EUR)")
    bars = axis.barh(cost["Cost category"], cost["Total (EUR)"], color=BLUE, height=0.62)
    axis.xaxis.set_major_formatter(FuncFormatter(_money_axis))
    axis.set_xlabel("Total cost (EUR)", labelpad=10)
    axis.set_title("Cost by category", loc="left", color=NAVY, fontsize=14, pad=16)
    axis.grid(axis="x", color=GRID, linewidth=0.8)
    axis.grid(axis="y", visible=False)
    _configure_axis(axis)
    max_cost = max(cost["Total (EUR)"].max(), 1)
    for bar, value, base, share in zip(
        bars, cost["Total (EUR)"], cost["Percentage base"], cost["Share of base (%)"]
    ):
        axis.text(value + max_cost * 0.015, bar.get_y() + bar.get_height() / 2,
                  f"{_money_axis(value, 0)}   |   {share:.1f}% of {base.lower()}",
                  va="center", ha="left", fontsize=8, color=TEXT)
    axis.set_xlim(0, max_cost * 1.52)
    save("operating_cost_breakdown.png", figure)

    # Store rankings use horizontal bars so long store names and EUR labels stay readable.
    for column, title, filename, color in [
        ("revenue_eur", "Revenue by store", "revenue_by_store.png", BLUE),
        ("ebitda_eur", "EBITDA by store", "ebitda_by_store.png", GREEN),
    ]:
        figure, axis = plt.subplots(figsize=(10.5, 6.2))
        ranked = stores.sort_values(column, ascending=True)
        bars = axis.barh(ranked["store_name"], ranked[column], color=color, height=0.66)
        axis.xaxis.set_major_formatter(FuncFormatter(_money_axis))
        axis.set_xlabel(f"{title.split()[0]} (EUR)", labelpad=10)
        axis.set_title(title, loc="left", color=NAVY, fontsize=14, pad=16)
        axis.grid(axis="x", color=GRID, linewidth=0.8)
        axis.grid(axis="y", visible=False)
        _configure_axis(axis)
        max_value = max(ranked[column].max(), 1)
        for bar, value in zip(bars, ranked[column]):
            axis.text(value + max_value * 0.015, bar.get_y() + bar.get_height() / 2,
                      _money_axis(value, 0), va="center", ha="left", fontsize=9, color=TEXT)
        axis.set_xlim(0, max_value * 1.22)
        save(filename, figure)

    # Visits are columns and the monthly average is an overlay for scale and seasonality context.
    figure, axis = plt.subplots(figsize=(10.5, 3.8))
    visitors = monthly["visitors"]
    axis.bar(dates, visitors, width=20, color=SLATE, alpha=0.85, label="Store visits")
    axis.plot(dates, visitors.rolling(3, min_periods=1).mean(), color=GREEN, linewidth=2.2,
              marker="o", markersize=3, label="3-month average")
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value / 1_000:.0f}k"))
    axis.set_ylabel("Visits", labelpad=12)
    axis.set_title("Store visits by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    axis.legend(frameon=False, loc="upper left", ncol=2, labelcolor=TEXT)
    save("monthly_traffic.png", figure)

    # Conversion uses markers and a shaded range, keeping it distinct from the volume charts.
    figure, axis = plt.subplots(figsize=(10.5, 3.8))
    conversion = monthly["conversion_rate_pct"]
    axis.fill_between(dates, conversion, color=LIGHT_GREEN, alpha=0.8)
    axis.plot(dates, conversion, color=GREEN, linewidth=2.3, marker="o", markersize=4)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    axis.set_ylabel("Transactions / visits", labelpad=12)
    axis.set_title("Aggregate conversion rate by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    axis.annotate(f"{conversion.iloc[-1]:.1f}%", (dates.iloc[-1], conversion.iloc[-1]),
                  xytext=(8, 7), textcoords="offset points", color=NAVY, fontsize=9, fontweight="bold")
    save("monthly_conversion_rate.png", figure)

    # Inventory loss bars show the monthly amount, with a rolling average for context.
    figure, axis = plt.subplots(figsize=(10.5, 3.8))
    losses = monthly["inventory_loss_eur"]
    axis.bar(dates, losses, width=20, color=SLATE, alpha=0.78, label="Monthly loss")
    axis.plot(dates, losses.rolling(3, min_periods=1).mean(), color=AMBER, linewidth=2.2,
              marker="o", markersize=3.5, label="3-month average")
    axis.yaxis.set_major_formatter(FuncFormatter(_money_axis))
    axis.set_ylabel("Inventory loss (EUR)", labelpad=12)
    axis.set_title("Inventory loss by month", loc="left", color=NAVY, fontsize=14, pad=16)
    format_months(axis)
    _configure_axis(axis)
    axis.legend(frameon=False, loc="upper left", ncol=2, labelcolor=TEXT)
    save("monthly_inventory_losses.png", figure)

    return charts


def _vertical_svg(key: str, title: str, labels: list[str], values: list[float],
                  tooltips: list[str], unit: str, color: str, *,
                  overlay_values: list[float] | None = None,
                  overlay_labels: list[str] | None = None,
                  overlay_name: str | None = None,
                  overlay_color: str = GREEN,
                  overlay_percent: bool = False) -> str:
    """Build an accessible SVG column chart with a detailed tooltip on every mark."""
    width, height = 900, 360
    left, right, top, bottom = 78, 64 if overlay_values is not None and overlay_percent else 28, 48, 62
    plot_width, plot_height = width - left - right, height - top - bottom
    clean_values = [float(value) if pd.notna(value) else 0.0 for value in values]
    minimum = min(0.0, min(clean_values, default=0.0))
    maximum = max(0.0, max(clean_values, default=1.0))
    if maximum == minimum:
        maximum = minimum + 1
    span = maximum - minimum
    if minimum < 0:
        minimum -= span * 0.08
    maximum += span * 0.16
    y = lambda value: top + (maximum - value) / (maximum - minimum) * plot_height
    x_center = lambda index: left + (index + 0.5) * plot_width / max(len(labels), 1)
    bar_width = min(28, plot_width / max(len(labels), 1) * 0.68)
    parts = [
        f'<svg class="interactive-svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title, quote=True)}" aria-describedby="{key}-description" '
        f'xmlns="http://www.w3.org/2000/svg">',
        f'<desc id="{key}-description">Interactive monthly column chart. Hover over a column or marker to view its exact values.</desc>',
        '<style>.grid{stroke:#e7edf2;stroke-width:1}.axis-label{fill:#63798c;font:12px Arial,sans-serif}.chart-title{fill:#17324d;font:600 16px Arial,sans-serif}.bar{opacity:.9;transition:opacity .12s,filter .12s}.bar:hover,.chart-mark:focus .bar{opacity:1;filter:brightness(.88)}.overlay{fill:none;stroke-width:3}.overlay-dot{stroke:#fff;stroke-width:2}.chart-mark{outline:none}.chart-mark:focus rect,.chart-mark:focus circle{stroke:#17324d;stroke-width:2}</style>',
        f'<text class="chart-title" x="{left}" y="24">{escape(title)}</text>',
    ]
    for tick in range(5):
        tick_value = minimum + (maximum - minimum) * tick / 4
        tick_y = y(tick_value)
        if unit == "EUR":
            label = _money_axis(tick_value, 0)
        elif unit == "%":
            label = f"{tick_value:.0f}%"
        else:
            label = f"{tick_value:,.0f}"
        parts.append(f'<line class="grid" x1="{left}" y1="{tick_y:.1f}" x2="{width-right}" y2="{tick_y:.1f}"/>')
        parts.append(f'<text class="axis-label" text-anchor="end" x="{left-12}" y="{tick_y+4:.1f}">{escape(label)}</text>')
    zero_y = y(0)
    parts.append(f'<line x1="{left}" y1="{zero_y:.1f}" x2="{width-right}" y2="{zero_y:.1f}" stroke="#9caebb" stroke-width="1"/>')

    for index, (label, value, tooltip) in enumerate(zip(labels, clean_values, tooltips)):
        center = x_center(index)
        value_y = y(value)
        bar_y = min(zero_y, value_y)
        bar_height = max(1.0, abs(zero_y - value_y))
        accessible = escape(tooltip, quote=True)
        parts.append(
            f'<g class="chart-mark" tabindex="0" role="img" aria-label="{accessible}" '
            f'data-tooltip="{accessible}">'
            f'<rect class="bar" x="{center-bar_width/2:.1f}" y="{bar_y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" rx="3" fill="{color}"/></g>'
        )
        if len(labels) <= 12 or index % 3 == 0:
            parts.append(f'<text class="axis-label" text-anchor="middle" x="{center:.1f}" y="{height-25}">{escape(label)}</text>')

    if overlay_values is not None:
        valid_overlay = [float(value) for value in overlay_values if pd.notna(value)]
        if valid_overlay:
            overlay_min = min(valid_overlay)
            overlay_max = max(valid_overlay)
            if overlay_max == overlay_min:
                overlay_max += 1
            overlay_pad = (overlay_max - overlay_min) * 0.18
            overlay_min -= overlay_pad
            overlay_max += overlay_pad
            overlay_y = (lambda value: top + (overlay_max-value)/(overlay_max-overlay_min)*plot_height) \
                if overlay_percent else y
            point_list = [(x_center(i), overlay_y(float(value)), i)
                          for i, value in enumerate(overlay_values) if pd.notna(value)]
            point_string = " ".join(f"{x:.1f},{y_value:.1f}" for x, y_value, _ in point_list)
            parts.append(f'<polyline class="overlay" points="{point_string}" stroke="{overlay_color}"/>')
            for index, (center, point_y, original_index) in enumerate(point_list):
                tooltip = tooltips[original_index]
                if overlay_labels:
                    tooltip += f"\n{overlay_name}: {overlay_labels[original_index]}"
                accessible = escape(tooltip, quote=True)
                parts.append(
                    f'<g class="chart-mark" tabindex="0" role="img" aria-label="{accessible}" '
                    f'data-tooltip="{accessible}">'
                    f'<circle class="overlay-dot" cx="{center:.1f}" cy="{point_y:.1f}" r="5" fill="{overlay_color}"/></g>'
                )
            if overlay_percent:
                for tick in range(5):
                    tick_value = overlay_min + (overlay_max-overlay_min)*tick/4
                    tick_y = top + (overlay_max-tick_value)/(overlay_max-overlay_min)*plot_height
                    parts.append(f'<text class="axis-label" x="{width-right+10}" y="{tick_y+4:.1f}">{tick_value:.0f}%</text>')
    if overlay_name:
        legend_y = height - 4
        parts.append(f'<rect x="{left}" y="{legend_y-10}" width="10" height="10" rx="2" fill="{color}"/>')
        parts.append(f'<text class="axis-label" x="{left+16}" y="{legend_y-1}">{escape(title.split(" by ")[0])}</text>')
        parts.append(f'<line x1="{left+155}" y1="{legend_y-5}" x2="{left+177}" y2="{legend_y-5}" stroke="{overlay_color}" stroke-width="3"/>')
        parts.append(f'<text class="axis-label" x="{left+184}" y="{legend_y-1}">{escape(overlay_name)}</text>')
    parts.append('</svg>')
    return "".join(parts)


def _horizontal_svg(key: str, title: str, labels: list[str], values: list[float],
                    tooltips: list[str], color: str) -> str:
    """Build an accessible horizontal ranking chart with one hover target per row."""
    width, row_height = 900, 30
    height = 76 + row_height * len(labels)
    left, right, top, bottom = 190, 245, 42, 34
    plot_width = width - left - right
    max_value = max([float(value) for value in values if pd.notna(value)] + [1.0])
    axis_max = max_value * 1.12
    bar_height = 17
    parts = [
        f'<svg class="interactive-svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title, quote=True)}" aria-describedby="{key}-description" '
        f'xmlns="http://www.w3.org/2000/svg">',
        f'<desc id="{key}-description">Horizontal store ranking. Hover over a bar to view the store and related performance measures.</desc>',
        '<style>.grid{stroke:#e7edf2;stroke-width:1}.axis-label{fill:#63798c;font:11px Arial,sans-serif}.chart-title{fill:#17324d;font:600 16px Arial,sans-serif}.bar{opacity:.9;transition:opacity .12s,filter .12s}.bar:hover,.chart-mark:focus .bar{opacity:1;filter:brightness(.88)}.chart-mark{outline:none}.chart-mark:focus rect{stroke:#17324d;stroke-width:2}</style>',
        f'<text class="chart-title" x="{left}" y="24">{escape(title)}</text>',
    ]
    plot_height = row_height * len(labels)
    for tick in range(5):
        tick_value = axis_max * tick / 4
        tick_x = left + plot_width * tick / 4
        parts.append(f'<line class="grid" x1="{tick_x:.1f}" y1="{top}" x2="{tick_x:.1f}" y2="{top+plot_height}"/>')
        parts.append(f'<text class="axis-label" text-anchor="middle" x="{tick_x:.1f}" y="{top+plot_height+20}">{escape(_money_axis(tick_value,0))}</text>')
    for index, (label, value, tooltip) in enumerate(zip(labels, values, tooltips)):
        row_center = top + index * row_height + row_height / 2
        bar_width = max(1.0, plot_width * float(value) / axis_max)
        accessible = escape(tooltip, quote=True)
        parts.append(f'<text class="axis-label" text-anchor="end" x="{left-10}" y="{row_center+4:.1f}">{escape(label)}</text>')
        parts.append(
            f'<g class="chart-mark" tabindex="0" role="img" aria-label="{accessible}" '
            f'data-tooltip="{accessible}">'
            f'<rect class="bar" x="{left}" y="{row_center-bar_height/2:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height}" rx="4" fill="{color}"/></g>'
        )
        parts.append(f'<text class="axis-label" x="{left+bar_width+8:.1f}" y="{row_center+4:.1f}">{escape(_money_axis(float(value),0))}</text>')
    parts.append('</svg>')
    return "".join(parts)


def create_interactive_charts(results: dict) -> dict[str, str]:
    """Return inline SVG charts with per-month, per-store, and per-category hover details."""
    monthly = results["monthly_summary"].sort_values("month").copy()
    stores = results["store_summary"].copy()
    months = monthly["month"].dt.strftime("%b %y").tolist()
    month_names = monthly["month"].dt.strftime("%B %Y").tolist()
    revenue = monthly["revenue_eur"].tolist()
    ebitda = monthly["ebitda_eur"].tolist()
    margins = monthly["ebitda_margin_pct"].tolist()
    visitors = monthly["visitors"].tolist()
    conversion = monthly["conversion_rate_pct"].tolist()
    losses = monthly["inventory_loss_eur"].tolist()
    revenue_average = monthly["revenue_eur"].rolling(3, min_periods=1).mean().tolist()
    visitors_average = monthly["visitors"].rolling(3, min_periods=1).mean().tolist()
    losses_average = monthly["inventory_loss_eur"].rolling(3, min_periods=1).mean().tolist()

    def amount(value: float) -> str:
        return f"EUR {value:,.2f}"

    revenue_tooltips = [
        f"Month: {month}\nRevenue: {amount(row.revenue_eur)}\n3-month average: {amount(avg)}\n"
        f"Transactions: {row.transactions:,.0f}\nUnits sold: {row.units_sold:,.0f}\nStore visits: {row.visitors:,.0f}"
        for month, avg, row in zip(month_names, revenue_average, monthly.itertuples())
    ]
    ebitda_tooltips = [
        f"Month: {month}\nEBITDA: {amount(row.ebitda_eur)}\nEBITDA margin: {row.ebitda_margin_pct:.2f}%\n"
        f"Revenue: {amount(row.revenue_eur)}\nGross profit: {amount(row.gross_profit_eur)}\n"
        f"Operating expenses: {amount(row.operating_expenses_eur)}"
        for month, row in zip(month_names, monthly.itertuples())
    ]
    traffic_tooltips = [
        f"Month: {month}\nStore visits: {row.visitors:,.0f}\n3-month average: {avg:,.0f}\n"
        f"Transactions: {row.transactions:,.0f}\nConversion rate: {row.conversion_rate_pct:.2f}%"
        for month, avg, row in zip(month_names, visitors_average, monthly.itertuples())
    ]
    conversion_tooltips = [
        f"Month: {month}\nConversion rate: {row.conversion_rate_pct:.2f}%\n"
        f"Transactions: {row.transactions:,.0f}\nStore visits: {row.visitors:,.0f}"
        for month, row in zip(month_names, monthly.itertuples())
    ]
    inventory_tooltips = [
        f"Month: {month}\nEstimated inventory loss: {amount(row.inventory_loss_eur)}\n"
        f"3-month average: {amount(avg)}"
        for month, avg, row in zip(month_names, losses_average, monthly.itertuples())
    ]

    cost_summary = results["cost_summary"].sort_values("Total (EUR)", ascending=False)
    cost_labels = cost_summary["Cost category"].tolist()
    cost_values = cost_summary["Total (EUR)"].tolist()
    cost_tooltips = [
        f"Cost category: {row['Cost category']}\nTotal: {amount(row['Total (EUR)'])}\n"
        f"Percentage base: {row['Percentage base']}\nShare of base: {row['Share of base (%)']:.2f}%"
        for _, row in cost_summary.iterrows()
    ]

    revenue_stores = stores.sort_values("revenue_eur", ascending=False)
    revenue_store_tips = [
        f"Store: {row.store_name}\nCity: {row.city}\nRevenue: {amount(row.revenue_eur)}\n"
        f"Transactions: {row.transactions:,.0f}\nStore visits: {row.visitors:,.0f}\n"
        f"Average basket: {amount(row.average_basket_eur)}\nConversion rate: {row.conversion_rate_pct:.2f}%"
        for row in revenue_stores.itertuples()
    ]
    ebitda_stores = stores.sort_values("ebitda_eur", ascending=False)
    ebitda_store_tips = [
        f"Store: {row.store_name}\nCity: {row.city}\nEBITDA: {amount(row.ebitda_eur)}\n"
        f"EBITDA margin: {row.ebitda_margin_pct:.2f}%\nGross profit: {amount(row.gross_profit_eur)}\n"
        f"Operating expenses: {amount(row.operating_expenses_eur)}"
        for row in ebitda_stores.itertuples()
    ]

    return {
        "monthly_revenue": _vertical_svg(
            "monthly_revenue", "Revenue by month", months, revenue, revenue_tooltips, "EUR", BLUE,
            overlay_values=revenue_average, overlay_name="3-month average", overlay_color=GREEN,
            overlay_labels=[amount(value) for value in revenue_average]),
        "monthly_ebitda": _vertical_svg(
            "monthly_ebitda", "EBITDA and margin by month", months, ebitda, ebitda_tooltips, "EUR", GREEN,
            overlay_values=margins, overlay_labels=[f"{value:.2f}%" for value in margins],
            overlay_name="EBITDA margin", overlay_color=AMBER, overlay_percent=True),
        "monthly_ebitda_margin": _vertical_svg(
            "monthly_ebitda_margin", "EBITDA margin by month", months, margins,
            [f"Month: {month}\nEBITDA margin: {value:.2f}%\nEBITDA: {amount(profit)}\nRevenue: {amount(sales)}"
             for month, value, profit, sales in zip(month_names, margins, ebitda, revenue)], "%", GREEN),
        "operating_cost_breakdown": _horizontal_svg(
            "operating_cost_breakdown", "Cost by category", cost_labels, cost_values, cost_tooltips, BLUE),
        "revenue_by_store": _horizontal_svg(
            "revenue_by_store", "Revenue by store", revenue_stores["store_name"].tolist(),
            revenue_stores["revenue_eur"].tolist(), revenue_store_tips, BLUE),
        "ebitda_by_store": _horizontal_svg(
            "ebitda_by_store", "EBITDA by store", ebitda_stores["store_name"].tolist(),
            ebitda_stores["ebitda_eur"].tolist(), ebitda_store_tips, GREEN),
        "monthly_traffic": _vertical_svg(
            "monthly_traffic", "Store visits by month", months, visitors, traffic_tooltips, "count", SLATE,
            overlay_values=visitors_average, overlay_name="3-month average", overlay_color=GREEN,
            overlay_labels=[f"{value:,.0f} visits" for value in visitors_average]),
        "monthly_conversion_rate": _vertical_svg(
            "monthly_conversion_rate", "Aggregate conversion rate by month", months, conversion,
            conversion_tooltips, "%", AMBER),
        "monthly_inventory_losses": _vertical_svg(
            "monthly_inventory_losses", "Inventory loss by month", months, losses, inventory_tooltips,
            "EUR", SLATE, overlay_values=losses_average, overlay_name="3-month average",
            overlay_color=AMBER, overlay_labels=[amount(value) for value in losses_average]),
    }
