"""Monthly update: download, validate, forecast, score past forecasts, rebuild outputs.

    python run_update.py              # download the latest data and rebuild everything
    python run_update.py --offline    # rebuild from the data already in data/series/

GitHub Actions runs this on ONS release days (see .github/workflows/update.yml)
and commits the result only when the data has changed.
"""
import argparse
import json
from datetime import date

import pandas as pd

from econ import fetch, figures, forecast as F, indicators as I, readme
from econ.series import FORECAST_DIR, OUTPUTS, ROOT

TABLES, FIGS = OUTPUTS / "tables", OUTPUTS / "figures"


def validate(df: pd.DataFrame, decisions: pd.DataFrame) -> list[str]:
    """Checks that stop the update if anything looks wrong. Returns human-readable results."""
    out = []
    cpi, idx = df["cpi"].dropna(), df["cpi_index"].dropna()
    assert cpi.index[-1] == idx.index[-1], "CPI rate and CPI index end in different months"
    months = pd.date_range(cpi.index[0], cpi.index[-1], freq="MS")
    assert len(months) == len(cpi), "Gap in the monthly CPI series"
    # The published rate uses unrounded indices; rebuilt from the 1-dp index it should be within 0.25.
    diff = (F.annual_rate(idx).round(1) - cpi).dropna().abs()
    assert diff.max() <= 0.25, f"CPI rate rebuilt from the index is {diff.max():.2f} points out"
    out.append(f"CPI annual rate rebuilt from the index: within {diff.max():.1f} points of the published rate "
               f"in all {len(diff)} months (the index is published rounded).")
    # Bank Rate: the BoE month-end series must agree with the daily decisions series.
    daily = decisions.set_index("date")["value"].sort_index()
    br = df["bank_rate"].dropna().loc["2015-01-01":]
    month_end = [daily[daily.index <= d + pd.offsets.MonthEnd(0)].iloc[-1] for d in br.index]
    mism = int((pd.Series(month_end, index=br.index) != br).sum())
    assert mism == 0, f"Bank Rate month-end series disagrees with daily decisions in {mism} months"
    out.append(f"Bank Rate: month-end series matches the daily decisions in all {len(br)} months since 2015.")
    for k in ["cpi", "unemployment", "regular_pay", "mortgage_2y"]:
        s = df[k].dropna()
        assert (pd.Timestamp.today() - s.index[-1]).days < 200, f"{k} looks stale ({s.index[-1]:%b %Y})"
    return out


def main(offline: bool = False, message_file: str | None = None) -> None:
    for d in (TABLES, FIGS, FORECAST_DIR):
        d.mkdir(parents=True, exist_ok=True)
    changed = [] if offline else fetch.update_all()
    df, decisions = fetch.load_all(), fetch.load_decisions()
    checks = validate(df, decisions)
    for c in checks:
        print("check:", c)

    idx, pub = df["cpi_index"], df["cpi"]
    bt = F.backtest(idx, pub)
    acc = F.accuracy(bt)
    acc_normal = F.accuracy(bt, exclude=F.SHOCK)
    acc_recent = F.accuracy(bt, since="2024-01-01")
    model = F.choose_model(bt)
    pd.concat({"2015 onwards": acc, "excluding 2021-23 surge": acc_normal, "2024 onwards": acc_recent},
              names=["period"]).to_csv(TABLES / "backtest_accuracy.csv")
    bt.to_csv(TABLES / "backtest_forecasts.csv.gz", index=False)

    fc = F.current_forecast(idx, pub, bt, model)
    fc.assign(target=fc.target.dt.strftime("%Y-%m"), model=model).round(2).to_csv(FORECAST_DIR / "current.csv", index=False)
    data_to = pub.dropna().index[-1]
    added = F.record(fc, data_to, model, date.today().isoformat())
    scored = F.score(pub)

    summ = I.summary(df)
    summ.to_csv(TABLES / "summary.csv", index=False)
    facts = I.facts(df, decisions)
    facts.update(model=model, model_rule=F.MODEL_RULE,
                 mae_model=float(acc.loc[model, "mean_1_to_6"]), mae_naive=float(acc.loc["Naive", "mean_1_to_6"]),
                 mae_model_normal=float(acc_normal.loc[model, "mean_1_to_6"]),
                 mae_naive_normal=float(acc_normal.loc["Naive", "mean_1_to_6"]),
                 checks=checks, updated=date.today().isoformat(), scored_forecasts=int(len(scored)))
    (TABLES / "facts.json").write_text(json.dumps(facts, indent=2, default=float), encoding="utf-8")

    figures.inflation(df, FIGS / "1_inflation.png")
    figures.forecast(df, fc, FIGS / "2_forecast.png")
    figures.backtest(acc, model, FIGS / "3_backtest.png")
    figures.pay_and_prices(df, FIGS / "4_pay_and_prices.png")
    figures.rates(df, decisions, FIGS / "5_rates.png")
    write_status(summ, fc, model, scored, facts)
    readme.update()

    msg = (f"Data update {date.today():%d %b %Y}: CPI to {data_to:%b %Y} ({pub.dropna().iloc[-1]:.1f}%)"
           + (f", new forecast recorded" if added else "") + (f"; changed: {', '.join(changed)}" if changed else ""))
    print(msg)
    if message_file:
        (ROOT / message_file).write_text(msg, encoding="utf-8")


def write_status(summ, fc, model, scored, facts):
    """outputs/STATUS.md: a plain snapshot regenerated on every update."""
    lines = [f"# UK economy: latest figures", "",
             f"Updated automatically on {facts['updated']} from ONS and Bank of England data.", "",
             f"Bank Rate is **{facts['bank_rate_now']:.2f}%** (changed on {facts['bank_rate_change_date']}).", "",
             "| Measure | Period | Latest | A year ago |", "|---|---|---:|---:|"]
    for r in summ.itertuples():
        dp = 2 if r.key in ("bank_rate", "mortgage_2y", "mortgage_5y") else 1
        lines.append(f"| {r.measure} | {r.period} | {r.latest:.{dp}f} | {r.year_ago:.{dp}f} |")
    lines += ["", f"## CPI inflation forecast ({model})", "", "| Month | Forecast | 80% range |", "|---|---:|---|"]
    for r in fc.itertuples():
        lines.append(f"| {r.target:%b %Y} | {r.forecast:.1f}% | {r.lo80:.1f}% to {r.hi80:.1f}% |")
    lines += ["", "## Live forecast record", ""]
    if len(scored):
        lines.append(f"{len(scored)} forecasts scored so far. Mean absolute error {scored.error.abs().mean():.2f} points "
                     f"(naive: {scored.naive_error.abs().mean():.2f}); {scored.inside_80.mean():.0%} landed inside the 80% range.")
    else:
        lines.append("No recorded forecast has reached its target month yet. The first is scored when ONS publishes the next CPI figures.")
    (OUTPUTS / "STATUS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="use stored data, do not download")
    ap.add_argument("--message-file", help="write a one-line commit message to this file")
    a = ap.parse_args()
    main(offline=a.offline, message_file=a.message_file)
