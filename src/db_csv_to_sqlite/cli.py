"""CLI for db-csv-to-sqlite."""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from pathlib import Path

from . import __version__
from .core import load_csv


def build_parser():
    p = argparse.ArgumentParser(prog="db-csv-to-sqlite", description="Load CSV into SQLite.")
    p.add_argument("csv", nargs="?", default=None)
    p.add_argument("--db", default=":memory:")
    p.add_argument("--table", default="data")
    p.add_argument("--fts", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


DEMO_CSV = "id,name,score,active\n1,Ada,9.5,true\n2,Grace,8.0,false\n"


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = sqlite3.connect(args.db)
    if args.csv:
        result = load_csv(conn, args.csv, args.table, fts=args.fts)
    else:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write(DEMO_CSV)
            demo_path = handle.name
        result = load_csv(conn, demo_path, args.table, fts=args.fts)
        Path(demo_path).unlink(missing_ok=True)
    safe_table = str(args.table).replace('"', '""')
    result["sample"] = conn.execute(f'SELECT * FROM "{safe_table}" LIMIT 2').fetchall()
    conn.close()
    print(json.dumps(result, indent=2) if args.json else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
