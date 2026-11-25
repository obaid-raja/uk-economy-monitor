"""Static charts for the README. The interactive version is the Streamlit app."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

from econ.series import INFLATION_TARGET

SURFACE, INK, INK_2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
BAND = "#cfe0f6"

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK_2, "axes.titlecolor": INK, "axes.titlesize": 12,
    "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 160, "savefig.bbox": "tight",
})
PCT = mtick.PercentFormatter(decimals=0)


def _yaxis(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def _end_label(ax, s, text, colour, dy=0):
    s = s.dropna()
    ax.annotate(f"{text} {s.iloc[-1]:.1f}%", (s.index[-1], s.iloc[-1]), xytext=(6, dy),
                textcoords="offset points", fontsize=8.5, color=INK_2, va="center")
    ax.plot(s.index[-1], s.iloc[-1], "o", color=colour, markersize=4)


def _target(ax, x, dy=-0.55):
    ax.axhline(INFLATION_TARGET, color=INK_2, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(x, INFLATION_TARGET + dy, "2% target", fontsize=8.5, color=INK_2)


def _years(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def inflation(df, path, start="2019-01-01"):
    d = df.loc[start:]
    fig, ax = plt.subplots(figsize=(9, 4))
    for key, name, colour, dy in [("cpi", "CPI", BLUE, 0), ("services", "Services", ORANGE, 9), ("core", "Core", AQUA, -9)]:
        ax.plot(d.index, d[key], color=colour, linewidth=2)
        _end_label(ax, d[key], name, colour, dy)
    _target(ax, pd.Timestamp("2025-03-01"), dy=-0.6)
    ax.yaxis.set_major_formatter(PCT)
    _years(ax)
    _yaxis(ax)
    ax.set_title("UK inflation, annual rate: headline, core and services")
    fig.savefig(path)
    plt.close(fig)


def forecast(df, fc, path, months=36):
    cpi = df["cpi"].dropna().iloc[-months:]
    fig, ax = plt.subplots(figsize=(9, 4))
    x = pd.DatetimeIndex([cpi.index[-1]]).append(pd.DatetimeIndex(fc.target))
    lo = [cpi.iloc[-1]] + fc.lo80.tolist()
    hi = [cpi.iloc[-1]] + fc.hi80.tolist()
    mid = [cpi.iloc[-1]] + fc.forecast.tolist()
    ax.fill_between(x, lo, hi, color=BAND, linewidth=0, label="80% range from past errors")
    ax.plot(cpi.index, cpi, color=INK_2, linewidth=2)
    ax.plot(x, mid, color=BLUE, linewidth=2, marker="o", markersize=4)
    ax.plot(x, [cpi.iloc[-1]] * len(x), color=MUTED, linewidth=1, linestyle=(0, (3, 3)))
    ax.annotate(f"Published: {cpi.iloc[-1]:.1f}%\n({cpi.index[-1]:%B %Y})", (cpi.index[-1], cpi.iloc[-1]),
                xytext=(-14, 22), textcoords="offset points", fontsize=8.5, color=INK_2, ha="right")
    f1 = fc.iloc[0]
    ax.annotate(f"{f1.forecast:.1f}% forecast for {f1.target:%b}", (f1.target, f1.forecast),
                xytext=(8, -16), textcoords="offset points", fontsize=8.5, color=INK_2)
    fl = fc.iloc[-1]
    ax.annotate(f"{fl.forecast:.1f}%", (fl.target, fl.forecast), xytext=(6, 0),
                textcoords="offset points", fontsize=8.5, color=INK_2, va="center")
    ax.text(x[-1], cpi.iloc[-1] - 0.25, "no change", fontsize=8, color=MUTED, ha="right")
    _target(ax, cpi.index[0], dy=0.08)
    ax.yaxis.set_major_locator(mtick.MultipleLocator(1))
    ax.yaxis.set_major_formatter(PCT)
    _years(ax)
    _yaxis(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    ax.set_title(f"CPI inflation: published to {cpi.index[-1]:%B %Y}, forecast for the next 6 months")
    fig.savefig(path)
    plt.close(fig)


def backtest(acc, chosen, path):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    h = [c for c in acc.columns if isinstance(c, (int,)) or str(c).isdigit()]
    ax.plot(h, acc.loc["Naive", h], color=MUTED, linewidth=2, marker="o", markersize=5)
    ax.plot(h, acc.loc[chosen, h], color=BLUE, linewidth=2, marker="o", markersize=5)
    ax.annotate("Naive: no change", (h[-1], acc.loc["Naive", h[-1]]), xytext=(8, 0),
                textcoords="offset points", fontsize=8.5, color=INK_2, va="center")
    ax.annotate(chosen, (h[-1], acc.loc[chosen, h[-1]]), xytext=(8, 0),
                textcoords="offset points", fontsize=8.5, color=INK_2, va="center")
    ax.set_xticks(h)
    ax.set_xlabel("Months ahead")
    ax.set_ylabel("Mean absolute error (points)")
    ax.set_ylim(0, None)
    _yaxis(ax)
    ax.set_title("Backtest: forecast error by horizon, 2015 to 2026")
    fig.savefig(path)
    plt.close(fig)


def pay_and_prices(df, path, start="2019-01-01"):
    d = df.loc[start:]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(d.index, d["regular_pay"], color=AQUA, linewidth=2)
    ax.plot(d.index, d["cpi"], color=BLUE, linewidth=2)
    _end_label(ax, d["regular_pay"], "Pay", AQUA, -9)
    _end_label(ax, d["cpi"], "Prices", BLUE, 9)
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.yaxis.set_major_formatter(PCT)
    _years(ax)
    _yaxis(ax)
    ax.set_title("Regular pay growth vs CPI inflation: when prices rise faster, real pay falls")
    fig.savefig(path)
    plt.close(fig)


def rates(df, decisions, path, start="2019-01-01"):
    d = df.loc[start:]
    fig, ax = plt.subplots(figsize=(9, 4))
    br = decisions.set_index("date")["value"]
    br = br[br.index >= pd.Timestamp("2018-01-01")]
    br = pd.concat([br, pd.Series([br.iloc[-1]], index=[pd.Timestamp.today().normalize()])])
    ax.step(br.index, br.values, where="post", color=INK_2, linewidth=2)
    ax.plot(d.index, d["mortgage_2y"], color=ORANGE, linewidth=2)
    ax.plot(d.index, d["mortgage_5y"], color=BLUE, linewidth=2)
    _end_label(ax, d["mortgage_2y"], "2-year fix", ORANGE, 8)
    _end_label(ax, d["mortgage_5y"], "5-year fix", BLUE, -8)
    ax.annotate(f"Bank Rate {br.iloc[-1]:.2f}%", (br.index[-1], br.iloc[-1]), xytext=(6, -10),
                textcoords="offset points", fontsize=8.5, color=INK_2)
    ax.set_xlim(pd.Timestamp(start), None)
    ax.yaxis.set_major_formatter(PCT)
    _years(ax)
    _yaxis(ax)
    ax.set_title("Bank Rate and quoted fixed mortgage rates (75% loan to value)")
    fig.savefig(path)
    plt.close(fig)
