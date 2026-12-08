from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path("data/econpulse.duckdb")

SCHEMA = """
create table if not exists observations (
    series_id    varchar   not null,
    source       varchar   not null,
    country      varchar   not null,
    period       date      not null,
    frequency    varchar   not null,
    value        double,
    retrieved_at timestamp not null,
    primary key (series_id, period)
)
"""


def connect(path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(SCHEMA)
    return con


def upsert_observations(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> int:
    con.register("incoming", df)
    con.execute(
        """
        insert or replace into observations
        select series_id, source, country, cast(period as date),
               frequency, value, retrieved_at
        from incoming
        """
    )
    con.unregister("incoming")
    return len(df)
