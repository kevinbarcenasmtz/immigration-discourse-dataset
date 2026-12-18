# Team guide

How to start working with the immigration news corpus.

## 1. Install

In your own project folder:

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\Activate.ps1
pip install git+https://github.com/kevinbarcenasmtz/immigration-discourse-dataset.git
```

To update later, run the same `pip install` with `--upgrade`.

## 2. Get your R2 token

Ask the owner of this project for a read-only R2 token. Each person gets their own. You will receive
an account ID, an access key ID and a secret access key.

## 3. Set your credentials

Set them in the terminal before starting Python or Jupyter. They last until you
close the terminal.

```powershell
# PowerShell
$env:R2_ACCOUNT_ID        = "..."
$env:R2_ACCESS_KEY_ID     = "..."
$env:R2_SECRET_ACCESS_KEY = "..."
jupyter notebook
```

```bash
# bash/zsh, from a clone of this repo
source setup_r2.sh
jupyter notebook
```

Or enter them inside a notebook, without saving them in it:

```python
import os
from getpass import getpass

for name in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"):
    os.environ[name] = getpass(name + ": ")
```

Never commit the values, put them in a notebook cell as text, or share them.

## 4. Load data

```python
from immigration_corpus import load_sample, load_data, query

sample = load_sample(n=1000)     # quick test, about 1,000 random articles

df = load_data(sources=["breitbart.com", "foxnews.com"], years=[2019, 2020])

query("""
    SELECT source, year(gdelt_date) AS year, count(*) AS n
    FROM articles
    GROUP BY ALL ORDER BY source, year
""")
```

Filter before loading. The full corpus takes several GB of memory. `query()` runs
in DuckDB and only downloads the columns it uses. Counting articles is fast, but a
query that reads `text`, such as `WHERE text ILIKE '%illegal alien%'`, downloads
the text of every article it scans. Narrow it by `source` or `gdelt_date` first.

See the [README](../README.md) for the columns and all functions.

## Dates

- `gdelt_date` is when GDELT crawled the article. It is always set. Use it for
  year filters.
- `page_pub_ts` is GDELT's publish time. It is missing for about half of the
  articles.

## Getting help

Open an issue on GitHub.
