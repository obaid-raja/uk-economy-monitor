"""Derived measures and the 'state of the economy' summary table."""
import numpy as np
import pandas as pd

from econ.series import BY_KEY, INFLATION_TARGET


def derived(df: pd.DataFrame) -> pd.DataFrame:
    """Add measures built from the raw series."""
    out = pd.DataFrame(index=df.index)
    # Pay growth (3-month average, year on year) minus CPI inflation over the same 3 months.
    # ONS's own "real pay" uses CPIH; this is a close, transparent approximation.
    out["real_pay"] = df["regular_pay"] - df["cpi"].rolling(3).mean()
    # GDP growth the way ONS headlines it: latest 3 months vs the previous 3 months.
    g = df["gdp_index"].rolling(3).mean()
    out["gdp_3m"] = 100 * (g / g.shift(3) - 1)
    out["retail_yoy"] = 100 * (df["retail_volume"] / df["retail_volume"].shift(12) - 1)
    out["mortgage_2y_spread"] = df["mortgage_2y"] - df["bank_rate"]
    out["real_bank_rate"] = df["bank_rate"] - df["cpi"]
    return out


DERIVED_LABELS = {
    "real_pay": ("Real regular pay growth (pay growth minus CPI)", "pts"),
    "gdp_3m": ("GDP growth, 3 months on previous 3 months", "%"),
    "retail_yoy": ("Retail sales volume, year on year", "%"),
    "mortgage_2y_spread": ("2-year fixed mortgage rate minus Bank Rate", "pts"),
    "real_bank_rate": ("Bank Rate minus CPI inflation", "pts"),
}

HEADLINE = ["cpi", "core", "services", "regular_pay", "real_pay", "unemployment", "employment",
            "gdp_3m", "retail_yoy", "bank_rate", "mortgage_2y", "mortgage_5y"]


def _label(key):
    return BY_KEY[key]["label"] if key in BY_KEY else DERIVED_LABELS[key][0]


def summary(df: pd.DataFrame) -> pd.DataFrame:
    """Latest value of each headline measure, with the previous month and a year ago."""
    full = pd.concat([df, derived(df)], axis=1)
    rows = []
    for key in HEADLINE:
        s = full[key].dropna()
        last = s.index[-1]
        prev = s.get(last - pd.DateOffset(months=1), np.nan)
        year = s.get(last - pd.DateOffset(years=1), np.nan)
        rows.append(dict(key=key, measure=_label(key), period=last.strftime("%b %Y"),
                         latest=round(s.iloc[-1], 2), previous=round(prev, 2), year_ago=round(year, 2),
                         change_on_year=round(s.iloc[-1] - year, 2)))
    return pd.DataFrame(rows)


def facts(df: pd.DataFrame, decisions: pd.DataFrame) -> dict:
    """Numbers quoted in the README and monthly notes, computed in one place."""
    d = derived(df)
    cpi = df["cpi"].dropna()
    last = cpi.index[-1]
    above = cpi[cpi > INFLATION_TARGET]
    # length of the current run of months with inflation above target
    run = 0
    for v in cpi.iloc[::-1]:
        if v > INFLATION_TARGET:
            run += 1
        else:
            break
    low = cpi.iloc[-12:].idxmin()   # lowest point in the last 12 months
    latest_decision = decisions.iloc[-1]
    prior = decisions.iloc[-2]
    return dict(
        cpi_month=last.strftime("%B %Y"), cpi=cpi.iloc[-1], cpi_prev=cpi.iloc[-2],
        cpi_year_ago=cpi.get(last - pd.DateOffset(years=1)),
        cpi_low_12m=cpi.loc[low], cpi_low_month=low.strftime("%B %Y"),
        months_above_target=run,
        core=df["core"].dropna().iloc[-1], services=df["services"].dropna().iloc[-1],
        goods=df["goods"].dropna().iloc[-1], food=df["food"].dropna().iloc[-1],
        bank_rate_now=latest_decision.value, bank_rate_change_date=latest_decision.date.strftime("%d %B %Y"),
        bank_rate_before=prior.value,
        pay=df["regular_pay"].dropna().iloc[-1], pay_month=df["regular_pay"].dropna().index[-1].strftime("%B %Y"),
        real_pay=d["real_pay"].dropna().iloc[-1],
        unemployment=df["unemployment"].dropna().iloc[-1],
        unemployment_year_ago=df["unemployment"].dropna().iloc[-13],
        unemployment_month=df["unemployment"].dropna().index[-1].strftime("%B %Y"),
        gdp_3m=d["gdp_3m"].dropna().iloc[-1], gdp_month=d["gdp_3m"].dropna().index[-1].strftime("%B %Y"),
        mortgage_2y=df["mortgage_2y"].dropna().iloc[-1],
        mortgage_2y_low=df["mortgage_2y"].loc["2025-01-01":].min(),
        mortgage_2y_low_month=df["mortgage_2y"].loc["2025-01-01":].idxmin().strftime("%B %Y"),
        mortgage_month=df["mortgage_2y"].dropna().index[-1].strftime("%B %Y"),
        retail_yoy=d["retail_yoy"].dropna().iloc[-1],
    )
