# db-csv-to-sqlite

Streaming type-inferring CSV/JSONL-to-SQLite loader creating typed tables, per-column indexes, and optional FTS5 text tables. A Python package for storage engines, SQLite internals, and caching that runs locally, with a test suite designed to pass completely offline.

## Problem

Loading CSVs needs type detection and indexes, not all-TEXT dumps. This loader samples values to infer INTEGER/REAL/BOOLEAN/TEXT, converts rows, and can add FTS over text columns.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Load a CSV file:

```bash
db-csv-to-sqlite people.csv --db app.db --table people --json
```

3. Demo load:

```bash
db-csv-to-sqlite --json
```

## Architecture

Types infer from the first 100 non-empty samples per column. Tables create with inferred DDL, rows insert converted, indexes add per column, and FTS5 mirrors TEXT columns when `--fts` is set.

## Usage

```python
from db_csv_to_sqlite import load_csv

result = load_csv(conn, "people.csv", "people", fts=True)
print(result["types"])
```

CLI flags: optional positional `csv`, `--db PATH`, `--table`, `--fts`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
