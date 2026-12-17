"""Streaming type-inferring CSV/JSONL-to-SQLite loader with auto indexes and FTS."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

_INT_RE = re.compile(r"^-?\d+$")
_FLOAT_RE = re.compile(r"^-?\d+\.\d+(?:[eE][+-]?\d+)?$")


def infer_type(values):
    sample = [v for v in values if v not in (None, "")][:100]
    if not sample:
        return "TEXT"
    if all(_INT_RE.match(str(v)) for v in sample):
        return "INTEGER"
    if all(_FLOAT_RE.match(str(v)) or _INT_RE.match(str(v)) for v in sample):
        return "REAL"
    lowered = [str(v).lower() for v in sample]
    if all(v in {"true", "false"} for v in lowered):
        return "BOOLEAN"
    return "TEXT"


def _convert(value, col_type):
    if value in (None, ""):
        return None
    if col_type == "INTEGER":
        return int(value)
    if col_type == "REAL":
        return float(value)
    if col_type == "BOOLEAN":
        return 1 if str(value).lower() == "true" else 0
    return str(value)


def _quote(name):
    return '"' + str(name).replace('"', '""') + '"'


def load_csv(conn, path, table, create_index=True, fts=False):
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    types = {col: infer_type([r.get(col) for r in rows]) for col in fieldnames}
    col_ddl = ", ".join(f"{_quote(c)} {types[c]}" for c in fieldnames)
    conn.execute(f"CREATE TABLE IF NOT EXISTS {_quote(table)} ({col_ddl})")
    if rows:
        cols = ", ".join(_quote(c) for c in fieldnames)
        marks = ", ".join("?" for _ in fieldnames)
        with conn:
            conn.executemany(
                f"INSERT INTO {_quote(table)} ({cols}) VALUES ({marks})",
                [[_convert(r.get(c), types[c]) for c in fieldnames] for r in rows],
            )
    indexes = []
    if create_index:
        for col in fieldnames:
            idx = f"idx_{table}_{col}"
            conn.execute(
                f"CREATE INDEX IF NOT EXISTS {_quote(idx)} ON {_quote(table)} ({_quote(col)})"
            )
            indexes.append(idx)
    if fts:
        text_cols = [c for c in fieldnames if types[c] == "TEXT"]
        if text_cols:
            cols_sql = ", ".join(_quote(c) for c in text_cols)
            conn.execute(
                f"CREATE VIRTUAL TABLE IF NOT EXISTS {_quote(table + '_fts')} "
                f"USING fts5({cols_sql})"
            )
            conn.commit()
    conn.commit()
    return {
        "table": table,
        "columns": fieldnames,
        "types": types,
        "rows": len(rows),
        "indexes": indexes,
    }


def load_jsonl(conn, path, table):
    rows = []
    keys = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                rows.append(row)
                for key in row:
                    if key not in keys:
                        keys.append(key)
    types = {col: infer_type([r.get(col) for r in rows]) for col in keys}
    col_ddl = ", ".join(f"{_quote(c)} {types[c]}" for c in keys)
    conn.execute(f"CREATE TABLE IF NOT EXISTS {_quote(table)} ({col_ddl})")
    if rows:
        cols = ", ".join(_quote(c) for c in keys)
        marks = ", ".join("?" for _ in keys)
        converted = []
        for row in rows:
            vals = []
            for col in keys:
                value = row.get(col)
                vals.append(
                    _convert(value, types[col])
                    if not isinstance(value, (list, dict))
                    else json.dumps(value)
                )
            converted.append(vals)
        with conn:
            conn.executemany(f"INSERT INTO {_quote(table)} ({cols}) VALUES ({marks})", converted)
    conn.commit()
    return {"table": table, "columns": keys, "types": types, "rows": len(rows)}


def load_file(conn, path, table, fts=False):
    suffix = Path(path).suffix.lower()
    if suffix == ".jsonl":
        return load_jsonl(conn, path, table)
    return load_csv(conn, path, table, fts=fts)
