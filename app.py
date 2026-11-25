"""UK Economy Monitor: Streamlit app.  Run with:  streamlit run app.py"""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from econ import fetch, indicators as I
from econ.series import BY_KEY, COMMENTARY, FORECAST_DIR, INFLATION_TARGET, OUTPUTS

BLUE, ORANGE, AQUA, INK_2, MUTED, GRID = "#2a78d6", "#eb6834", "#1baf7a", "#52514e", "#898781", "#e1e0d9"

st.set_page_config(page_title="UK Economy Monitor", page_icon="📈", layout="wide")


@st.cache_data
def data():
    df = fetch.load_all()
    full = pd.concat([df, I.derived(df)], axis=1)
    facts = json.loads((OUTPUTS / "tables" / "facts.json").read_text(encoding="utf-8"))
    fc = pd.read_csv(FORECAST_DIR / "current.csv")
    ledger = pd.read_csv(FORECAST_DIR / "ledger.csv")
    score = pd.read_csv(FORECAST_DIR / "scorecard.csv") if (FORECAST_DIR / "scorecard.csv").exists() else pd.DataFrame()
    acc = pd.read_csv(OUTPUTS / "tables" / "backtest_accuracy.csv")
    return full, facts, fc, ledger, score, acc, fetch.load_releases(), fetch.load_decisions()


full, facts, fc, ledger, score, acc, releases, decisions = data()


