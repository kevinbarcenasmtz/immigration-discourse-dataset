# Changelog

All notable changes to the immigration-discourse-dataset will be documented here.

## [0.2.0] - Unreleased

The corpus moved from AWS S3 to Cloudflare R2 and was rebuilt. The rebuilt corpus
has 642,130 validated articles in Parquet. The old corpus contained about 210k
block pages saved as articles.

### Changed
- `load_data()` reads the rebuilt corpus from R2 with DuckDB. It takes filters
  (`sources`, `years`, `selected_by`, `columns`, `limit`) instead of file indices.
- New schema. `header` is now `description`, `authors` is now `author` (a string),
  and `publish_date` is replaced by `gdelt_date` (GDELT's crawl time, always set)
  and `page_pub_ts` (GDELT's publish time, about half missing).
- `filter_by_date()` and `get_stats()` use `gdelt_date` by default.
- Credentials are a personal read-only R2 token: `R2_ACCOUNT_ID`,
  `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`.
- Dependencies: `duckdb` replaces `boto3`, `s3fs`, `fsspec` and `numpy`.

### Added
- `connect()` and `query(sql)` for SQL against the `articles` view.
- `load_v1()` loads the old corpus, archived in R2 under `v1/`, to reproduce
  results from the *SEM 2026 paper.
- `setup_r2.sh` sets the credentials for one terminal session.

### Removed
- `clear_cache()`, `setup_aws.sh` and `examples/aws_config.py`.

## Earlier unreleased changes

### Added
- `dataset_analysis.ipynb`: corpus-wide analysis notebook (summary stats, term-usage analysis, source diversity, text-quality checks, data-statement generation) with local parquet caching.
- ML/NLP working rules in `CLAUDE.md` covering pipeline discipline, sklearn/PyTorch/Transformers conventions, evaluation, and pre-submission checklist.

### Changed
- Refactored `immigration_corpus.py` into a proper package at `immigration_corpus/` (public API unchanged).
- `.gitignore` now excludes `*.egg-info/`, the notebook's regenerable artifacts (`dataset_cache.parquet`, `data_statement.md`), and per-developer `.claude/` settings.
- Cleared executed outputs from `examples/jupyter_template.ipynb` so the template ships clean.

### Planned (Subject to change)
- Media bias labels (custom classification or?)
- Sentiment analysis scores
- Topic modelring results
- Connotation vs denotation analysis
- Partisan word usage indicators

## [0.1.0] - 2025-01-27

### Added
- Initial release of immigration-discourse-dataset library
- Core data loading with s3 caching
- Search & filter utilities (`search_term`, `filter_by_date`, `filter_by_source`)
- Statistical analysis (`get_stats`, `get_term_counts`)
- Export functionality (`export_to_json`)
- Team onboarding documentation

### Dataset Schema
- `source`: News outlet domain
- `url`: Article URL
- `title`: Article headline
- `header`: Article subtitle
- `text`: Full article text
- `authors`: List of authors
- `publish_date`: ISO format timestamp
