"""Unit tests for the Warehouse Inventory Supply Chain Risk Analyzer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory_analyzer import analyze_inventory, format_report, parse_stock_level


REPO_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = REPO_ROOT / "inventory_data.csv"


class InventoryAnalyzerTests(unittest.TestCase):
    """Verify reorder detection and inconsistent data handling."""

    def test_parse_stock_level_variants(self) -> None:
        self.assertEqual(parse_stock_level("45"), (45, ""))
        self.assertEqual(parse_stock_level("0"), (0, ""))
        self.assertEqual(
            parse_stock_level("Out of Stock"),
            (0, "Interpreted 'Out of Stock' as 0"),
        )
        self.assertEqual(parse_stock_level(""), (None, "Missing stock level"))
        self.assertEqual(
            parse_stock_level("unknown"),
            (None, "Invalid stock level 'unknown'"),
        )
        self.assertEqual(
            parse_stock_level("-3"),
            (None, "Negative stock level '-3'"),
        )

    def test_analyze_provided_dataset(self) -> None:
        result = analyze_inventory(DATASET_PATH)

        self.assertEqual(result.total_items, 10)
        self.assertEqual(
            [(item.product_id, item.category) for item in result.reorder_items],
            [
                ("P1001", "Electronics"),
                ("P1002", "Electronics"),
                ("P1003", "Home"),
                ("P1005", "Electronics"),
                ("P1006", "Home"),
                ("P1007", "Apparel"),
                ("P1010", "Apparel"),
            ],
        )
        self.assertEqual(
            [item.product_id for item in result.healthy_items],
            ["P1004", "P1008"],
        )
        self.assertEqual(
            [(item.product_id, item.category) for item in result.data_quality_issues],
            [("P1009", "Home")],
        )

    def test_format_report_contains_product_ids_and_categories(self) -> None:
        result = analyze_inventory(DATASET_PATH)
        report = format_report(result, DATASET_PATH.name)

        for product_id in ("P1001", "P1002", "P1003", "P1005", "P1006", "P1007", "P1010"):
            self.assertIn(product_id, report)
        self.assertIn("P1009", report)
        self.assertIn("Total Items Needing Reorder: 7", report)

    def test_missing_required_column_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_csv = Path(tmp_dir) / "bad.csv"
            bad_csv.write_text("product_id,category\nP1,Home\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                analyze_inventory(bad_csv)


if __name__ == "__main__":
    unittest.main()
