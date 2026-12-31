"""Rebuild the four input tables for this article. Run separately from run.py.
Supply an existing cache directory or an empty folder for new public downloads.
Only the local input tables in this directory are used by run.py.
"""

import csv
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.request import urlopen

import pandas as pd
import xlrd

HERE = Path(__file__).resolve().parent
MOF = "https://www.mof.go.jp/jgbs/reference/"
BOJ = "https://www.stat-search.boj.or.jp/"
JSDA = "https://market.jsda.or.jp/shijyo/saiken/baibai/baisanchi/"
CODES = {f"TK99F000020{i}HCQ00000": f"pi{j}" for i, j in zip((4, 5, 6), (1, 3, 5))}
TK = BOJ + "api/v1/getDataCode?format=json&lang=jp&db=CO&code=" + ",".join(CODES)
ND = (
    "https://raw.githubusercontent.com/jouchinakajima/program/"
    "f3004229a7afeb6638ecdc8e56409e5508d83bd3/yield_D.csv"
)
END = "2026-11-30"


def get(cache, name, url):
    path = cache / name
    if not path.exists():
        print("Downloading", url, flush=True)
        with urlopen(url, timeout=60) as response:
            content = response.read()
        if not content or (name.endswith(".csv") and b"<html" in content[:1000].lower()):
            raise ValueError(url)
        path.write_bytes(content)
        time.sleep(1)
    return path


def nominal(cache):
    f = get(cache, "jgbcm_all.csv", MOF + "interest_rate/data/jgbcm_all.csv")
    rows = []
    with f.open(encoding="cp932", newline="") as fh:
        for r in csv.reader(fh):
            if not r or not re.fullmatch(r"[SHR]\d+\.\d+\.\d+", r[0]):
                continue
            y, m, d = map(int, r[0][1:].split("."))
            day = pd.Timestamp(dict(S=1925, H=1988, R=2018)[r[0][0]] + y, m, d)
            if pd.Timestamp("1986-07-01") <= day <= pd.Timestamp(END):
                rows.append([day] + [float(x) if x != "-" else float("nan") for x in r[1:11]])
    df = pd.DataFrame(rows, columns=["date"] + [f"y{i}" for i in range(1, 11)])
    df = df.set_index("date").sort_index()
    assert df.index.is_unique
    df = df.groupby(df.index.to_period("M")).tail(1).copy()
    h = get(cache, "call.html", BOJ + "ssi/mtshtml/fm02_m_1.html").read_text(encoding="cp932")
    assert "STRECLUCON" in h and "STRACLUCON" in h
    rr = re.findall(r">(\d{4}/\d\d)</th><td>\s*([\d.-]+)</td><td>\s*([\d.-]+)</td>", h)
    cc = pd.DataFrame(rr, columns=["month", "call_end", "call_mean"]).set_index("month")
    df[["call_end", "call_mean"]] = cc.reindex(df.index.strftime("%Y/%m")).to_numpy(float)
    assert df.notna().all().all() and len(df) == 485 and df.index[-1] == pd.Timestamp(END)
    return df


def benchmark(cache, index):
    # Nakajima daily data, restricted to the comparison window. September 30,
    # 2026 occurs twice in the pinned file. Publish both for a sensitivity check.
    df = pd.read_csv(
        get(cache, "nd.csv", ND), index_col=0, parse_dates=[0], date_format="%Y%m%d"
    )
    df = df.loc[df.index.isin(index), ["ExpectedRate-10Y", "TermPremium-10Y"]]
    df.columns = ["ex_nak", "tp_nak"]
    df.index.name = "date"
    assert df.index.unique().equals(index)
    return df


