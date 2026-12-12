"""Command-line entry point for the retail performance report."""

from pathlib import Path
import webbrowser

from .data_loader import load_data
from .data_validator import validate_data
from .performance_analysis import calculate_performance
from .report_generator import generate_report
from .visualizations import create_charts, create_interactive_charts


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    workbook_path = PROJECT_ROOT / "data" / "retail_data.xlsx"
    output_dir = PROJECT_ROOT / "outputs"
    print("Loading Excel workbook...")
    try:
        data = load_data(workbook_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}")
        return

    print("Validating workbook...")
    validation = validate_data(data)
    for warning in validation["warnings"]:
        print(f"Warning: {warning}")
    if validation["errors"]:
        for error in validation["errors"]:
            print(f"Error: {error}")
        print("Analysis stopped because the workbook has critical validation errors.")
        return

    print("Calculating performance metrics...")
    results = calculate_performance(data)
    print("Generating charts...")
    chart_paths = create_charts(results, output_dir / "charts")
    interactive_charts = create_interactive_charts(results)
    print("Creating HTML report...")
    report_path = generate_report(results, chart_paths, validation,
                                  output_dir / "business_performance_report.html", interactive_charts)
    print("Analysis completed successfully.")
    print(f"Report: {report_path}")
    print("Opening the report in your default browser...")
    try:
        opened = webbrowser.open(report_path.as_uri())
    except (webbrowser.Error, OSError):
        opened = False
    if not opened:
        print("The browser could not be opened automatically. Open the report path above manually.")


if __name__ == "__main__":
    main()
