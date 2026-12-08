import os
from datetime import datetime, timezone

import pandas as pd
import requests

from econpulse.storage import connect, upsert_observations

URL = "https://api.eia.gov/v2/petroleum/pri/spt/data/"
SERIES = "RBRTE"  # Europe Brent spot price FOB, $/bbl
NULLS = {None, "", "NA", "--"}


def fetch_raw(series: str = SERIES) -> list[dict]:
    key = os.environ.get("EIA_API_KEY")
    if not key:
        raise RuntimeError("EIA_API_KEY not set (add it as a Codespaces secret)")
    resp = requests.get(
        URL,
        params={
            "api_key": key,
            "frequency": "monthly",
            "data[0]": "value",
            "facets[series][]": series,
            "sort[0][column]": "period",
            "sort[0][direction]": "asc",
            "length": 5000,
        },
        timeout=30,
    )
    if not resp.ok:
        # Don't use raise_for_status: its message includes the URL, which contains the key
        raise RuntimeError(f"EIA request failed with status {resp.status_code}")
    body = resp.json()["response"]
    data = body["data"]
    if int(body.get("total", len(data))) > len(data):
        raise RuntimeError(f"Truncated: {len(data)} of {body['total']} rows returned")
    return data


def parse(records: list[dict], series: str = SERIES) -> pd.DataFrame:
    retrieved = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC
    rows = []
    for rec in records:
        if rec["units"] != "$/BBL":
            raise ValueError(f"Unexpected units {rec['units']!r} at {rec['period']}")
        if rec["value"] in NULLS:
            continue
        rows.append(
            {
                "series_id": f"EIA.{series}",
                "source": "eia",
                "country": "WLD",
                "period": pd.Timestamp(f"{rec['period']}-01"),
                "frequency": "M",
                "value": float(rec["value"]),
                "retrieved_at": retrieved,
            }
        )
    return pd.DataFrame(rows).sort_values("period").reset_index(drop=True)


def main() -> None:
    df = parse(fetch_raw())
    con = connect()
    n = upsert_observations(con, df)
    lo, hi, total = con.execute(
        "select min(period), max(period), count(*) from observations where series_id = ?",
        [f"EIA.{SERIES}"],
    ).fetchone()
    con.close()
    print(f"upserted {n} rows; EIA.{SERIES}: {total} rows, {lo} to {hi}")


if __name__ == "__main__":
    main()
