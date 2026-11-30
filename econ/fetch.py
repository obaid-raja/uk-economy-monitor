"""Download the series from ONS and the Bank of England and store them as tidy CSVs.

Each series is saved to data/series/<key>.csv with columns date,value (month
start dates). data/releases.csv records when ONS last published each series and
when the next release is due.
"""
import io
import re
import time
import urllib.error
import urllib.request
import pandas as pd

from econ.series import RELEASES, SERIES, SERIES_DIR

UA = {"User-Agent": "Mozilla/5.0 (uk-economy-monitor; open-data portfolio project)"}
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}
MONTH_ROW = re.compile(r"^(\d{4}) ([A-Z]{3})$")


def _get(url: str, tries: int = 6) -> str:
    """GET with polite back-off: ONS rate-limits bursts of requests (HTTP 429)."""
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < tries - 1:
                time.sleep(15 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < tries - 1:
                time.sleep(15 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Could not download {url}")


def parse_ons_csv(text: str) -> tuple[pd.DataFrame, dict]:
    """Return the monthly rows of an ONS time-series CSV and its metadata block."""
    reader = pd.read_csv(io.StringIO(text), header=None, names=["k", "v"], dtype=str)
    meta = {}
    rows = []
    for k, v in zip(reader.k, reader.v):
        k = str(k).strip()
        m = MONTH_ROW.match(k)
        if m:
            if pd.notna(v) and str(v).strip() not in ("", ".."):
                rows.append((pd.Timestamp(int(m.group(1)), MONTHS[m.group(2)], 1), float(v)))
        elif not re.match(r"^\d{4}( Q\d)?$", k):
            meta[k] = v
    df = pd.DataFrame(rows, columns=["date", "value"]).drop_duplicates("date").sort_values("date")
    return df.reset_index(drop=True), meta


def parse_boe_csv(text: str, code: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text))
    df["date"] = pd.to_datetime(df["DATE"], format="%d %b %Y")
    df = df.dropna(subset=[code])
    # BoE monthly series are dated at month end; store as month start like ONS.
    out = pd.DataFrame({"date": df["date"].dt.to_period("M").dt.to_timestamp(), "value": df[code].astype(float)})
    return out.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)


def fetch_ons(spec: dict) -> tuple[pd.DataFrame, dict]:
    text = _get("https://www.ons.gov.uk/generator?format=csv&uri=" + spec["path"])
    return parse_ons_csv(text)


def fetch_boe(code: str, start: str = "01/Jan/2005") -> pd.DataFrame:
    url = ("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes"
           f"&Datefrom={start}&Dateto=now&SeriesCodes={code}&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N")
    return parse_boe_csv(_get(url), code)


def fetch_bank_rate_daily(start: str = "01/Jan/2015") -> pd.DataFrame:
    """Daily Bank Rate, used to show decisions made after the last month end."""
    url = ("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes"
           f"&Datefrom={start}&Dateto=now&SeriesCodes=IUDBEDR&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N")
    df = pd.read_csv(io.StringIO(_get(url)))
    df["date"] = pd.to_datetime(df["DATE"], format="%d %b %Y")
    df = df.rename(columns={"IUDBEDR": "value"})[["date", "value"]]
    changed = df[df["value"].ne(df["value"].shift())]
    return changed.reset_index(drop=True)


def _parse_release_date(s) -> str | None:
    if s is None or pd.isna(s):
        return None
    s = str(s).strip()
    for fmt in ("%d-%m-%Y", "%d %B %Y"):
        try:
            return pd.to_datetime(s, format=fmt).date().isoformat()
        except ValueError:
            pass
    return None


def update_all(pause: float = 3.0, log=print) -> list[str]:
    """Download every series. Returns the keys whose data changed."""
    SERIES_DIR.mkdir(parents=True, exist_ok=True)
    changed, releases = [], []
    for spec in SERIES:
        if spec["source"] == "ONS":
            df, meta = fetch_ons(spec)
            releases.append(dict(key=spec["key"], code=spec["code"], source="ONS",
                                 released=_parse_release_date(meta.get("Release date")),
                                 next_release=_parse_release_date(meta.get("Next release")),
                                 latest=df["date"].max().strftime("%Y-%m")))
            time.sleep(pause)
        else:
            df = fetch_boe(spec["code"])
            releases.append(dict(key=spec["key"], code=spec["code"], source="BoE", released=None,
                                 next_release=None, latest=df["date"].max().strftime("%Y-%m")))
        if df.empty:
            raise RuntimeError(f"{spec['key']} ({spec['code']}) came back empty")
        path = SERIES_DIR / f"{spec['key']}.csv"
        new = df.assign(date=df["date"].dt.strftime("%Y-%m-%d"))
        old = pd.read_csv(path, dtype={"date": str}) if path.exists() else None
        if old is None or not old.equals(new):
            changed.append(spec["key"])
        new.to_csv(path, index=False)
        log(f"  {spec['code']:8} {spec['key']:14} to {releases[-1]['latest']}")
    daily = fetch_bank_rate_daily()
    daily.assign(date=daily["date"].dt.strftime("%Y-%m-%d")).to_csv(SERIES_DIR / "bank_rate_decisions.csv", index=False)
    # No "checked on" date here: the file should only change when ONS or the BoE publish something.
    pd.DataFrame(releases).to_csv(RELEASES, index=False)
    return changed


def load(key: str) -> pd.Series:
    df = pd.read_csv(SERIES_DIR / f"{key}.csv", parse_dates=["date"])
    return df.set_index("date")["value"].rename(key)


def load_all() -> pd.DataFrame:
    """All series side by side, one row per month."""
    return pd.concat([load(s["key"]) for s in SERIES], axis=1, sort=True)


def load_decisions() -> pd.DataFrame:
    return pd.read_csv(SERIES_DIR / "bank_rate_decisions.csv", parse_dates=["date"])


def load_releases() -> pd.DataFrame:
    return pd.read_csv(RELEASES)