def line_chart(series: dict, start, title, target=None, height=380, suffix="%"):
    fig = go.Figure()
    for name, (key, colour) in series.items():
        s = full[key].loc[start:].dropna()
        fig.add_scatter(x=s.index, y=s.values, name=name, line=dict(color=colour, width=2),
                        hovertemplate=f"{name}: %{{y:.2f}}{suffix}<extra>%{{x|%b %Y}}</extra>")
    if target is not None:
        fig.add_hline(y=target, line=dict(color=INK_2, width=1, dash="dash"),
                      annotation_text=f"{target:g}% target", annotation_position="bottom left")
    fig.update_layout(title=title, height=height, hovermode="x unified", margin=dict(l=10, r=10, t=50, b=10),
                      legend=dict(orientation="h", y=1.08, x=0), plot_bgcolor="#fcfcfb", paper_bgcolor="#fcfcfb")
    fig.update_yaxes(ticksuffix=suffix, gridcolor=GRID, zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


st.title("UK Economy Monitor")
st.caption(f"Official ONS and Bank of England data, updated automatically on release days. "
           f"Last update: {facts['updated']}. Built by Obaid Ullah Masood Raja.")

c = st.columns(5)
c[0].metric(f"CPI inflation, {facts['cpi_month']}", f"{facts['cpi']:.1f}%",
            f"{facts['cpi'] - facts['cpi_prev']:+.1f} pts on month", delta_color="inverse")
c[1].metric("Forecast for next month", f"{fc.forecast.iloc[0]:.1f}%",
            f"80% range {fc.lo80.iloc[0]:.1f} to {fc.hi80.iloc[0]:.1f}%", delta_color="off")
c[2].metric("Bank Rate", f"{facts['bank_rate_now']:.2f}%",
            f"{facts['bank_rate_now'] - facts['bank_rate_before']:+.2f} on {facts['bank_rate_change_date']}", delta_color="off")
c[3].metric(f"Real pay growth, {facts['pay_month']}", f"{facts['real_pay']:+.1f} pts",
            f"pay {facts['pay']:.1f}% vs prices", delta_color="off")
c[4].metric(f"Unemployment, {facts['unemployment_month']}", f"{facts['unemployment']:.1f}%",
            f"{facts['unemployment'] - facts['unemployment_year_ago']:+.1f} pts on year", delta_color="inverse")

tabs = st.tabs(["Inflation forecast", "Prices", "Jobs and pay", "Rates and mortgages", "Growth",
                "Forecast track record", "Monthly notes", "Data and method"])

with tabs[0]:
    cpi = full["cpi"].dropna().loc["2023-01-01":]
    x = pd.to_datetime(fc.target)
    fig = go.Figure()
    fig.add_scatter(x=list(x) + list(x[::-1]), y=list(fc.hi80) + list(fc.lo80[::-1]), fill="toself",
                    fillcolor="rgba(42,120,214,0.18)", line=dict(width=0), name="80% range", hoverinfo="skip")
    fig.add_scatter(x=cpi.index, y=cpi.values, name="Published CPI", line=dict(color=INK_2, width=2),
                    hovertemplate="%{y:.1f}%<extra>%{x|%b %Y}</extra>")
    fig.add_scatter(x=x, y=fc.forecast, name=f"Forecast ({facts['model']})", mode="lines+markers",
                    line=dict(color=BLUE, width=2), hovertemplate="%{y:.2f}%<extra>%{x|%b %Y}</extra>")
    fig.add_scatter(x=x, y=fc.naive, name="Naive: no change", line=dict(color=MUTED, width=1, dash="dash"))
    fig.add_hline(y=INFLATION_TARGET, line=dict(color=INK_2, width=1, dash="dot"))
    fig.update_layout(height=430, hovermode="x unified", margin=dict(l=10, r=10, t=30, b=10),
                      legend=dict(orientation="h", y=1.1, x=0), plot_bgcolor="#fcfcfb", paper_bgcolor="#fcfcfb")
    fig.update_yaxes(ticksuffix="%", gridcolor=GRID)
    st.plotly_chart(fig, use_container_width=True)
    show = fc.assign(Month=pd.to_datetime(fc.target).dt.strftime("%b %Y"))
    st.dataframe(show[["Month", "forecast", "lo80", "hi80", "naive"]].rename(columns={
        "forecast": "Forecast %", "lo80": "80% low", "hi80": "80% high", "naive": "No-change %"}).round(2),
        hide_index=True, use_container_width=True)
    st.markdown(
        f"**How it works.** Each model forecasts the month-by-month change in the CPI price index, then converts "
        f"it to an annual rate. That captures *base effects*: if prices fell last November, the annual rate rises "
        f"this November even if prices behave normally. The model used ({facts['model']}) was chosen by a fixed rule "
        f"({facts['model_rule']}). In the backtest its average error was **{facts['mae_model']:.2f} points** against "
        f"**{facts['mae_naive']:.2f}** for assuming no change. The range shows where 80% of past outcomes landed in "
        f"normal times; it does not cover shocks like 2022.")

with tabs[1]:
    st.plotly_chart(line_chart({"CPI": ("cpi", BLUE), "Services": ("services", ORANGE), "Core": ("core", AQUA)},
                               "2019-01-01", "Inflation: headline, services and core", target=INFLATION_TARGET),
                    use_container_width=True)
    st.plotly_chart(line_chart({"Goods": ("goods", BLUE), "Food and drink": ("food", ORANGE), "CPIH": ("cpih", AQUA)},
                               "2019-01-01", "Goods, food and CPIH (includes owner occupiers' housing)"),
                    use_container_width=True)

with tabs[2]:
    st.plotly_chart(line_chart({"Regular pay growth": ("regular_pay", AQUA), "CPI inflation": ("cpi", BLUE)},
                               "2019-01-01", "Pay growth vs inflation"), use_container_width=True)
    st.plotly_chart(line_chart({"Real pay growth (pay minus CPI)": ("real_pay", AQUA)}, "2019-01-01",
                               "Real regular pay growth, percentage points", suffix=""), use_container_width=True)
    st.plotly_chart(line_chart({"Unemployment rate": ("unemployment", ORANGE)}, "2015-01-01",
                               "Unemployment rate, 16 and over"), use_container_width=True)

with tabs[3]:
    st.plotly_chart(line_chart({"2-year fixed": ("mortgage_2y", ORANGE), "5-year fixed": ("mortgage_5y", BLUE),
                                "Bank Rate (month end)": ("bank_rate", INK_2)}, "2019-01-01",
                               "Bank Rate and quoted mortgage rates, 75% loan to value"), use_container_width=True)
    st.caption(f"Latest Bank Rate decision: {facts['bank_rate_now']:.2f}% from {facts['bank_rate_change_date']} "
               f"(was {facts['bank_rate_before']:.2f}%). Monthly mortgage figures run to {facts['mortgage_month']}.")
    d = decisions.sort_values("date", ascending=False).head(12)
    st.dataframe(d.assign(date=d.date.dt.strftime("%d %b %Y")).rename(columns={"date": "Decision date", "value": "Bank Rate %"}),
                 hide_index=True)

with tabs[4]:
    st.plotly_chart(line_chart({"GDP, 3 months on previous 3": ("gdp_3m", BLUE)}, "2022-01-01",
                               "GDP growth (3 months on previous 3 months)"), use_container_width=True)
    st.plotly_chart(line_chart({"Retail sales volume, year on year": ("retail_yoy", ORANGE)}, "2022-01-01",
                               "Retail sales volume, year on year"), use_container_width=True)

with tabs[5]:
    st.subheader("Live record: every forecast is saved before the outcome is known")
    if len(score):
        k = st.columns(3)
        k[0].metric("Forecasts scored", len(score))
        k[1].metric("Mean error (points)", f"{score.error.abs().mean():.2f}", f"naive {score.naive_error.abs().mean():.2f}",
                    delta_color="off")
        k[2].metric("Inside the 80% range", f"{score.inside_80.mean():.0%}")
        st.dataframe(score, hide_index=True, use_container_width=True)
    else:
        st.info("No saved forecast has reached its target month yet. The first is scored when ONS publishes the next CPI figures.")
    st.markdown("**All saved forecasts** (from `forecasts/ledger.csv`; rows are only ever added, never changed)")
    st.dataframe(ledger, hide_index=True, use_container_width=True)
    st.markdown("**Backtest accuracy** (mean absolute error in percentage points, by months ahead)")
    st.dataframe(acc, hide_index=True, use_container_width=True)

with tabs[6]:
    notes = sorted(COMMENTARY.glob("*.md"), reverse=True)
    if not notes:
        st.write("No notes yet.")
    for i, n in enumerate(notes):
        with st.expander(n.stem, expanded=(i == 0)):
            st.markdown(n.read_text(encoding="utf-8"))

with tabs[7]:
    st.markdown("Every series comes from the publisher's own API, by its official series code.")
    rel = releases.assign(label=releases.key.map(lambda k: BY_KEY[k]["label"]))
    st.dataframe(rel[["label", "source", "code", "latest", "released", "next_release"]].rename(columns={
        "label": "Series", "latest": "Latest month", "released": "Last release", "next_release": "Next release"}),
        hide_index=True, use_container_width=True)
    st.markdown("**Checks run on every update**\n\n" + "\n".join(f"- {c}" for c in facts["checks"]))
