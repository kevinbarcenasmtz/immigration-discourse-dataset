"""Load the immigration news corpus from Cloudflare R2.

The corpus is 642,130 articles in Parquet files on R2, queried with DuckDB. DuckDB
downloads only the columns and rows a query needs, so filter by source or year
when you can, and leave out the `html` column unless you need it.

Each person needs their own read-only R2 API token. Ask Kevin for one, then set
these environment variables:

    R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY
"""
from __future__ import annotations

import os
import random

import duckdb
import pandas as pd

BUCKET = os.environ.get("R2_BUCKET", "immigration-discourse-corpus")
ARTICLES = f"r2://{BUCKET}/scrape/articles/*.parquet"
V1_PREFIX = f"r2://{BUCKET}/v1"

# Every column except `html`, which is most of the data.
DEFAULT_COLUMNS = [
    "url", "source", "outlet_group", "gdelt_date", "page_pub_ts", "selected_by",
    "page_kind", "fetch_method", "snapshot_ts", "title", "author", "extracted_date",
    "description", "text", "text_chars", "gdelt_page_title", "title_similarity",
]

# Columns of the old v1 corpus (JSON lines, used by the *SEM 2026 paper).
V1_COLUMNS = {
    "source": "VARCHAR", "url": "VARCHAR", "title": "VARCHAR", "header": "VARCHAR",
    "text": "VARCHAR", "authors": "VARCHAR[]", "publish_date": "VARCHAR",
}

_con = None


def connect() -> duckdb.DuckDBPyConnection:
    """DuckDB connection with R2 credentials and an `articles` view of the corpus."""
    global _con
    if _con is not None:
        return _con
    names = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise RuntimeError(
            f"Missing {', '.join(missing)}. Ask Kevin for a read-only R2 token and "
            "set the variables as shown in the README."
        )
    account, key_id, secret = (os.environ[n].replace("'", "''") for n in names)
    con = duckdb.connect()
    # Dates and years in UTC, the same on every machine (gdelt_date is a TIMESTAMPTZ).
    con.execute("SET TimeZone = 'UTC'")
    con.execute(
        f"CREATE SECRET r2 (TYPE r2, KEY_ID '{key_id}', SECRET '{secret}', "
        f"ACCOUNT_ID '{account}')"
    )
    con.execute(f"CREATE VIEW articles AS SELECT * FROM read_parquet('{ARTICLES}')")
    _con = con
    return con


def query(sql: str, params=None) -> pd.DataFrame:
    """Run SQL against the `articles` view and return a DataFrame.

    Example:
        >>> query("SELECT source, count(*) AS n FROM articles GROUP BY source")
    """
    return connect().execute(sql, params or []).df()


