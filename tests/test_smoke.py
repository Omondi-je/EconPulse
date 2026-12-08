import sys

import duckdb


def test_python_version():
    assert sys.version_info[:2] == (3, 12)


def test_duckdb_file_roundtrip(tmp_path):
    db = tmp_path / "t.duckdb"
    con = duckdb.connect(str(db))
    con.execute("create table t as select 42 as x")
    con.close()
    con = duckdb.connect(str(db))
    assert con.execute("select x from t").fetchone()[0] == 42
    con.close()
