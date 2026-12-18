# Warehouse Inventory Supply Chain Risk Analyzer

**Course:** COMP 120 - Software Engineering Fundamentals

A Python utility that analyzes raw warehouse inventory CSV data (`inventory_data.csv`), identifies items whose stock level is below their reorder threshold, and flags inconsistent or missing stock entries for manual audit.

## Features

- Identifies all products where `stock_level < reorder_threshold` and prints their **Product ID**, **Category**, current stock, reorder threshold, and shortage deficit.
- Handles inconsistent data safely:
  - Normalizes text values such as `"Out of Stock"` (e.g., `P1007`) to `0` so out-of-stock items are accurately included in the reorder list.
  - Flags missing or malformed stock entries (e.g., `P1009` with an empty `stock_level`) under **Data Quality Warnings** instead of crashing or silently dropping the record.
- Zero third-party dependencies (uses Python 3 standard library only).

## Usage

Run the analyzer against the included `inventory_data.csv`:

```bash
python inventory_analyzer.py
```

Or specify a custom CSV path:

```bash
python inventory_analyzer.py path/to/inventory_data.csv
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```
