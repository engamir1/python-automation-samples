#!/usr/bin/env python3
"""Merge a folder of Excel files into one clean, de-duplicated report.

Typical real use: every branch sends a monthly sales sheet with slightly
different formatting. This script reads all of them, standardises the
columns, removes duplicates and empty rows, and writes a single workbook
with three sheets:

    All Data       every clean row, with a Source File column
    Summary        totals grouped by region
    Data Quality   row counts in and out, plus what was dropped and why

Examples
--------
    # build the demo input files first
    python excel/make_sample_files.py --out-dir sample_data

    # then merge them
    python excel/clean_merge_excel.py --input-dir sample_data --out output/merged_sales.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

# The columns we expect, and the names we normalise them to.
COLUMN_ALIASES = {
    "order id": "order_id",
    "order_id": "order_id",
    "date": "date",
    "order date": "date",
    "region": "region",
    "area": "region",
    "product": "product",
    "item": "product",
    "units": "units",
    "qty": "units",
    "quantity": "units",
    "unit price": "unit_price",
    "unit_price": "unit_price",
    "price": "unit_price",
    "sales rep": "sales_rep",
    "sales_rep": "sales_rep",
    "rep": "sales_rep",
}

FINAL_COLUMNS = ["order_id", "date", "region", "product", "units", "unit_price", "sales_rep"]


def normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Lower-case and map headers so every file lines up."""
    renamed = {}
    for column in frame.columns:
        key = str(column).strip().lower()
        renamed[column] = COLUMN_ALIASES.get(key, key.replace(" ", "_"))
    return frame.rename(columns=renamed)


def parse_dates(series: pd.Series) -> pd.Series:
    """Parse a date column that may mix dd/mm/yyyy and yyyy-mm-dd values.

    The sheets usually arrive day-first (05/01/2026 is 5 January). ISO values
    are parsed by the second attempt, so both formats end up as real dates.
    Anything still unparsable becomes NaT instead of raising.
    """
    day_first = pd.to_datetime(series, errors="coerce", dayfirst=True)
    month_first = pd.to_datetime(series, errors="coerce", dayfirst=False)
    return day_first.fillna(month_first)


def clean_frame(frame: pd.DataFrame, source: str) -> tuple[pd.DataFrame, dict]:
    """Clean one file and return it with a small quality report."""
    rows_in = len(frame)

    # Drop completely empty rows and columns that Excel leaves behind.
    frame = frame.dropna(how="all").dropna(axis=1, how="all")

    # Trim text so " Cairo" and "Cairo" are not treated as different regions.
    for column in frame.select_dtypes(include="object").columns:
        frame[column] = frame[column].astype(str).str.strip().replace({"nan": pd.NA, "None": pd.NA})

    # Coerce numbers and dates; anything unparsable becomes NaN.
    if "units" in frame:
        frame["units"] = pd.to_numeric(frame["units"], errors="coerce").astype("Int64")
    if "unit_price" in frame:
        frame["unit_price"] = pd.to_numeric(frame["unit_price"], errors="coerce")
    if "date" in frame:
        frame["date"] = parse_dates(frame["date"])

    # A row without an order id or a region is not usable.
    required = [column for column in ("order_id", "region") if column in frame]
    before_required = len(frame)
    if required:
        frame = frame.dropna(subset=required)
    dropped_missing = before_required - len(frame)

    frame = frame.assign(source_file=source)
    return frame, {
        "file": source,
        "rows_in": rows_in,
        "rows_after_cleaning": len(frame),
        "dropped_missing_keys": dropped_missing,
    }


def build_report(frames: list[pd.DataFrame], quality: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Concatenate the cleaned files and remove duplicated orders."""
    merged = pd.concat(frames, ignore_index=True)
    before_dedup = len(merged)
    merged = merged.drop_duplicates(subset=["order_id"], keep="first")
    duplicates_removed = before_dedup - len(merged)

    if "units" in merged and "unit_price" in merged:
        merged["total"] = (merged["units"].fillna(0) * merged["unit_price"].fillna(0)).round(2)

    ordered = [column for column in FINAL_COLUMNS if column in merged] + [
        column for column in ("total", "source_file") if column in merged
    ]
    merged = merged[ordered].sort_values("order_id").reset_index(drop=True)

    quality.append(
        {
            "file": "TOTAL",
            "rows_in": sum(item["rows_in"] for item in quality),
            "rows_after_cleaning": sum(item["rows_after_cleaning"] for item in quality),
            "dropped_missing_keys": sum(item["dropped_missing_keys"] for item in quality),
        }
    )
    report = pd.DataFrame(quality)
    report["duplicates_removed"] = 0
    report.loc[report.index[-1], "duplicates_removed"] = duplicates_removed
    return merged, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge and clean a folder of Excel files.")
    parser.add_argument("--input-dir", type=Path, default=Path("sample_data"), help="folder with .xlsx files")
    parser.add_argument("--out", type=Path, default=Path("output/merged_sales.xlsx"), help="output workbook")
    args = parser.parse_args()

    files = sorted(
        path
        for path in args.input_dir.glob("*.xlsx")
        if not path.name.startswith("~$")  # skip Excel lock files
    )
    if not files:
        raise SystemExit(f"no .xlsx files found in {args.input_dir}")

    frames: list[pd.DataFrame] = []
    quality: list[dict] = []
    for path in files:
        print(f"reading {path.name}")
        raw = pd.read_excel(path)
        frame, stats = clean_frame(normalise_columns(raw), path.name)
        frames.append(frame)
        quality.append(stats)

    merged, report = build_report(frames, quality)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(args.out, engine="openpyxl") as writer:
        merged.to_excel(writer, sheet_name="All Data", index=False)
        if "region" in merged and "total" in merged:
            summary = (
                merged.groupby("region", dropna=False)
                .agg(orders=("order_id", "count"), units=("units", "sum"), total=("total", "sum"))
                .round(2)
                .reset_index()
                .sort_values("total", ascending=False)
            )
            summary.to_excel(writer, sheet_name="Summary", index=False)
        report.to_excel(writer, sheet_name="Data Quality", index=False)

    print(f"\nwrote {args.out}")
    print(f"rows merged: {len(merged)} (from {len(files)} files)")
    print(report.to_string(index=False))


if __name__ == "__main__":
    main()
