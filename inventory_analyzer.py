"""Warehouse Inventory Supply Chain Risk Analyzer.

Reads warehouse stock records from a CSV file, identifies items whose
stock level is below the reorder threshold, and flags inconsistent or
missing stock values for manual verification.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path


REQUIRED_COLUMNS = {
    "product_id",
    "category",
    "stock_level",
    "reorder_threshold",
    "unit_price",
}
OUT_OF_STOCK_TOKENS = {"out of stock", "oos", "none", "zero"}


@dataclass(frozen=True)
class InventoryItem:
    """Represents a parsed row from the warehouse inventory dataset."""

    product_id: str
    category: str
    raw_stock_level: str
    stock_level: int | None
    reorder_threshold: int | None
    unit_price: float | None
    note: str = ""

    @property
    def deficit(self) -> int | None:
        """Units needed to reach the reorder threshold, or None if unavailable."""
        if self.stock_level is None or self.reorder_threshold is None:
            return None
        return max(0, self.reorder_threshold - self.stock_level)


@dataclass(frozen=True)
class AnalysisResult:
    """Aggregated supply chain risk analysis for an inventory dataset."""

    total_items: int
    reorder_items: list[InventoryItem]
    healthy_items: list[InventoryItem]
    data_quality_issues: list[InventoryItem]


def parse_stock_level(raw_value: str) -> tuple[int | None, str]:
    """Parse stock_level, normalizing known text labels and flagging bad data."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        return None, "Missing stock level"

    if cleaned.lower() in OUT_OF_STOCK_TOKENS:
        return 0, f"Interpreted '{cleaned}' as 0"

    try:
        parsed = int(cleaned)
    except ValueError:
        return None, f"Invalid stock level '{cleaned}'"

    if parsed < 0:
        return None, f"Negative stock level '{cleaned}'"

    return parsed, ""


def parse_non_negative_int(raw_value: str, field_name: str) -> tuple[int | None, str]:
    """Parse a non-negative integer field such as reorder_threshold."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        return None, f"Missing {field_name}"

    try:
        parsed = int(cleaned)
    except ValueError:
        return None, f"Invalid {field_name} '{cleaned}'"

    if parsed < 0:
        return None, f"Negative {field_name} '{cleaned}'"

    return parsed, ""


def parse_unit_price(raw_value: str) -> float | None:
    """Parse unit_price as a float when present and valid."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def analyze_inventory(csv_path: Path) -> AnalysisResult:
    """Load and analyze warehouse inventory records from a CSV file."""
    reorder_items: list[InventoryItem] = []
    healthy_items: list[InventoryItem] = []
    data_quality_issues: list[InventoryItem] = []
    total_items = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = set(reader.fieldnames or [])
        missing_columns = REQUIRED_COLUMNS - fieldnames
        if missing_columns:
            missing_list = ", ".join(sorted(missing_columns))
            raise ValueError(f"CSV is missing required column(s): {missing_list}")

        for row in reader:
            total_items += 1
            product_id = (row.get("product_id") or "").strip()
            category = (row.get("category") or "").strip()
            raw_stock = (row.get("stock_level") or "").strip()
            raw_threshold = (row.get("reorder_threshold") or "").strip()
            raw_price = (row.get("unit_price") or "").strip()

            stock_level, stock_note = parse_stock_level(raw_stock)
            reorder_threshold, threshold_note = parse_non_negative_int(
                raw_threshold, "reorder threshold"
            )
            unit_price = parse_unit_price(raw_price)

            notes = [note for note in (stock_note, threshold_note) if note]
            item = InventoryItem(
                product_id=product_id or "<unknown>",
                category=category or "<unknown>",
                raw_stock_level=raw_stock,
                stock_level=stock_level,
                reorder_threshold=reorder_threshold,
                unit_price=unit_price,
                note="; ".join(notes),
            )

            if stock_level is None or reorder_threshold is None:
                data_quality_issues.append(item)
            elif stock_level < reorder_threshold:
                reorder_items.append(item)
            else:
                healthy_items.append(item)

    return AnalysisResult(
        total_items=total_items,
        reorder_items=reorder_items,
        healthy_items=healthy_items,
        data_quality_issues=data_quality_issues,
    )


def format_report(result: AnalysisResult, dataset_label: str) -> str:
    """Format the supply chain risk analysis as an ASCII console report."""
    divider = "=" * 92
    sub_divider = "-" * 92
    lines = [
        divider,
        "WAREHOUSE INVENTORY SUPPLY CHAIN RISK REPORT",
        f"Dataset: {dataset_label}",
        divider,
        "",
        "ITEMS NEEDING REORDER (stock_level < reorder_threshold):",
        sub_divider,
        f"{'Product ID':<11} | {'Category':<12} | {'Stock':>5} | {'Threshold':>9} | {'Deficit':>7} | Note",
        sub_divider,
    ]

    if result.reorder_items:
        for item in result.reorder_items:
            lines.append(
                f"{item.product_id:<11} | {item.category:<12} | "
                f"{item.stock_level:>5} | {item.reorder_threshold:>9} | "
                f"{item.deficit:>7} | {item.note}".rstrip()
            )
    else:
        lines.append("No items currently require reordering.")

    lines.append(sub_divider)
    lines.append(f"Total Items Needing Reorder: {len(result.reorder_items)}")

    if result.data_quality_issues:
        lines.extend(
            [
                "",
                "DATA QUALITY WARNINGS (Manual Verification Required):",
                sub_divider,
                f"{'Product ID':<11} | {'Category':<12} | {'Raw Stock':<12} | {'Threshold':>9} | Issue",
                sub_divider,
            ]
        )
        for item in result.data_quality_issues:
            raw_display = item.raw_stock_level if item.raw_stock_level else "<empty>"
            threshold_display = (
                str(item.reorder_threshold)
                if item.reorder_threshold is not None
                else "<invalid>"
            )
            lines.append(
                f"{item.product_id:<11} | {item.category:<12} | "
                f"{raw_display:<12} | {threshold_display:>9} | {item.note}"
            )
        lines.append(sub_divider)

    lines.extend(
        [
            "",
            "SUMMARY:",
            f"  Total products analyzed : {result.total_items}",
            f"  Needs reorder           : {len(result.reorder_items)}",
            f"  Healthy stock           : {len(result.healthy_items)}",
            f"  Data quality warnings   : {len(result.data_quality_issues)}",
            divider,
        ]
    )
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    default_csv = Path(__file__).resolve().parent / "inventory_data.csv"
    parser = argparse.ArgumentParser(
        description="Analyze warehouse inventory CSV data and list items needing reorder."
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        type=Path,
        default=default_csv,
        help="Path to the inventory CSV file (default: inventory_data.csv next to script).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    csv_path: Path = args.csv_file

    if not csv_path.is_file():
        print(f"Error: Inventory file not found: {csv_path}", file=sys.stderr)
        return 1

    try:
        result = analyze_inventory(csv_path)
    except (OSError, ValueError) as exc:
        print(f"Error analyzing inventory data: {exc}", file=sys.stderr)
        return 1

    print(format_report(result, csv_path.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