def load_data(
    sources: list[str] | None = None,
    years: list[int] | None = None,
    selected_by: str | None = None,
    columns: list[str] | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    """Load articles, optionally filtered.

    Args:
        sources: outlet domains, e.g. ["foxnews.com", "cnn.com"]
        years: years of GDELT's crawl date (`gdelt_date`), e.g. [2018, 2019]
        selected_by: "core" (core immigration theme) or "keyword" (headline keyword)
        columns: columns to return; defaults to every column except `html`
        limit: return at most this many rows

    With no filters this loads all 642,130 articles, which needs several GB of memory.

    Example:
        >>> df = load_data(sources=["foxnews.com"], years=[2018])
    """
    where, params = [], {}
    if sources:
        where.append("list_contains($sources, source)")
        params["sources"] = list(sources)
    if years:
        where.append("list_contains($years, year(gdelt_date))")
        params["years"] = [int(y) for y in years]
    if selected_by:
        where.append("selected_by = $selected_by")
        params["selected_by"] = selected_by
    cols = ", ".join(f'"{c}"' for c in (columns or DEFAULT_COLUMNS))
    sql = f"SELECT {cols} FROM articles"
    if where:
        sql += " WHERE " + " AND ".join(where)
    if limit:
        sql += f" LIMIT {int(limit)}"
    return query(sql, params)


def load_sample(n: int = 1000, seed: int = 42) -> pd.DataFrame:
    """Random sample of about n articles, for quick tests.

    The scraper worked through the queue in random order and wrote 500 articles
    per Parquet part, so this reads a few randomly chosen parts instead of
    scanning the whole corpus.
    """
    con = connect()
    parts = [row[0] for row in con.execute(f"SELECT file FROM glob('{ARTICLES}') ORDER BY file").fetchall()]
    picked = random.Random(seed).sample(parts, min(len(parts), n // 500 + 1))
    cols = ", ".join(f'"{c}"' for c in DEFAULT_COLUMNS)
    return con.execute(
        f"SELECT {cols} FROM read_parquet({_sql_list(picked)}) "
        f"USING SAMPLE reservoir({int(n)} ROWS) REPEATABLE ({int(seed)})"
    ).df()


def load_v1(files=None) -> pd.DataFrame:
    """Load the old v1 corpus that the *SEM 2026 paper used.

    v1 is 100 JSON lines files (articles_000 to articles_099) archived in R2. It
    contains block pages saved as articles, so use it only to reproduce old results.

    Args:
        files: file indices 0-99; defaults to all 100
    """
    files = range(100) if files is None else files
    paths = [f"{V1_PREFIX}/articles_{int(i):03d}.jsonl" for i in files]
    columns = "{" + ", ".join(f"'{k}': '{v}'" for k, v in V1_COLUMNS.items()) + "}"
    return connect().execute(
        f"SELECT * FROM read_json({_sql_list(paths)}, format = 'newline_delimited', "
        f"columns = {columns})"
    ).df()


def _sql_list(paths: list[str]) -> str:
    """SQL list literal of file paths."""
    return "[" + ", ".join("'" + p.replace("'", "''") + "'" for p in paths) + "]"


def search_term(df: pd.DataFrame, term: str, case_sensitive: bool = False) -> pd.DataFrame:
    """Rows whose `text` matches `term` (a regular expression)."""
    mask = df["text"].fillna("").str.contains(term, case=case_sensitive, regex=True)
    return df[mask]


def get_term_counts(df: pd.DataFrame, terms: list[str]) -> dict[str, dict]:
    """For each term, the number and percentage of rows whose `text` contains it."""
    text = df["text"].fillna("").str.lower()
    results = {}
    for term in terms:
        count = int(text.str.contains(term.lower(), regex=False).sum())
        results[term] = {"count": count, "percentage": 100 * count / len(df) if len(df) else 0}
    return results


def filter_by_source(df: pd.DataFrame, sources: list[str]) -> pd.DataFrame:
    """Rows from the given outlet domains."""
    return df[df["source"].isin(sources)]


def filter_by_date(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    column: str = "gdelt_date",
) -> pd.DataFrame:
    """Rows with `column` between start_date and end_date (ISO dates, inclusive).

    `gdelt_date` is GDELT's crawl time and is always set. `page_pub_ts` is GDELT's
    publish time and is missing for about half of the articles.
    """
    dates = pd.to_datetime(df[column], errors="coerce", utc=True)
    mask = pd.Series(True, index=df.index)
    if start_date:
        mask &= dates >= pd.Timestamp(start_date, tz="UTC")
    if end_date:
        mask &= dates < pd.Timestamp(end_date, tz="UTC") + pd.Timedelta(days=1)
    return df[mask]


def get_stats(df: pd.DataFrame, date_column: str = "gdelt_date") -> dict:
    """Row count, outlet count, date range, top 10 outlets and mean text length."""
    dates = pd.to_datetime(df[date_column], errors="coerce", utc=True)
    has_dates = dates.notna().any()
    return {
        "total_articles": len(df),
        "unique_sources": df["source"].nunique(),
        "date_range": (
            dates.min().strftime("%Y-%m-%d") if has_dates else None,
            dates.max().strftime("%Y-%m-%d") if has_dates else None,
        ),
        "top_sources": df["source"].value_counts().head(10).to_dict(),
        "avg_text_length": df["text"].fillna("").str.len().mean(),
    }


def export_to_json(df: pd.DataFrame, filename: str, format: str = "jsonl") -> None:
    """Write df to a JSON lines (`jsonl`) or JSON array (`json`) file."""
    if format not in ("jsonl", "json"):
        raise ValueError("format must be 'jsonl' or 'json'")
    df.to_json(filename, orient="records", lines=format == "jsonl",
               indent=None if format == "jsonl" else 2, date_format="iso")
    print(f"Exported {len(df):,} articles to {filename}")
