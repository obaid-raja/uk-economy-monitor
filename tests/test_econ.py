import numpy as np
import pandas as pd
import pytest

from econ import fetch, forecast as F

ONS_SAMPLE = '''"Title","CPI ANNUAL RATE 00: ALL ITEMS 2015=100"
"CDID","D7G7"
"Release date","18-11-2026"
"Next release","16 December 2026"
"2025","3.4"
"2025 Q4","3.4"
"2026 SEP","3.5"
"2026 OCT","3.6"
'''

BOE_SAMPLE = "DATE,IUMBV34\n30 Sep 2026,5.13\n31 Oct 2026,5.39\n"


def test_parse_ons_keeps_only_monthly_rows_and_reads_release_dates():
    df, meta = fetch.parse_ons_csv(ONS_SAMPLE)
    assert list(df["date"]) == [pd.Timestamp("2026-09-01"), pd.Timestamp("2026-10-01")]
    assert list(df["value"]) == [3.5, 3.6]
    assert fetch._parse_release_date(meta["Next release"]) == "2026-12-16"
    assert fetch._parse_release_date(meta["Release date"]) == "2026-11-18"


def test_parse_boe_moves_month_end_to_month_start():
    df = fetch.parse_boe_csv(BOE_SAMPLE, "IUMBV34")
    assert list(df["date"]) == [pd.Timestamp("2026-09-01"), pd.Timestamp("2026-10-01")]


def _synthetic(monthly_pct=0.25, years=12):
    dates = pd.date_range("2010-01-01", periods=12 * years, freq="MS")
    index = pd.Series(100 * np.exp(np.arange(len(dates)) * monthly_pct / 100), index=dates)
    return index, F.annual_rate(index)


@pytest.mark.parametrize("model", F.MODELS)
def test_steady_inflation_is_forecast_as_steady(model):
    index, published = _synthetic()
    f = F.forecast_rates(index, published, model)
    assert len(f) == 6
    assert np.allclose(f.to_numpy(), published.iloc[-1], atol=0.05)


def test_base_effect_one_off_fall_a_year_ago_lifts_next_years_rate():
    index, _ = _synthetic()
    # prices fell 1% in one month last year, then carried on rising as normal
    drop_month = index.index[-12]
    index.loc[drop_month:] *= 0.99
    published = F.annual_rate(index)
    f = F.forecast_rates(index, published, "Seasonal pattern", h=1)
    assert f.iloc[0] > published.iloc[-1] + 0.8


def test_forecast_is_anchored_on_the_published_rate():
    index, published = _synthetic()
    shifted = published + 0.1          # as if ONS's unrounded rate were 0.1 higher
    f = F.forecast_rates(index, shifted, "Seasonal pattern")
    assert f.iloc[0] == pytest.approx(shifted.iloc[-1], abs=0.05)
    assert F.forecast_rates(index, shifted, "Naive").iloc[0] == shifted.iloc[-1]


def test_ledger_records_once_per_data_month(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "LEDGER", tmp_path / "ledger.csv")
    monkeypatch.setattr(F, "FORECAST_DIR", tmp_path)
    fc = pd.DataFrame({"target": pd.date_range("2026-11-01", periods=6, freq="MS"), "horizon": range(1, 7),
                       "forecast": 3.9, "lo80": 3.5, "hi80": 4.2, "naive": 3.6})
    assert F.record(fc, pd.Timestamp("2026-10-01"), "m", "2026-11-25") is True
    assert F.record(fc.assign(forecast=9.9), pd.Timestamp("2026-10-01"), "m", "2026-11-26") is False
    ledger = F.load_ledger()
    assert len(ledger) == 6 and (ledger.forecast == 3.9).all()


def test_readme_shows_the_newest_note(tmp_path, monkeypatch):
    from econ import readme
    (tmp_path / "commentary").mkdir()
    (tmp_path / "commentary" / "2026-11.md").write_text("old note", encoding="utf-8")
    (tmp_path / "commentary" / "2026-12.md").write_text("new note", encoding="utf-8")
    (tmp_path / "README.md").write_text(f"top\n{readme.START}\nstale\n{readme.END}\nbottom", encoding="utf-8")
    monkeypatch.setattr(readme, "COMMENTARY", tmp_path / "commentary")
    monkeypatch.setattr(readme, "README", tmp_path / "README.md")
    assert readme.update() is True
    text = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "new note" in text and "old note" not in text and "stale" not in text
    assert text.startswith("top") and text.endswith("bottom") and "December 2026" in text


def test_stored_data_passes_validation():
    from run_update import validate
    checks = validate(fetch.load_all(), fetch.load_decisions())
    assert len(checks) == 2


def test_app_runs():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value == "UK Economy Monitor"
