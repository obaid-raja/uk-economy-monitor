"""Catalogue of the official series the monitor tracks.

Every series is published by the Office for National Statistics (ONS) or the
Bank of England (BoE). Codes are the publishers' own series identifiers, so any
figure here can be checked against the source.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERIES_DIR = ROOT / "data" / "series"
RELEASES = ROOT / "data" / "releases.csv"
FORECAST_DIR = ROOT / "forecasts"
OUTPUTS = ROOT / "outputs"
COMMENTARY = ROOT / "commentary"

INFLATION_TARGET = 2.0

# (key, source, code, ONS topic path + dataset, label, unit, group)
_ONS_PRICES = "/economy/inflationandpriceindices"
_ONS_PAY = "/employmentandlabourmarket/peopleinwork/earningsandworkinghours"
_ONS_EMP = "/employmentandlabourmarket/peopleinwork/employmentandemployeetypes"
_ONS_UNEMP = "/employmentandlabourmarket/peoplenotinwork/unemployment"

SERIES = [
    # Prices
    dict(key="cpi_index", source="ONS", code="D7BT", path=f"{_ONS_PRICES}/timeseries/d7bt/mm23",
         label="CPI index (2015=100)", unit="index", group="Prices"),
    dict(key="cpi", source="ONS", code="D7G7", path=f"{_ONS_PRICES}/timeseries/d7g7/mm23",
         label="CPI inflation", unit="%", group="Prices"),
    dict(key="cpih", source="ONS", code="L55O", path=f"{_ONS_PRICES}/timeseries/l55o/mm23",
         label="CPIH inflation", unit="%", group="Prices"),
    dict(key="core", source="ONS", code="DKO8", path=f"{_ONS_PRICES}/timeseries/dko8/mm23",
         label="Core CPI (excl. energy, food, alcohol, tobacco)", unit="%", group="Prices"),
    dict(key="services", source="ONS", code="D7NN", path=f"{_ONS_PRICES}/timeseries/d7nn/mm23",
         label="Services CPI", unit="%", group="Prices"),
    dict(key="goods", source="ONS", code="D7NM", path=f"{_ONS_PRICES}/timeseries/d7nm/mm23",
         label="Goods CPI", unit="%", group="Prices"),
    dict(key="food", source="ONS", code="D7G8", path=f"{_ONS_PRICES}/timeseries/d7g8/mm23",
         label="Food and non-alcoholic drinks CPI", unit="%", group="Prices"),
    # Jobs and pay
    dict(key="unemployment", source="ONS", code="MGSX", path=f"{_ONS_UNEMP}/timeseries/mgsx/lms",
         label="Unemployment rate (16+)", unit="%", group="Jobs and pay"),
    dict(key="employment", source="ONS", code="LF24", path=f"{_ONS_EMP}/timeseries/lf24/lms",
         label="Employment rate (16-64)", unit="%", group="Jobs and pay"),
    dict(key="regular_pay", source="ONS", code="KAI9", path=f"{_ONS_PAY}/timeseries/kai9/lms",
         label="Regular pay growth, whole economy (3-month average, year on year)", unit="%", group="Jobs and pay"),
    dict(key="private_pay", source="ONS", code="KAJ4", path=f"{_ONS_PAY}/timeseries/kaj4/lms",
         label="Regular pay growth, private sector (3-month average, year on year)", unit="%", group="Jobs and pay"),
    # Activity
    dict(key="gdp_index", source="ONS", code="ECY2", path="/economy/grossdomesticproductgdp/timeseries/ecy2/mgdp",
         label="Monthly GDP (index)", unit="index", group="Activity"),
    dict(key="retail_volume", source="ONS", code="J5EK", path="/businessindustryandtrade/retailindustry/timeseries/j5ek/drsi",
         label="Retail sales volume (index)", unit="index", group="Activity"),
    # Interest rates
    dict(key="bank_rate", source="BoE", code="IUMBEDR", path=None,
         label="Bank Rate (end of month)", unit="%", group="Interest rates"),
    dict(key="mortgage_2y", source="BoE", code="IUMBV34", path=None,
         label="2-year fixed mortgage rate (75% LTV)", unit="%", group="Interest rates"),
    dict(key="mortgage_5y", source="BoE", code="IUMBV42", path=None,
         label="5-year fixed mortgage rate (75% LTV)", unit="%", group="Interest rates"),
    dict(key="svr", source="BoE", code="IUMTLMV", path=None,
         label="Standard variable (revert-to) mortgage rate", unit="%", group="Interest rates"),
]

BY_KEY = {s["key"]: s for s in SERIES}
