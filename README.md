# python-automation-samples

Two small Python automation tools that do a job end to end: one collects data
from a public web page, the other cleans and merges a folder of Excel files.
Both are runnable as they are, with sample data and sample output included.

| Script | What it does | Output |
| --- | --- | --- |
| `scraper/scrape_quotes.py` | Reads a paginated public site and saves every record | CSV or JSON |
| `excel/clean_merge_excel.py` | Merges many `.xlsx` files into one clean workbook | `.xlsx` with data, summary and data-quality sheets |

## Requirements

- Python 3.9 or newer
- The packages in `requirements.txt`

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 1. Scraper

The target is [quotes.toscrape.com](https://quotes.toscrape.com), a public site
built for practising scraping, so the script is safe to run as often as you
like. It still behaves politely: a real User-Agent, a one second pause between
pages, and three retries with a growing backoff if a page fails.

```bash
# first two pages -> CSV
python scraper/scrape_quotes.py --pages 2 --out output/quotes.csv

# every page -> JSON
python scraper/scrape_quotes.py --pages 0 --out output/quotes.json
```

Options: `--pages` (0 means all), `--out` (`.csv` or `.json`), `--delay`
(seconds between requests).

Example run, `--pages 3`:

```
page 1: https://quotes.toscrape.com/
  -> 10 quotes (total 10)
page 2: https://quotes.toscrape.com/page/2/
  -> 10 quotes (total 20)
page 3: https://quotes.toscrape.com/page/3/
  -> 10 quotes (total 30)
saved 30 quotes to output/quotes.csv
```

The first rows of `output/quotes.csv` (the full file is in
[`sample_output/quotes.csv`](sample_output/quotes.csv)):

```csv
author,text,tags
Albert Einstein,The world as we have created it is a process of our thinking. It cannot be changed without changing our thinking.,change; deep-thoughts; thinking; world
J.K. Rowling,"It is our choices, Harry, that show what we truly are, far more than our abilities.",abilities; choices
Albert Einstein,There are only two ways to live your life. One is as though nothing is a miracle. The other is as though everything is a miracle.,inspirational; life; live; miracle; miracles
```

What the script handles for you: pagination until the "next" link disappears,
a missing element on one card (the record is skipped, the run continues),
network errors, and writing UTF-8 output.

## 2. Excel cleaner and merger

`clean_merge_excel.py` is the shape of job that comes up constantly: every
branch or month sends a sheet with slightly different headers and formatting,
and someone has to produce one clean table.

```bash
# build the three deliberately messy demo workbooks
python excel/make_sample_files.py --out-dir sample_data

# merge and clean them
python excel/clean_merge_excel.py --input-dir sample_data --out output/merged_sales.xlsx
```

What it does:

1. reads every `.xlsx` in the folder (skipping Excel `~$` lock files),
2. normalises the headers, so `Order ID`, `order_id` and `order id` all become `order_id`,
3. trims text, so `" Cairo "` and `"Cairo"` count as the same region,
4. parses numbers and mixed date formats (`05/01/2026` day-first, `2026-03-03` ISO),
5. drops empty rows and rows without an order id or region,
6. removes duplicate orders (first one wins),
7. adds a `total` column and writes three sheets.

Example run on the sample data:

```
reading sales_february.xlsx
reading sales_january.xlsx
reading sales_march.xlsx

wrote output/merged_sales.xlsx
rows merged: 9 (from 3 files)
               file  rows_in  rows_after_cleaning  dropped_missing_keys duplicates_removed
sales_february.xlsx        4                    4                     0                   0
 sales_january.xlsx        4                    4                     0                   0
   sales_march.xlsx        3                    2                     1                   0
              TOTAL       11                   10                     1                   1
```

The `Summary` sheet of the output workbook:

```
    region  orders  units   total
     Cairo       4     50 1757.25
Alexandria       3     49 1440.00
      Giza       2     22  815.00
```

The workbook it produces is committed at
[`sample_output/merged_sales.xlsx`](sample_output/merged_sales.xlsx).

## Project layout

```
scraper/scrape_quotes.py     paginated scraper -> CSV/JSON
excel/clean_merge_excel.py   clean, de-duplicate and merge workbooks
excel/make_sample_files.py   builds the demo input files
sample_data/                 three messy demo workbooks
sample_output/               output of the two example runs above
```

## Notes

- No client data, credentials or API keys are used anywhere in this repository.
- The scraper targets a public sandbox site; point `BASE_URL` at another site
  only if that site's terms allow it and you keep the request rate low.
- The Excel script assumes the first row of each file holds the headers. If a
  file has a title row above the headers, delete that row first.
