import json
import sqlite3

from db_csv_to_sqlite import infer_type, load_csv, load_jsonl
from db_csv_to_sqlite.cli import main

CSV_TEXT = "id,name,score,active\n1,Ada,9.5,true\n2,Grace,8.0,false\n3,Linus,7.25,true\n"


def test_type_inference_and_load(tmp_path):
    assert infer_type(["1", "2"]) == "INTEGER"
    assert infer_type(["1.5", "2"]) == "REAL"
    assert infer_type(["true", "false"]) == "BOOLEAN"
    assert infer_type(["abc"]) == "TEXT"
    csv_path = tmp_path / "data.csv"
    csv_path.write_text(CSV_TEXT)
    conn = sqlite3.connect(":memory:")
    result = load_csv(conn, csv_path, "people")
    assert result["rows"] == 3
    assert result["types"]["id"] == "INTEGER"
    rows = conn.execute("SELECT name, score FROM people WHERE id = 2").fetchall()
    assert rows == [("Grace", 8.0)]


def test_jsonl_and_cli(tmp_path, capsys):
    jsonl = tmp_path / "data.jsonl"
    jsonl.write_text('{"id": 1, "name": "Ada"}\n{"id": 2, "name": "Grace"}\n')
    conn = sqlite3.connect(":memory:")
    result = load_jsonl(conn, jsonl, "people")
    assert result["rows"] == 2
    db = str(tmp_path / "out.db")
    csv_path = tmp_path / "in.csv"
    csv_path.write_text(CSV_TEXT)
    assert main([str(csv_path), "--db", db, "--table", "people", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["rows"] == 3
