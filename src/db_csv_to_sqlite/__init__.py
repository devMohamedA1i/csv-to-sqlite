"""Streaming CSV/JSONL-to-SQLite loader."""

from .core import infer_type, load_csv, load_file, load_jsonl

__version__ = "0.1.0"
__all__ = ["infer_type", "load_csv", "load_file", "load_jsonl"]
