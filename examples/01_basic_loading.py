"""Load part of the corpus, search it, and compare term usage.

Needs your R2 credentials in the environment (see the README).
"""
from immigration_corpus import get_stats, get_term_counts, load_data, query, search_term

# Article counts per outlet, computed in R2 without loading any text.
print(query("SELECT source, count(*) AS articles FROM articles GROUP BY source ORDER BY 2 DESC"))

# Fox News and CNN articles from GDELT's 2018 crawl.
df = load_data(sources=["foxnews.com", "cnn.com"], years=[2018])
print(f"Loaded {len(df):,} articles")

results = search_term(df, "illegal alien")
print(f"'illegal alien': {len(results):,} articles")

for term, stats in get_term_counts(df, ["illegal alien", "undocumented immigrant"]).items():
    print(f"{term}: {stats['count']:,} articles ({stats['percentage']:.2f}%)")

stats = get_stats(df)
print(f"{stats['total_articles']:,} articles from {stats['unique_sources']} outlets, "
      f"{stats['date_range'][0]} to {stats['date_range'][1]}")
