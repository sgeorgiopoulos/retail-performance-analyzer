"""Small formula checks for the core performance calculations."""

import unittest

import pandas as pd

from src.performance_analysis import calculate_performance


class PerformanceAnalysisTests(unittest.TestCase):
    def setUp(self):
        month = pd.Timestamp("2025-01-01")
        self.data = {
            "Stores": pd.DataFrame([{"store_id": "S01", "store_name": "Central", "city": "Athens"}]),
            "Sales": pd.DataFrame([{"month": month, "store_id": "S01", "revenue_eur": 100000,
                                    "transactions": 1000, "units_sold": 1500}]),
            "Traffic": pd.DataFrame([{"month": month, "store_id": "S01", "visitors": 2000}]),
            "Costs": pd.DataFrame([{"month": month, "store_id": "S01", "cogs_eur": 60000,
                                    "payroll_eur": 10000, "rent_eur": 5000, "logistics_eur": 2000,
                                    "marketing_eur": 1000, "other_operating_eur": 2000}]),
            "Inventory": pd.DataFrame([{"month": month, "store_id": "S01", "inventory_loss_eur": 300}]),
        }

    def test_financial_formulas(self):
        result = calculate_performance(self.data)
        row = result["monthly"].iloc[0]
        self.assertEqual(row["gross_profit_eur"], 40000)
        self.assertEqual(row["gross_profit_margin_pct"], 40)
        self.assertEqual(row["operating_expenses_eur"], 20000)
        self.assertEqual(row["ebitda_eur"], 20000)
        self.assertEqual(row["ebitda_margin_pct"], 20)
        self.assertEqual(result["totals"]["average_basket_eur"], 100)
        self.assertEqual(result["totals"]["conversion_rate_pct"], 50)
        costs = result["cost_summary"].set_index("Cost category")
        self.assertEqual(costs.loc["Cost of goods sold", "Percentage base"], "Revenue")
        self.assertEqual(costs.loc["Cost of goods sold", "Share of base (%)"], 60)
        operating_expense_shares = costs.loc[
            ["Payroll", "Rent", "Logistics", "Marketing", "Other operating expenses"], "Share of base (%)"
        ]
        self.assertAlmostEqual(operating_expense_shares.sum(), 100)

    def test_zero_denominators_return_missing_ratios(self):
        self.data["Sales"].loc[0, "revenue_eur"] = 0
        self.data["Sales"].loc[0, "transactions"] = 0
        self.data["Traffic"].loc[0, "visitors"] = 0
        result = calculate_performance(self.data)
        self.assertTrue(pd.isna(result["monthly"].iloc[0]["gross_profit_margin_pct"]))
        self.assertTrue(pd.isna(result["monthly"].iloc[0]["average_basket_eur"]))
        self.assertTrue(pd.isna(result["monthly"].iloc[0]["conversion_rate_pct"]))


if __name__ == "__main__":
    unittest.main()
