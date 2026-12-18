# Immigration discourse dataset

Python library for loading the immigration news corpus from Cloudflare R2. The
corpus has 642,130 articles from 29 outlet domains that GDELT crawled from 2016
to 2025. The articles were scraped by
[immigration-news-scraper](https://github.com/kevinbarcenasmtz/immigration-news-scraper).

New to the project? Start with the [team guide](docs/team_guide.md).

## Setup

```bash
pip install git+https://github.com/kevinbarcenasmtz/immigration-discourse-dataset.git
```

Each person needs their own read-only R2 token. Ask Kevin for one. You get three
values, which go in environment variables:

```powershell
# PowerShell
$env:R2_ACCOUNT_ID        = "..."
$env:R2_ACCESS_KEY_ID     = "..."
$env:R2_SECRET_ACCESS_KEY = "..."
```

```bash
# bash/zsh; prompts for the values and keeps them for this terminal session
source setup_r2.sh
```

Never commit these values or paste them into a notebook you share.

## Quick start

```python
from immigration_corpus import load_data, query, search_term, get_term_counts

# Counts are computed in R2, without downloading article text.
query("SELECT source, year(gdelt_date) AS year, count(*) AS n FROM articles GROUP BY ALL")

# Fox News and CNN articles from 2018.
df = load_data(sources=["foxnews.com", "cnn.com"], years=[2018])

search_term(df, "illegal alien")
get_term_counts(df, ["illegal alien", "undocumented immigrant"])
```

Filter in `load_data()` or `query()` before loading. Loading the whole corpus
takes several GB of memory and downloads all of the article text.

## Columns

| Column                                                 | Meaning                                                                             |
|--------------------------------------------------------|-------------------------------------------------------------------------------------|
| `url`, `source`, `outlet_group`                        | Article URL, outlet domain, and group: `us`, `wire` or `non_us`                     |
| `gdelt_date`                                           | When GDELT crawled the article. Always set. The scraper aimed at this time          |
| `page_pub_ts`                                          | GDELT's publish time. Missing for about half of the articles                        |
| `selected_by`                                          | `core` (GDELT immigration theme) or `keyword` (headline keyword plus a US location) |
| `page_kind`                                            | `article`, or `rolling` for live blogs                                              |
| `fetch_method`, `snapshot_ts`                          | `wayback` or `live`, and the Internet Archive snapshot time                         |
| `title`, `author`, `description`, `text`, `text_chars` | Extracted article                                                                   |
| `extracted_date`                                       | Date found on the page by the text extractor                                        |
| `gdelt_page_title`, `title_similarity`                 | GDELT's title (late 2019 on) and how closely the extracted title matches            |
| `html`                                                 | Slimmed page HTML. Not loaded unless you ask for it in `columns`                    |

The scraper README describes every column and how articles were selected.

## Functions

- `load_data(sources=None, years=None, selected_by=None, columns=None, limit=None)`: loads
  matching articles as a DataFrame. `years` filters on `gdelt_date`.
- `query(sql, params=None)`: runs SQL against the `articles` view and returns a DataFrame.
- `load_sample(n=1000, seed=42)`: about n random articles, for quick tests.
- `search_term(df, term, case_sensitive=False)`: rows whose text matches a regular expression.
- `get_term_counts(df, terms)`: `{term: {"count", "percentage"}}` for plain-text terms.
- `filter_by_source(df, sources)`, `filter_by_date(df, start_date, end_date, column="gdelt_date")`
- `get_stats(df, date_column="gdelt_date")`: article count, outlets, date range, top outlets, mean length.
- `export_to_json(df, filename, format="jsonl")`
- `load_v1(files=None)`: the old corpus, see below.
- `connect()`: the DuckDB connection, for anything else.

## Old corpus (v1)

The *SEM 2026 paper used an earlier corpus: 623,549 rows in 100 JSON lines files,
with the columns `source`, `url`, `title`, `header`, `text`, `authors` and
`publish_date`. About 210k of those rows are block pages ("Just a moment...",
"403 Forbidden") saved as articles. It is archived in R2 under `v1/` only to
reproduce the paper's numbers:

```python
from immigration_corpus import load_v1
old = load_v1(files=[0, 1, 2])
```

Use the rebuilt corpus for new work.

## R2 layout

Bucket `immigration-discourse-corpus`:

- `scrape/articles/part-NNNNNN.parquet`: the corpus, 1,337 files
- `scrape/snapshots/scrape-20261123T0307Z.sqlite.gz`: every queued URL with its
  status and failure reason, for coverage reporting
- `v1/articles_000.jsonl` to `v1/articles_099.jsonl`: the old corpus