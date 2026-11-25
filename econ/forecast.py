"""Forecast UK CPI inflation 1 to 6 months ahead, backtest it, and keep a live record.

All models forecast the monthly change in the CPI index, then turn the forecast
index into an annual inflation rate. This captures *base effects*: next month's
annual rate depends on how much prices rise this month compared with how much
they rose in the same month last year, which is already known.

CPI is not revised after publication, so a backtest on today's data uses exactly
the numbers a forecaster would have had at the time.
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from econ.series import FORECAST_DIR

HORIZONS = range(1, 7)
SEASON_YEARS = 5           # years of history used for the typical monthly pattern
MOMENTUM_WINDOW = 36       # months used to estimate how persistent surprises are
SARIMA_WINDOW = 120        # months of history each SARIMA fit uses
MODELS = ["Naive", "Seasonal pattern", "Seasonal + momentum", "SARIMA"]
MODEL_RULE = "lowest mean absolute error across horizons 1 to 6, origins January 2015 onwards"


def monthly_change(index: pd.Series) -> pd.Series:
    """Monthly log change of the price index, in percent."""
    return 100 * np.log(index).diff()


def annual_rate(index: pd.Series) -> pd.Series:
    return 100 * (index / index.shift(12) - 1)


def _seasonal_means(y: pd.Series) -> pd.Series:
    """Typical monthly change for each calendar month over the last SEASON_YEARS years.

    The median, not the mean, so one extreme year (April 2022's energy price cap
    rise) does not set the pattern for every later April.
    """
    recent = y.iloc[-12 * SEASON_YEARS:]
    return recent.groupby(recent.index.month).median()


def _path_naive(index, y, h):
    return None  # handled directly in forecast_rates


def _path_seasonal(index, y, h):
    s = _seasonal_means(y)
    future = pd.date_range(index.index[-1] + pd.offsets.MonthBegin(), periods=h, freq="MS")
    return pd.Series([s[d.month] for d in future], index=future)


def _path_momentum(index, y, h):
    """Seasonal pattern plus an AR(1) on recent deviations from it."""
    s = _seasonal_means(y)
    hist = y.iloc[-MOMENTUM_WINDOW:]
    dev = hist - np.array([s[d.month] for d in hist.index])
    x, z = dev.iloc[:-1].to_numpy(), dev.iloc[1:].to_numpy()
    phi = float(np.clip((x @ z) / (x @ x), 0, 0.95)) if (x @ x) > 0 else 0.0
    last = dev.iloc[-1]
    future = pd.date_range(index.index[-1] + pd.offsets.MonthBegin(), periods=h, freq="MS")
    return pd.Series([s[d.month] + last * phi ** (k + 1) for k, d in enumerate(future)], index=future)


def _path_sarima(index, y, h):
    hist = y.iloc[-SARIMA_WINDOW:].copy()
    hist.index = pd.DatetimeIndex(hist.index, freq="MS")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = SARIMAX(hist, order=(1, 0, 0), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
    return fit.forecast(h)


PATHS = {"Seasonal pattern": _path_seasonal, "Seasonal + momentum": _path_momentum, "SARIMA": _path_sarima}


def forecast_rates(index: pd.Series, published: pd.Series, model: str, h: int = 6) -> pd.Series:
    """Forecast annual CPI inflation for the h months after the last month of `index`.

    ONS publishes the index rounded to 1 decimal place but calculates the official
    rate from unrounded indices, so a rate rebuilt from the published index can be
    0.1 to 0.2 points out. The forecast is therefore anchored on the official
    published rate: official rate now + the change the model expects.
    """
    index = index.dropna()
    future = pd.date_range(index.index[-1] + pd.offsets.MonthBegin(), periods=h, freq="MS")
    anchor = published.loc[index.index[-1]]
    if model == "Naive":
        return pd.Series(anchor, index=future)
    y = monthly_change(index).dropna()
    path = PATHS[model](index, y, h)
    level = index.iloc[-1] * np.exp(path.cumsum().to_numpy() / 100)
    year_ago = index.reindex(future - pd.DateOffset(years=1)).to_numpy()
    model_rate = 100 * (level / year_ago - 1)
    now_rate = annual_rate(index).iloc[-1]
    return pd.Series(anchor + (model_rate - now_rate), index=future)


def backtest(index: pd.Series, published: pd.Series, start: str = "2012-01-01", models=MODELS) -> pd.DataFrame:
    """Pseudo-real-time backtest: forecast from every month-end origin, compare with outcomes.

    Outcomes are the official published rates, the numbers a forecast is judged on.
    """
    index = index.dropna()
    actual = published
    last = min(index.index[-1], published.dropna().index[-1])
    rows = []
    for origin in index.index[index.index >= pd.Timestamp(start)]:
        if origin >= last:
            break
        hist = index.loc[:origin]
        for model in models:
            f = forecast_rates(hist, published, model)
            for k, (target, value) in enumerate(f.items(), start=1):
                if target <= last:
                    rows.append(dict(origin=origin, model=model, horizon=k, target=target,
                                     forecast=value, actual=actual.loc[target]))
    bt = pd.DataFrame(rows)
    bt["error"] = bt["forecast"] - bt["actual"]
    return bt


def accuracy(bt: pd.DataFrame, since: str = "2015-01-01", exclude=None) -> pd.DataFrame:
    """Mean absolute error (percentage points) by model and horizon."""
    d = bt[bt.origin >= pd.Timestamp(since)]
    if exclude:
        lo, hi = map(pd.Timestamp, exclude)
        d = d[(d.target < lo) | (d.target > hi)]
    t = d.assign(abs_error=d.error.abs()).pivot_table(index="model", columns="horizon", values="abs_error", aggfunc="mean")
    t["mean_1_to_6"] = t.mean(axis=1)
    return t.loc[[m for m in MODELS if m in t.index]].round(3)


def choose_model(bt: pd.DataFrame) -> str:
    return accuracy(bt)["mean_1_to_6"].idxmin()


SHOCK = ("2021-07-01", "2023-12-01")   # energy and post-pandemic inflation surge


def intervals(bt: pd.DataFrame, model: str, since: str = "2015-01-01", exclude=SHOCK) -> pd.DataFrame:
    """80% range from the model's own past errors at each horizon.

    Errors during the 2021-23 surge are left out, so the range describes normal
    times; a new shock of that size would fall outside it. The live scorecard
    checks how often outcomes really land inside.
    """
    d = bt[(bt.model == model) & (bt.origin >= pd.Timestamp(since))]
    if exclude:
        lo, hi = map(pd.Timestamp, exclude)
        d = d[(d.target < lo) | (d.target > hi)]
    q = d.groupby("horizon")["error"].quantile([0.1, 0.9]).unstack()
    q.columns = ["q10", "q90"]
    return q


def current_forecast(index: pd.Series, published: pd.Series, bt: pd.DataFrame, model: str) -> pd.DataFrame:
    f = forecast_rates(index, published, model)
    q = intervals(bt, model)
    out = pd.DataFrame({"target": f.index, "horizon": list(HORIZONS), "forecast": f.to_numpy()})
    # error = forecast - actual, so actual = forecast - error
    out["lo80"] = out.forecast - out.horizon.map(q.q90)
    out["hi80"] = out.forecast - out.horizon.map(q.q10)
    out["naive"] = forecast_rates(index, published, "Naive").to_numpy()
    return out


# ---------- live forecast record ----------

LEDGER = FORECAST_DIR / "ledger.csv"
SCORECARD = FORECAST_DIR / "scorecard.csv"
LEDGER_COLS = ["made_on", "data_to", "model", "target", "horizon", "forecast", "lo80", "hi80", "naive"]


def load_ledger() -> pd.DataFrame:
    if LEDGER.exists():
        return pd.read_csv(LEDGER, dtype={"data_to": str, "target": str})
    return pd.DataFrame(columns=LEDGER_COLS)


def record(fc: pd.DataFrame, data_to: pd.Timestamp, model: str, made_on: str) -> bool:
    """Append this month's forecast to the ledger, once per data month. Never edits old rows."""
    ledger = load_ledger()
    key = data_to.strftime("%Y-%m")
    if (ledger["data_to"] == key).any():
        return False
    new = fc.assign(made_on=made_on, data_to=key, model=model,
                    target=fc.target.dt.strftime("%Y-%m"))[LEDGER_COLS]
    new[["forecast", "lo80", "hi80", "naive"]] = new[["forecast", "lo80", "hi80", "naive"]].round(2)
    FORECAST_DIR.mkdir(exist_ok=True)
    pd.concat([ledger, new], ignore_index=True).to_csv(LEDGER, index=False)
    return True


def score(published_cpi: pd.Series) -> pd.DataFrame:
    """Compare every recorded forecast whose month has now been published with the outcome."""
    ledger = load_ledger()
    actual = published_cpi.dropna()
    actual.index = actual.index.strftime("%Y-%m")
    s = ledger[ledger.target.isin(actual.index)].copy()
    for c in ["forecast", "lo80", "hi80", "naive"]:
        s[c] = pd.to_numeric(s[c])
    s["actual"] = pd.to_numeric(s.target.map(actual))
    s["error"] = (s.forecast - s.actual).round(2)
    s["naive_error"] = (s.naive - s.actual).round(2)
    s["inside_80"] = (s.actual >= s.lo80) & (s.actual <= s.hi80)
    s.to_csv(SCORECARD, index=False)
    return s
