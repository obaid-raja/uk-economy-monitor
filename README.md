# UK Economy Monitor

**A live monitor of the UK economy that updates itself. It downloads 17 official ONS and Bank of England series on release days, checks them, forecasts CPI inflation six months ahead, and saves every forecast before the outcome is known, so its accuracy is judged in public. I add a written note each month.**

[![Live app](https://img.shields.io/badge/Live_app-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://uk-economy-monitor.streamlit.app/)
[![data update](https://github.com/obaid-raja/uk-economy-monitor/actions/workflows/update.yml/badge.svg)](https://github.com/obaid-raja/uk-economy-monitor/actions/workflows/update.yml)
[![tests](https://github.com/obaid-raja/uk-economy-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/obaid-raja/uk-economy-monitor/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Data](https://img.shields.io/badge/Data-ONS_%C2%B7_Bank_of_England-1d70b8)

[![The app: CPI inflation, the six-month forecast and its 80% range](docs/app.png)](https://uk-economy-monitor.streamlit.app/)

<sub>The [live app](https://uk-economy-monitor.streamlit.app/) (screenshot from December 2026). The free host sleeps when idle; if you see a "wake up" button, it takes about 30 seconds. **Latest figures:** [outputs/STATUS.md](outputs/STATUS.md), regenerated on every update.</sub>

## At a glance

| 17 | 18% | 11 years | 80% |
|:---:|:---:|:---:|:---:|
| official series, refreshed automatically on release days | smaller forecast errors than a no-change benchmark | of monthly backtests, from 2015, scored against published CPI | of normal-time outcomes fell inside the 80% range, as they should |

## The question

Every analyst role in the UK touches the economy somewhere: pricing, demand, budgets, risk. The questions are always the same. Where is inflation heading, what is driving it, and how far can a forecast be trusted? Anyone can draw a line into the future. The useful part is testing it against a simple benchmark, keeping score in public and saying where it fails.

## This month

<!-- latest-note:start -->
*My note for November 2026. Earlier notes are in [commentary/](commentary/).*

## November 2026: inflation is rising again, and so is Bank Rate

**Data to October 2026 (CPI), September 2026 (pay), August 2026 (jobs).**

**What happened**

- CPI inflation rose to **3.6%** in October, up from a low of 2.6% in June. It has now been above the 2% target for 25 months in a row.
- The rise is coming from **goods**: goods inflation went from 2.2% in July to 3.5% in October. Services (3.7%) and core inflation (2.8%) were flat on the month and are lower than a year ago (4.5% and 3.4%). Food inflation is low at 0.9%.
- The Bank of England **raised Bank Rate from 3.75% to 4.00% on 5 November**, its first increase since August 2023.
- Mortgage rates moved first. The average quoted 2-year fixed rate (75% LTV) rose from 3.93% in January to **5.39% in October**, while Bank Rate did not change in that period. Lenders price fixed deals off market expectations, not today's Bank Rate.
- Regular pay growth slowed to 3.5%, from 4.7% a year earlier. With prices rising about as fast, **real pay growth is close to zero (+0.3 points)**.
- The labour market itself looks steady: unemployment is 4.6%, down from 5.0% a year ago, and GDP grew 0.75% in the three months to September.

**My forecast**

My model expects CPI to rise again to about **3.9% in November**. Most of that is a base effect: prices fell 0.2% between October and November 2025, while November is normally flat to slightly up. When that fall drops out of the annual comparison, the annual rate goes up even if prices behave normally this month. The model then has inflation around 3.9% to 4.0% through the winter and higher in April, when energy, water and other regulated bills usually change. The April number is the least reliable part: it depends on Ofgem's price cap announcement in February, which a statistical model cannot know.

**What I'll check next month**

- Whether November CPI (published 16 December) comes in close to 3.9%. This is the first forecast in the live record, so it is the first real test.
- Whether services inflation keeps falling. If it does, the rise in headline inflation is mostly about goods and base effects, not wages.
- Pay and unemployment for September and October (published 15 December).
<!-- latest-note:end -->

*The charts below are redrawn automatically on every data update.*

![CPI inflation and its main components](outputs/figures/1_inflation.png)

![CPI forecast with its 80% range](outputs/figures/2_forecast.png)

## How good is the forecast?

Each model forecasts the **month-by-month change in the CPI price index**, then turns it into an annual rate. That is how base effects are handled: next month's annual rate depends on this month's price change compared with the same month last year, which is already known.

| Model | What it assumes |
|---|---|
| Naive | Inflation stays where it is (the benchmark to beat) |
| Seasonal pattern | Each month's price change is typical for that calendar month (median of the last 5 years) |
| **Seasonal + momentum** | The seasonal pattern, plus recent surprises fading out gradually |
| SARIMA | A seasonal ARIMA model on monthly price changes (statsmodels) |

**Backtest.** From every month since January 2012, each model forecast the next six months using only the data available at that point, and was scored against the official published rate. CPI is never revised, so this is a fair test of what a forecaster would really have achieved. The model was chosen by a rule fixed before seeing the results: **lowest average error across 1 to 6 months ahead, from 2015 onwards.**

| Mean absolute error, percentage points (figures as of November 2026) | 1 month | 3 months | 6 months | Average 1 to 6 |
|---|---:|---:|---:|---:|
| Naive (no change) | 0.30 | 0.65 | 1.17 | 0.74 |
| **Seasonal + momentum** | 0.28 | 0.54 | 0.92 | **0.61** |
| Excluding the 2021 to 2023 surge: naive | 0.22 | 0.40 | 0.70 | 0.47 |
| Excluding the 2021 to 2023 surge: seasonal + momentum | 0.22 | 0.34 | 0.50 | **0.37** |

- Errors are **about 18% smaller than the naive forecast overall, and 20% smaller in normal times**. Most of the gain is 3 to 6 months ahead.
- In the 2022 energy shock, every model badly under-forecast. A statistical model cannot see a price cap rise before it is announced.
- **Honest caveat:** since 2024, SARIMA has done better than the chosen model (0.40 vs 0.44 points). I kept the rule fixed rather than switching after looking at the results. The live record will show whether that was right.
- The **80% range** comes from the chosen model's own past errors in normal times (2021 to 2023 left out). In the backtest, 80% of normal-time outcomes fell inside it.

![Backtest errors by model and horizon](outputs/figures/3_backtest.png)

### The live record

Every update appends the new forecast to [`forecasts/ledger.csv`](forecasts/ledger.csv). Rows are only ever added, never edited, and the git history proves when each one was made. When ONS publishes a month that was forecast, [`forecasts/scorecard.csv`](forecasts/scorecard.csv) records the error, the naive forecast's error, and whether the outcome landed inside the 80% range. **The first recorded forecast is November 2026 (3.9%), published by ONS on 16 December 2026.**

## Jobs, pay and interest rates

![Pay growth against inflation](outputs/figures/4_pay_and_prices.png)

![Bank Rate and mortgage rates](outputs/figures/5_rates.png)

## How I built it

```mermaid
flowchart LR
    A[GitHub Actions<br/>weekdays, 10th to 25th] --> B[Download 13 ONS<br/>and 4 Bank of England<br/>series]
    B --> C{Validate:<br/>no gaps, rates rebuild,<br/>Bank Rate matches<br/>decisions, not stale}
    C --> D[Backtest 4 models,<br/>apply the fixed rule,<br/>forecast 6 months]
    D --> E[Append to ledger,<br/>score past forecasts]
    E --> F[Charts, STATUS.md,<br/>README and app]
    F --> G[Commit only if<br/>new data arrived]
```

- **Download** ([`econ/fetch.py`](econ/fetch.py)). ONS series by official code (for example D7G7 CPI, KAI9 pay, MGSX unemployment) and Bank of England series (Bank Rate and quoted mortgage rates), plus every Bank Rate decision since 2015. Requests back off politely when ONS rate-limits.
- **Validate** ([`run_update.py`](run_update.py)). The update stops if CPI has a missing month, if the rate rebuilt from the index is more than 0.2 points from the published rate, if the Bank of England's month-end Bank Rate disagrees with its daily decisions, or if a key series is out of date. ONS calculates the rate from unrounded figures, so **forecasts are anchored on the official rate**.
- **Forecast and score** ([`econ/forecast.py`](econ/forecast.py)). Backtest all four models, apply the selection rule, record the new forecast, and score any old ones whose month has now been published.
- **Automate** ([`.github/workflows/update.yml`](.github/workflows/update.yml)). Runs every weekday morning from the 10th to the 25th, when ONS publishes. It runs the tests and commits only if the data changed. A second workflow copies my newest note into this README.

**Tools:** Python, pandas, statsmodels, Matplotlib, Plotly, Streamlit, pytest, GitHub Actions

<details>
<summary><b>Assumptions and limitations</b></summary>

- Real pay growth here is regular pay growth minus CPI inflation over the same three months. ONS's official real pay measure uses CPIH, so the numbers differ slightly.
- Mortgage rates are the Bank of England's average quoted rates at 75% loan to value, not what every borrower pays.
- The forecast is a statistical model of the price index. It knows nothing about announced policy (energy price cap, tax or duty changes), so **April forecasts are the least reliable**: regulated bills change in April. A professional forecaster would add those announcements by hand.
- The backtest uses today's data. That is fair only because CPI is not revised. It would not be fair for GDP, which is revised for years.

</details>

<details>
<summary><b>Run it yourself</b></summary>

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py              # the app, from the stored data
python run_update.py              # download the latest data, validate, forecast, rebuild
python run_update.py --offline    # rebuild from stored data
pip install pytest && pytest      # 12 tests: parsing, base effects, anchoring, ledger never overwritten, README note, app runs
```

```
econ/          series.py (catalogue) · fetch.py · forecast.py · indicators.py · figures.py · readme.py
run_update.py  the monthly pipeline
data/          series/*.csv (one file per series) · releases.csv
forecasts/     ledger.csv (every forecast ever made) · scorecard.csv · current.csv
commentary/    my monthly notes
outputs/       STATUS.md · figures/ · tables/
```

</details>

---

Data: [Office for National Statistics](https://www.ons.gov.uk/) and [Bank of England Database](https://www.bankofengland.co.uk/boeapps/database/), both under the Open Government Licence v3.0.
Built by **Obaid Ullah Masood Raja** · [LinkedIn](https://www.linkedin.com/in/raja-obaid) · [More projects](https://github.com/obaid-raja)
