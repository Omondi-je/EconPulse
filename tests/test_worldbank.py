from econpulse.ingestion.worldbank import parse
from econpulse.storage import connect, upsert_observations

# Fake fixture values, shaped like the World Bank API response
RECORDS = [
    {"countryiso3code": "KEN", "date": "2022", "value": 7.5},
    {"countryiso3code": "KEN", "date": "2021", "value": 6.0},
    {"countryiso3code": "KEN", "date": "2020", "value": None},
]


def test_parse_drops_nulls_and_sorts():
    df = parse(RECORDS, "FP.CPI.TOTL.ZG")
    assert len(df) == 2
    assert df["period"].dt.year.tolist() == [2021, 2022]
    assert (df["series_id"] == "WB.FP.CPI.TOTL.ZG").all()


def test_upsert_is_idempotent(tmp_path):
    con = connect(tmp_path / "t.duckdb")
    df = parse(RECORDS, "FP.CPI.TOTL.ZG")
    upsert_observations(con, df)
    upsert_observations(con, df)
    assert con.execute("select count(*) from observations").fetchone()[0] == 2
    con.close()
