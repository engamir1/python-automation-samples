#!/usr/bin/env python3
"""Create the three messy sample Excel files used by clean_merge_excel.py.

The files are deliberately imperfect so the cleaning step has something to
fix: extra spaces around text, two date formats, a duplicated order, a row
with a missing region and an empty row.

    python excel/make_sample_files.py --out-dir sample_data
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

MONTHS = {
    "sales_january.xlsx": [
        # order_id, date, region, product, units, unit_price, sales_rep
        ["A-1001", "05/01/2026", " Cairo ", "Widget", 12, 25.5, "Sara"],
        ["A-1002", "07/01/2026", "Giza", "Gadget", 4, 89.0, "Omar"],
        ["A-1003", "11/01/2026", "Alexandria", "Widget", 30, 25.5, "Sara"],
        ["A-1004", "19/01/2026", "Cairo", "Doohickey", 7, 12.75, "Mona"],
    ],
    "sales_february.xlsx": [
        ["A-1005", "02/02/2026", "Giza", "Widget", 18, 25.5, "Omar"],
        ["A-1006", "09/02/2026", "Alexandria", "Gadget", 3, 89.0, "Mona"],
        ["A-1006", "09/02/2026", "Alexandria", "Gadget", 3, 89.0, "Mona"],  # duplicate order
        ["A-1007", "14/02/2026", "Cairo", "Gadget", 9, 89.0, "Sara"],
        [None, None, None, None, None, None, None],  # empty row
    ],
    "sales_march.xlsx": [
        ["A-1008", "2026-03-03", "Cairo", "Widget", 22, 25.5, "Omar"],
        ["A-1009", "2026-03-12", None, "Doohickey", 5, 12.75, "Mona"],  # missing region
        ["A-1010", "2026-03-21", "Alexandria", "Widget", 16, 25.5, "Sara"],
    ],
}

COLUMNS = ["Order ID", "Date", "Region", "Product", "Units", "Unit Price", "Sales Rep"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the demo input workbooks.")
    parser.add_argument("--out-dir", type=Path, default=Path("sample_data"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for filename, rows in MONTHS.items():
        frame = pd.DataFrame(rows, columns=COLUMNS)
        path = args.out_dir / filename
        frame.to_excel(path, index=False)
        print(f"wrote {path} ({len(frame)} rows)")


if __name__ == "__main__":
    main()
