from datetime import datetime, timezone

import pandas as pd
import requests

from econpulse.storage import connect, upsert_observations

BASE = "https://api.worldbank.org/v2/country/{country}/indicator/{indicator}"


def fetch_raw(country: str, indicator: str) -> list[dict]:
    resp = requests.get(
        BASE.format(country=country, indicator=indicator),
        params={"format": "json", "per_page": 20000},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    if len(payload) < 2 or payload[1] is None:
        raise ValueError(f"No data returned: {payload}")
    return payload[1]


def parse(records: list[dict], indicator: str) -> pd.DataFrame:
    retrieved = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC
    rows = [
        {
            "series_id": f"WB.{indicator}",
            "source": "worldbank",
            "country": rec["countryiso3code"],
            "period": pd.Timestamp(year=int(rec["date"]), month=1, day=1),
            "frequency": "A",
            "value": float(rec["value"]),
            "retrieved_at": retrieved,
        }
        for rec in records
        if rec["value"] is not None
    ]
    return pd.DataFrame(rows).sort_values("period").reset_index(drop=True)


def main() -> None:
    indicator = "FP.CPI.TOTL.ZG"
    df = parse(fetch_raw("KEN", indicator), indicator)
    con = connect()
    n = upsert_observations(con, df)
    total = con.execute(
        "select count(*) from observations where series_id = ?", [f"WB.{indicator}"]
    ).fetchone()[0]
    con.close()
    print(f"upserted {n} rows; {total} rows stored for WB.{indicator}")


if __name__ == "__main__":
    main()
