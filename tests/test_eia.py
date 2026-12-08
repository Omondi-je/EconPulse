import pytest

from econpulse.ingestion.eia import parse


def rec(period, value, units="$/BBL"):
    return {"period": period, "value": value, "units": units}


def test_parse_converts_strings_and_skips_nulls():
    df = parse([rec("1987-06", "18.86"), rec("1987-05", "18.58"), rec("1987-07", None)])
    assert len(df) == 2
    assert df["value"].tolist() == [18.58, 18.86]
    assert df["period"].dt.strftime("%Y-%m-%d").tolist() == ["1987-05-01", "1987-06-01"]
    assert (df["series_id"] == "EIA.RBRTE").all()
    assert (df["frequency"] == "M").all()


def test_parse_rejects_unexpected_units():
    with pytest.raises(ValueError, match="Unexpected units"):
        parse([rec("1987-05", "18.58", units="$/GAL")])


def test_parse_rejects_garbage_value():
    with pytest.raises(ValueError):
        parse([rec("1987-05", "n/a?")])