def tankan(cache):
    raw = json.loads(get(cache, "tk.json", TK).read_text(encoding="utf-8-sig"))
    assert raw["STATUS"] == 200
    out = {}
    for s in raw["RESULTSET"]:
        v = s["VALUES"]
        out[CODES[s["SERIES_CODE"]]] = {
            f"{n // 100}-{3 * (n % 100):02}": x
            for n, x in zip(v["SURVEY_DATES"], v["VALUES"])
            if 201704 <= n <= 202603
        }
    t = pd.DataFrame(out).sort_index()
    t.index.name = "survey"
    assert len(t) == 36 and t.notna().all().all()
    return t


def issues(cache):
    book = xlrd.open_workbook(
        str(get(cache, "auction.xls", MOF + "appendix/jgb_historical_data.xls"))
    )
    sheet = book.sheet_by_name("10年物価連動")
    result = {}
    for j in range(5, sheet.nrows):
        num, _, _, end, coupon = sheet.row_values(j)[:5]
        if isinstance(coupon, float):
            maturity = xlrd.xldate_as_datetime(end, book.datemode).date()
            value = (int(num), coupon)
            assert result.setdefault(maturity, value) == value
    assert result[date(2030, 3, 10)] == (25, 0.2)
    return result


def pairs(cache, index):
    coupons = issues(cache)
    files = {}
    for yr in sorted({x.year for x in index}):
        name = "jsda.html" if yr == 2026 else f"s{yr}.html"
        page = get(cache, name, JSDA + f"archive{yr}.html").read_bytes().decode("latin1")
        links = re.findall(r'href="([^"]*/S([0-9]{6})[.]csv)"', page, re.I)
        for path, stamp in sorted(links, key=lambda x: x[1]):
            files.setdefault("20" + stamp[:4], (stamp, JSDA + path.removeprefix("./")))
    rows = []
    for t in index:
        month = (t.to_period("M") + 1).strftime("%Y%m")
        stamp, url = files[month]
        pub = date.fromisoformat("20" + stamp)
        assert 0 < (pub - t.date()).days <= 11  # 2019-04-26 to 2019-05-07
        path = get(cache, "j" + stamp + ".csv", url)
        real, nom = [], []
        with path.open(encoding="cp932", newline="") as f:
            for x in csv.reader(f):
                if x[1] not in ["02", "05"]:
                    continue
                assert x[0] == "20" + stamp
                mat = date.fromisoformat(x[4])
                if x[1] == "05" and x[2].endswith("0083") and mat in coupons:
                    issue, cp = coupons[mat]
                    assert issue == int(x[2][:-4])
                    if issue >= 17:
                        real.append((mat, issue, cp, float(x[7])))
                if (
                    x[1] == "02"
                    and x[3].startswith("長期国債")
                    and "WI" not in x[3]
                    and float(x[5]) < 99
                    and float(x[6]) < 100
                ):
                    nom.append((mat, int(x[2][:-4]), float(x[6])))
        m, i, c, p = max(real)
        nm, ni, y = min(nom, key=lambda item: abs((item[0] - m).days))
        assert (nm - m).days == 10 and 50 < p < 150
        # Two surrounding issues for the independent 8.5-year check.
        knots = sorted(r for r in real if (r[0] - pub).days / 365.25 <= 8.5)
        upper = min(r for r in real if (r[0] - pub).days / 365.25 > 8.5)
        rows.append((t, pub, i, m, c, p, ni, nm, y, *knots[-1], *upper, url))
    cols = (
        "date publication linker maturity coupon clean nominal_issue nominal_maturity "
        "nominal lo_mat lo_no lo_coupon lo_clean hi_mat hi_no hi_coupon hi_clean url"
    )
    return pd.DataFrame(rows, columns=cols.split()).set_index("date")


def main(cache):
    cache.mkdir(exist_ok=True, parents=True)
    df = nominal(cache)
    use = df.loc["2018":].index
    tables = {
        "nominal": df,
        "benchmark": benchmark(cache, use),
        "tankan": tankan(cache),
        "pairs": pairs(cache, use),
    }
    for name, table in tables.items():
        print(name, len(table))
        table.to_csv(HERE / f"{name}.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / ".cache")
